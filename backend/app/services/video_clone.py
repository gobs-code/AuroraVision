"""
视频克隆生成 & 拼接服务。
逐镜头调用 Grok Video API 生成新片段，最终 FFmpeg 拼接为完整视频。
"""
import os
import uuid
import asyncio
import logging
import subprocess
from typing import Optional, Callable

from app.services.ai_provider import AIProvider
from app.config import get_settings

logger = logging.getLogger("video_clone")
settings = get_settings()

# 每个镜头的积分消耗
CREDITS_PER_SHOT = 2


def _build_clone_shot_prompt(
    shot_analysis: dict,
    product_info: Optional[dict] = None,
    scene_style: str = "",
) -> str:
    """
    合并镜头分析 + 用户配置，生成 Grok Video prompt。

    shot_analysis.clone_prompt 中的 [PRODUCT] 和 [SCENE] 会被替换为实际内容。
    """
    base_prompt = shot_analysis.get("clone_prompt", "")

    # 替换产品描述
    if product_info:
        product_desc = product_info.get("product_name", "") or product_info.get("category", "product")
        features = product_info.get("features", [])
        feature_str = f", featuring {features[0]}" if features else ""
        product_text = f"a {product_desc}{feature_str}"
    else:
        product_text = "the product shown in the reference image"

    base_prompt = base_prompt.replace("[PRODUCT]", product_text)

    # 替换场景
    scene_map = {
        "简约白底": "clean white minimalist studio",
        "生活场景": "warm lifestyle home environment",
        "轻奢质感": "luxurious dark marble premium setting",
        "创意平摊": "styled flat lay arrangement on textured surface",
        "氛围大片": "dramatic cinematic atmospheric setting",
        # 新版电商主图方案名
        "电商首图": "clean white minimalist studio",
        "场景展示": "warm lifestyle home environment",
        "细节展示": "close-up product detail studio setting",
        "多角度": "clean white studio multi-angle view",
        "白底图": "pure white background product photo",
    }
    scene_text = scene_map.get(scene_style, "professional studio setting")
    base_prompt = base_prompt.replace("[SCENE]", scene_text)

    # 确保 prompt 包含必要约束
    if "no text" not in base_prompt.lower():
        base_prompt += " No text, no watermarks, no logos, no overlays."

    if "product" in base_prompt.lower() and "EXACTLY" not in base_prompt:
        base_prompt += " The product must remain EXACTLY as shown in the reference image."

    return base_prompt


async def generate_clone_shot(
    provider: AIProvider,
    shot: dict,
    product_image: Optional[str],
    product_info: Optional[dict],
    scene_style: str,
    output_dir: str,
    progress_callback: Optional[Callable] = None,
) -> dict:
    """
    生成单个镜头的克隆视频片段。

    返回: {
        "shot_id": 1,
        "video_path": "/path/to/shot_001.mp4",
        "duration": 5.0,
        "status": "success" | "failed",
        "error": ""
    }
    """
    shot_id = shot["shot_id"]
    analysis = shot.get("analysis", {})

    # 构建 prompt
    prompt = _build_clone_shot_prompt(analysis, product_info, scene_style)
    logger.info(f"[CLONE] Shot {shot_id} prompt: {prompt[:150]}...")

    # 选择源图片：优先用用户产品图，否则用原始帧
    source_image = product_image or shot.get("frame_path", "")

    if not source_image or not os.path.exists(source_image):
        logger.error(f"[CLONE] Shot {shot_id}: no source image available")
        return {
            "shot_id": shot_id,
            "video_path": "",
            "duration": shot.get("duration", 5.0),
            "status": "failed",
            "error": "无可用素材图片",
        }

    # 生成视频片段 — 使用火山引擎即梦 API
    from app.services.volcengine_video import generate_video_jimeng

    clip_filename = f"shot_{shot_id:03d}.mp4"
    clip_path = os.path.join(output_dir, clip_filename)

    try:
        saved = await generate_video_jimeng(
            image_path=source_image,
            prompt=prompt,
            save_path=clip_path,
            frames=121,  # 5s per shot
            aspect_ratio="9:16",
        )

        if saved and os.path.exists(saved):
            logger.info(f"[CLONE] Shot {shot_id} generated: {saved}")
            return {
                "shot_id": shot_id,
                "video_path": saved,
                "duration": shot.get("duration", 5.0),
                "status": "success",
                "error": "",
            }
        else:
            logger.warning(f"[CLONE] Shot {shot_id} generation failed (no output)")
            return {
                "shot_id": shot_id,
                "video_path": "",
                "duration": shot.get("duration", 5.0),
                "status": "failed",
                "error": "AI视频生成未返回结果",
            }

    except Exception as e:
        logger.error(f"[CLONE] Shot {shot_id} error: {e}")
        return {
            "shot_id": shot_id,
            "video_path": "",
            "duration": shot.get("duration", 5.0),
            "status": "failed",
            "error": str(e)[:100],
        }


async def concat_clips(clip_paths: list[str], output_path: str) -> bool:
    """
    FFmpeg concat demuxer 拼接视频片段。
    所有片段必须是相同编码参数（由 Grok Video 输出，通常一致）。
    """
    if not clip_paths:
        return False

    if len(clip_paths) == 1:
        # 只有一个片段，直接复制
        import shutil
        shutil.copy2(clip_paths[0], output_path)
        return True

    # 写 concat list 文件
    concat_list_path = output_path + ".concat.txt"
    with open(concat_list_path, "w") as f:
        for p in clip_paths:
            # 转义单引号
            escaped = p.replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")

    try:
        # 先尝试直接 concat（最快，无需重编码）
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0",
            "-i", concat_list_path,
            "-c", "copy",
            "-movflags", "+faststart",
            output_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)

        if result.returncode == 0 and os.path.exists(output_path):
            logger.info(f"[CLONE] Concat success (stream copy): {output_path}")
            os.remove(concat_list_path)
            return True

        # 如果 stream copy 失败（编码不一致），重新编码拼接
        logger.warning("[CLONE] Stream copy concat failed, re-encoding...")
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0",
            "-i", concat_list_path,
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart",
            output_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        os.remove(concat_list_path)

        if result.returncode == 0 and os.path.exists(output_path):
            logger.info(f"[CLONE] Concat success (re-encoded): {output_path}")
            return True

        logger.error(f"[CLONE] Concat failed: {result.stderr[:300]}")
        return False

    except Exception as e:
        logger.error(f"[CLONE] concat_clips error: {e}")
        if os.path.exists(concat_list_path):
            os.remove(concat_list_path)
        return False


async def clone_video(
    provider: AIProvider,
    task_id: str,
    shots: list[dict],
    product_image: Optional[str],
    product_info: Optional[dict],
    scene_style: str,
    progress_callback: Optional[Callable] = None,
    save_partial_fn: Optional[Callable] = None,
) -> dict:
    """
    执行完整的视频克隆流程：逐镜头生成 + 拼接。

    shots: analyze_shots() 的输出（每个 shot 包含 analysis 字段）
    product_image: 用户上传的产品图路径（可选）
    product_info: 产品信息 dict（可选）
    scene_style: 场景风格

    返回: {
        "status": "video_ready" | "partial" | "failed",
        "message": str,
        "video_url": str,
        "shots": [每个镜头的生成结果],
        "total_shots": int,
        "success_shots": int,
    }
    """
    # ── 限制最大镜头数，避免生成时间过长 ──
    MAX_CLONE_SHOTS = 5
    if len(shots) > MAX_CLONE_SHOTS:
        # 均匀抽样保留关键镜头
        step = len(shots) / MAX_CLONE_SHOTS
        shots = [shots[int(i * step)] for i in range(MAX_CLONE_SHOTS)]
        logger.info(f"[CLONE] Trimmed to {MAX_CLONE_SHOTS} shots for faster generation")

    total = len(shots)
    clips_dir = os.path.join("./generated", task_id, "clips")
    video_dir = os.path.join("./generated", task_id, "video")
    os.makedirs(clips_dir, exist_ok=True)
    os.makedirs(video_dir, exist_ok=True)

    shot_results = []
    success_clips = []

    # 并发生成镜头（4并发，DashScope 异步任务无压力）
    MAX_CONCURRENT_SHOTS = 4
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_SHOTS)
    completed_count = 0
    lock = asyncio.Lock()

    # 后台进度条：镜头生成期间持续递增，防止用户觉得卡住
    _gen_done = asyncio.Event()

    async def _tick_clone_progress():
        """在镜头生成期间每8秒递增进度，避免长时间停在某个数字"""
        p = 25
        hints = [
            "AI 正在渲染镜头画面...",
            "视频帧合成中，请稍候...",
            "精细生成中，画面越来越好...",
            "即将完成镜头生成...",
        ]
        hint_idx = 0
        while not _gen_done.is_set() and p < 85:
            try:
                await asyncio.wait_for(_gen_done.wait(), timeout=8)
                break
            except asyncio.TimeoutError:
                if progress_callback:
                    await progress_callback(p, hints[hint_idx % len(hints)])
                p += 1
                hint_idx += 1

    tick_task = asyncio.create_task(_tick_clone_progress())

    async def _gen_one(i: int, shot: dict) -> dict:
        nonlocal completed_count

        async with semaphore:
            result = await generate_clone_shot(
                provider=provider,
                shot=shot,
                product_image=product_image,
                product_info=product_info,
                scene_style=scene_style,
                output_dir=clips_dir,
            )

        async with lock:
            completed_count += 1
            if progress_callback:
                status_text = "✓" if result["status"] == "success" else "✗"
                pct = 25 + int(65 * completed_count / total)
                await progress_callback(
                    pct,
                    f"镜头 {completed_count}/{total} {status_text}"
                )

        return result

    # 并发执行所有镜头生成
    gen_results = await asyncio.gather(
        *[_gen_one(i, shot) for i, shot in enumerate(shots)],
        return_exceptions=True,
    )

    _gen_done.set()
    await tick_task

    # 按顺序整理结果（拼接需要顺序正确）
    for i, r in enumerate(gen_results):
        if isinstance(r, Exception):
            logger.error(f"[CLONE] Shot {i+1} exception: {r}")
            shot_results.append({
                "shot_id": i + 1, "video_path": "", "duration": 5.0,
                "status": "failed", "error": str(r)[:100],
            })
        else:
            shot_results.append(r)
            if r["status"] == "success":
                success_clips.append(r["video_path"])

    # 拼接
    if not success_clips:
        logger.error(f"[CLONE] task={task_id}: all shots failed")
        result = {
            "status": "failed",
            "message": "所有镜头生成失败，无法拼接视频",
            "video_url": "",
            "shots": shot_results,
            "total_shots": total,
            "success_shots": 0,
        }
        if save_partial_fn:
            await save_partial_fn(task_id, "video", result)
        return result

    if progress_callback:
        await progress_callback(92, "正在拼接视频...")

    final_filename = f"clone_{uuid.uuid4().hex[:8]}.mp4"
    final_path = os.path.join(video_dir, final_filename)

    concat_ok = await concat_clips(success_clips, final_path)

    if concat_ok and os.path.exists(final_path):
        video_url = f"/api/generated/{task_id}/video/{final_filename}"
        status = "video_ready" if len(success_clips) == total else "partial"
        message = "克隆视频已生成" if status == "video_ready" else f"部分镜头生成成功（{len(success_clips)}/{total}）"

        if progress_callback:
            await progress_callback(98, message)

        result = {
            "status": status,
            "message": message,
            "video_url": video_url,
            "shots": shot_results,
            "total_shots": total,
            "success_shots": len(success_clips),
        }
        if save_partial_fn:
            await save_partial_fn(task_id, "video", result)
        return result

    else:
        logger.error(f"[CLONE] task={task_id}: concat failed")
        # 返回第一个成功的片段作为结果
        if success_clips:
            first_clip = os.path.basename(success_clips[0])
            video_url = f"/api/generated/{task_id}/clips/{first_clip}"
            result = {
                "status": "partial",
                "message": f"拼接失败，返回第一个片段（{len(success_clips)}/{total}成功）",
                "video_url": video_url,
                "shots": shot_results,
                "total_shots": total,
                "success_shots": len(success_clips),
            }
        else:
            result = {
                "status": "failed",
                "message": "视频生成失败",
                "video_url": "",
                "shots": shot_results,
                "total_shots": total,
                "success_shots": 0,
            }
        if save_partial_fn:
            await save_partial_fn(task_id, "video", result)
        return result
