import os
import uuid
import asyncio
import logging
from typing import Optional, Callable
from app.services.ai_provider import AIProvider
from app.config import get_settings

logger = logging.getLogger("video_gen")
settings = get_settings()


async def _get_video_duration_seconds(video_path: str) -> float:
    """用 ffprobe 获取视频实际时长（秒）"""
    import subprocess
    try:
        result = await asyncio.to_thread(
            subprocess.run,
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                video_path
            ],
            capture_output=True, text=True, timeout=10,
        )
        return float(result.stdout.strip())
    except Exception as e:
        logger.warning(f"[VIDEO_GEN] ffprobe failed: {e}")
        return 0.0


async def _ensure_video_duration(video_path: str, target_duration: int, output_dir: str) -> str:
    """
    检查视频时长，如果比目标时长短太多，使用 ffmpeg 循环拼接到目标时长。
    允许 ±2 秒的误差。
    """
    import subprocess

    actual = await _get_video_duration_seconds(video_path)
    if actual <= 0:
        logger.warning("[VIDEO_GEN] Cannot determine video duration, skipping extension")
        return video_path

    logger.info(f"[VIDEO_GEN] Video actual={actual:.1f}s, target={target_duration}s")

    # 如果实际时长已经接近目标（误差 ≤ 2秒），不处理
    if actual >= target_duration - 2:
        return video_path

    # 用 ffmpeg -stream_loop 循环拼接到目标时长
    loop_count = int(target_duration / actual) + 1  # 多循环一次确保够长
    extended_path = os.path.join(output_dir, f"extended_{os.path.basename(video_path)}")

    try:
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", str(loop_count),
            "-i", video_path,
            "-t", str(target_duration),
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-c:a", "aac",
            "-movflags", "+faststart",
            extended_path,
        ]
        logger.info(f"[VIDEO_GEN] Extending video: loop={loop_count}, target={target_duration}s")
        result = await asyncio.to_thread(
            subprocess.run, cmd,
            capture_output=True, text=True, timeout=120,
        )
        if result.returncode == 0 and os.path.exists(extended_path):
            final_dur = await _get_video_duration_seconds(extended_path)
            logger.info(f"[VIDEO_GEN] ✅ Extended video: {actual:.1f}s → {final_dur:.1f}s")
            # 删除原始短视频，返回拼接后的
            os.remove(video_path)
            return extended_path
        else:
            logger.error(f"[VIDEO_GEN] ffmpeg extend failed: {result.stderr[:300]}")
            return video_path
    except Exception as e:
        logger.error(f"[VIDEO_GEN] Video extension error: {e}")
        return video_path


def _resolve_local_path(url_or_path: str) -> Optional[str]:
    """Convert various URL formats to local file path."""
    if url_or_path.startswith("file://"):
        return url_or_path[7:]
    if url_or_path.startswith("/api/files/"):
        upload_dir = os.path.abspath(settings.UPLOAD_DIR)
        relative = url_or_path[len("/api/files/"):]
        path = os.path.join(upload_dir, relative)
        if os.path.exists(path):
            return path
    if url_or_path.startswith("/api/generated/"):
        gen_dir = os.path.abspath("./generated")
        relative = url_or_path[len("/api/generated/"):]
        path = os.path.join(gen_dir, relative)
        if os.path.exists(path):
            return path
    return None


def _build_cinematic_prompt(product_info: dict, video_duration: int = 30) -> str:
    """产品环绕展示风格 prompt"""
    category = product_info.get("category", "product")
    product_name = product_info.get("product_name", "")
    features = product_info.get("features", [])
    colors = product_info.get("colors", [])

    product_desc = product_name if product_name else category
    hero_feature = features[0] if features else "craftsmanship details"
    color_mood = f"with {' and '.join(colors[:2])} tones" if colors else "with warm cinematic tones"

    # 根据时长调整镜头运动描述
    if video_duration <= 15:
        motion_desc = (
            f"Quick elegant dolly shot orbiting the product, "
            f"starting from a close-up revealing {hero_feature}, "
            f"then pulling back to show the full product. Fast-paced yet smooth."
        )
    elif video_duration >= 60:
        motion_desc = (
            f"Slow cinematic dolly shot orbiting the product on a clean elevated surface, "
            f"camera starts from a low angle close-up revealing {hero_feature}, "
            f"slowly pulls back and orbits a full 360 degrees showing every angle and detail. "
            f"Multiple smooth transitions between macro close-ups and wide establishing shots."
        )
    else:
        motion_desc = (
            f"Smooth slow-motion dolly shot orbiting the product on a clean elevated surface, "
            f"camera starts from a low angle close-up revealing {hero_feature}, "
            f"then slowly pulls back and orbits 180 degrees to show the full product from all angles."
        )

    prompt = (
        f"Cinematic premium product commercial for {product_desc}, exactly {video_duration} seconds long. "
        f"{motion_desc} "
        f"Professional studio three-point lighting with soft key light, warm rim light creating "
        f"golden edge highlights, and subtle fill light. Shallow depth of field with creamy bokeh background. "
        f"Rich environment {color_mood}, soft atmospheric haze adds depth. "
        f"Smooth continuous camera motion, no cuts, no jumps. "
        f"The product must remain EXACTLY as shown — do not modify, reshape, or distort it. "
        f"Photorealistic 4K quality, luxury brand commercial aesthetic. "
        f"No text, no watermarks, no logos, no overlays. "
        f"IMPORTANT: The video must be exactly {video_duration} seconds in duration."
    )
    return prompt


def _build_presenter_prompt(product_info: dict, video_duration: int = 30) -> str:
    """人物讲解风格 prompt — 真人模特手持产品展示"""
    category = product_info.get("category", "product")
    product_name = product_info.get("product_name", "")
    features = product_info.get("features", [])

    product_desc = product_name if product_name else category
    hero_feature = features[0] if features else "its premium quality"

    # 根据时长调整展示节奏
    if video_duration <= 15:
        action_desc = (
            f"quickly holding a {product_desc} and showcasing it to the camera with a confident smile, "
            f"briefly pointing at {hero_feature}."
        )
    elif video_duration >= 60:
        action_desc = (
            f"confidently holding a {product_desc} in her hands and showcasing it to the camera. "
            f"She smiles naturally and slowly rotates the product, carefully pointing at {hero_feature}, "
            f"demonstrating it from multiple angles, then brings it closer to camera for a detailed reveal, "
            f"and finally holds it up again for a full view."
        )
    else:
        action_desc = (
            f"confidently holding a {product_desc} in her hands and showcasing it to the camera. "
            f"She smiles naturally and slowly rotates the product, pointing at {hero_feature}, "
            f"then brings it closer to camera for a detail reveal."
        )

    prompt = (
        f"A young attractive Asian female presenter in a modern bright studio, "
        f"exactly {video_duration} seconds long. "
        f"{action_desc} "
        f"Medium shot, waist-up framing, presenter centered in frame. "
        f"Clean minimal white/light gray studio background with soft professional lighting. "
        f"Natural smooth hand gestures, like a professional product reviewer or livestream host. "
        f"The product must look EXACTLY as shown in the reference image — same shape, color, texture. "
        f"Photorealistic 4K quality, professional product review aesthetic. "
        f"No text, no watermarks, no logos, no overlays. "
        f"IMPORTANT: The video must be exactly {video_duration} seconds in duration."
    )
    return prompt


async def generate_video(
    provider: AIProvider,
    task_id: str,
    product_info: dict,
    image_urls: list[str],
    progress_callback: Optional[Callable] = None,
    uploaded_image_urls: list[str] = None,
    save_partial_fn: Optional[Callable] = None,
    video_style: str = "product",
    video_duration: int = 30,
) -> dict:
    """
    Generate product short video using Grok Video model.

    Strategy:
    1. Use the BEST generated main image (with professional background) as source
       — these already have lighting, shadows, and rich compositions from Gemini
    2. Fall back to uploaded originals only if no generated images available
    3. Build cinematic, visually rich prompt for Grok Video
    """
    output_dir = os.path.join("./generated", task_id, "video")
    os.makedirs(output_dir, exist_ok=True)

    if progress_callback:
        await progress_callback(85, "正在准备视频素材...")

    # Strategy: prefer generated main images (they have beautiful backgrounds)
    source_image = None

    # First try: generated main images (best quality, with Gemini backgrounds)
    for url in image_urls:
        local = _resolve_local_path(url)
        if local and os.path.exists(local):
            source_image = local
            logger.info(f"[VIDEO_GEN] Using generated image (with bg): {local}")
            break

    # Fallback: uploaded original images
    if not source_image and uploaded_image_urls:
        for url in uploaded_image_urls:
            local = _resolve_local_path(url)
            if local and os.path.exists(local):
                source_image = local
                logger.info(f"[VIDEO_GEN] Fallback to uploaded image: {local}")
                break

    if not source_image:
        logger.error("[VIDEO_GEN] No images available for video generation!")
        return {
            "status": "failed",
            "message": "没有可用的图片素材，无法生成视频",
            "script": {},
            "video_url": "",
        }

    # Build video prompt based on style
    if video_style == "presenter":
        video_prompt = _build_presenter_prompt(product_info, video_duration=video_duration)
        logger.info(f"[VIDEO_GEN] Using PRESENTER style prompt, duration={video_duration}s, length={len(video_prompt)}")
    else:
        video_prompt = _build_cinematic_prompt(product_info, video_duration=video_duration)
        logger.info(f"[VIDEO_GEN] Using PRODUCT style prompt, duration={video_duration}s, length={len(video_prompt)}")

    if progress_callback:
        await progress_callback(88, "正在用 AI 生成电影级视频...")

    # Try Grok Video generation
    video_filename = f"{uuid.uuid4()}.mp4"
    video_path = os.path.join(output_dir, video_filename)

    # 后台逐步递增进度（88→96），避免长时间卡在88%
    _progress_done = asyncio.Event()

    async def _tick_progress():
        p = 89
        hints = ["AI 渲染画面中...", "视频合成处理中...", "精细优化帧画面...", "即将完成..."]
        while not _progress_done.is_set() and p <= 96:
            try:
                await asyncio.wait_for(_progress_done.wait(), timeout=6)
                break  # event set, stop
            except asyncio.TimeoutError:
                if progress_callback:
                    hint = hints[min(p - 89, len(hints) - 1)]
                    await progress_callback(p, hint)
                p += 1

    tick_task = asyncio.create_task(_tick_progress())

    saved = await provider.generate_product_video(
        image_path=source_image,
        prompt=video_prompt,
        save_path=video_path,
        video_duration=video_duration,
    )

    _progress_done.set()
    await tick_task

    # 检查视频实际时长，如果太短则循环拼接到目标时长
    if saved and os.path.exists(saved):
        saved = await _ensure_video_duration(saved, video_duration, output_dir)

    if saved and os.path.exists(saved):
        # 更新文件名（可能被 _ensure_video_duration 改了）
        video_filename = os.path.basename(saved)
        video_url = f"/api/generated/{task_id}/video/{video_filename}"
        logger.info(f"[VIDEO_GEN] ✅ Grok Video generated: {video_url}")

        if progress_callback:
            await progress_callback(98, "视频生成完成！")

        result = {
            "status": "video_ready",
            "message": "AI视频已生成",
            "script": {"source": "grok-video", "prompt": video_prompt[:200]},
            "video_url": video_url,
        }
        if save_partial_fn:
            await save_partial_fn(task_id, "video", result)
        return result

    # Fallback to local Ken Burns rendering
    logger.warning("[VIDEO_GEN] Grok Video failed, falling back to Ken Burns rendering")

    if progress_callback:
        await progress_callback(90, "AI视频生成失败，正在用本地方式渲染...")

    # Collect all images for fallback (prefer generated, then uploaded)
    local_images = []
    for url in image_urls:
        local = _resolve_local_path(url)
        if local and os.path.exists(local):
            local_images.append(local)
    if uploaded_image_urls:
        for url in uploaded_image_urls:
            local = _resolve_local_path(url)
            if local and os.path.exists(local):
                if local not in local_images:
                    local_images.append(local)

    if not local_images:
        return {
            "status": "failed",
            "message": "视频生成失败",
            "script": {},
            "video_url": "",
        }

    # Generate script for Ken Burns fallback
    script = await provider.generate_video_script(product_info, image_urls, video_duration=video_duration)
    logger.info(f"[VIDEO_GEN] Fallback script: {len(script.get('scenes', []))} scenes")

    from app.services.video_renderer import render_video
    fallback_filename = await render_video(script, local_images, output_dir)

    if not fallback_filename:
        return {
            "status": "failed",
            "message": "视频渲染失败",
            "script": script,
            "video_url": "",
        }

    video_url = f"/api/generated/{task_id}/video/{fallback_filename}"
    logger.info(f"[VIDEO_GEN] Fallback video rendered: {video_url}")

    if progress_callback:
        await progress_callback(98, "视频生成完成！")

    result = {
        "status": "video_ready",
        "message": "视频已生成",
        "script": script,
        "video_url": video_url,
    }
    if save_partial_fn:
        await save_partial_fn(task_id, "video", result)
    return result
