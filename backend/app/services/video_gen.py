import os
import uuid
import asyncio
import logging
from typing import Optional, Callable
from app.services.ai_provider import AIProvider
from app.services.prompt_engine import prompt_engine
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


async def _trim_static_opening(video_path: str, output_dir: str) -> str:
    """
    检测并裁剪视频开头的静止/冻结帧。
    使用 FFmpeg freezedetect 滤镜找到第一个"解冻"时刻，然后从那里开始裁剪。
    如果没有检测到静止帧，返回原视频。
    """
    import subprocess

    actual = await _get_video_duration_seconds(video_path)
    if actual <= 0:
        return video_path

    # Step 1: 用 freezedetect 检测静止帧区域（噪声阈值 -40dB，最短静止时长 0.5s）
    try:
        detect_cmd = [
            "ffmpeg", "-i", video_path,
            "-vf", "freezedetect=n=-40dB:d=0.5",
            "-f", "null", "-"
        ]
        result = await asyncio.to_thread(
            subprocess.run, detect_cmd,
            capture_output=True, text=True, timeout=30,
        )
        stderr = result.stderr

        # 解析 freezedetect 输出，找 freeze_end（开头静止帧结束时刻）
        # 格式: [freezedetect ... ] freeze_end: 1.500000 freeze_duration: 1.500000
        freeze_end = 0.0
        for line in stderr.split("\n"):
            if "freeze_end" in line and "freeze_duration" in line:
                try:
                    # 提取第一个 freeze_end 的时间
                    parts = line.split("freeze_end:")[1].strip().split()
                    end_time = float(parts[0])
                    # 只关心开头的静止帧（前3秒内开始的）
                    if end_time <= 3.0:
                        freeze_end = end_time
                    break  # 只处理第一个freeze区间
                except (IndexError, ValueError):
                    pass

        if freeze_end < 0.3:
            logger.info(f"[VIDEO_GEN] No significant static opening detected (freeze_end={freeze_end:.2f}s)")
            return video_path

        # Step 2: 从 freeze_end 开始裁剪（留 0.1s 过渡）
        trim_start = max(0, freeze_end - 0.1)
        trimmed_path = os.path.join(output_dir, f"trimmed_{os.path.basename(video_path)}")

        trim_cmd = [
            "ffmpeg", "-y",
            "-ss", f"{trim_start:.3f}",
            "-i", video_path,
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-c:a", "aac",
            "-movflags", "+faststart",
            trimmed_path,
        ]
        logger.info(f"[VIDEO_GEN] Trimming static opening: {trim_start:.2f}s → end (original={actual:.1f}s)")
        trim_result = await asyncio.to_thread(
            subprocess.run, trim_cmd,
            capture_output=True, text=True, timeout=60,
        )

        if trim_result.returncode == 0 and os.path.exists(trimmed_path):
            new_dur = await _get_video_duration_seconds(trimmed_path)
            if new_dur >= 2.0:  # 确保裁剪后至少还有2秒
                logger.info(f"[VIDEO_GEN] ✅ Trimmed static opening: {actual:.1f}s → {new_dur:.1f}s (cut {trim_start:.1f}s)")
                os.remove(video_path)
                return trimmed_path
            else:
                logger.warning(f"[VIDEO_GEN] Trimmed video too short ({new_dur:.1f}s), keeping original")
                os.remove(trimmed_path)
                return video_path
        else:
            logger.warning(f"[VIDEO_GEN] Trim failed: {trim_result.stderr[:200]}")
            return video_path

    except Exception as e:
        logger.warning(f"[VIDEO_GEN] Static trim error: {e}")
        return video_path


async def _optimize_video(video_path: str, output_dir: str, max_duration: float = 10) -> str:
    """
    后处理优化：
    1. 如果视频超过 max_duration 秒，裁剪到 max_duration（AI 模型生成的长视频
       后半段往往动态不足，一帧停留太久）
    2. 添加 movflags +faststart 让视频在小程序中快速开始播放
    """
    import subprocess

    actual = await _get_video_duration_seconds(video_path)
    if actual <= 0:
        return video_path

    need_trim = actual > max_duration + 0.5  # 超过上限才裁剪
    optimized_path = os.path.join(output_dir, f"opt_{os.path.basename(video_path)}")

    try:
        cmd = ["ffmpeg", "-y", "-i", video_path]
        if need_trim:
            cmd.extend(["-t", f"{max_duration:.2f}"])
            logger.info(f"[VIDEO_GEN] Trimming {actual:.1f}s → {max_duration}s")
        cmd.extend([
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac",
            "-movflags", "+faststart",
            optimized_path,
        ])

        result = await asyncio.to_thread(
            subprocess.run, cmd,
            capture_output=True, text=True, timeout=60,
        )

        if result.returncode == 0 and os.path.exists(optimized_path):
            new_dur = await _get_video_duration_seconds(optimized_path)
            if new_dur >= 2.0:
                logger.info(f"[VIDEO_GEN] ✅ Optimized: {actual:.1f}s → {new_dur:.1f}s, faststart enabled")
                os.remove(video_path)
                return optimized_path
            else:
                os.remove(optimized_path)
                return video_path
        else:
            logger.warning(f"[VIDEO_GEN] Optimize failed: {result.stderr[:200]}")
            if os.path.exists(optimized_path):
                os.remove(optimized_path)
            return video_path
    except Exception as e:
        logger.warning(f"[VIDEO_GEN] Optimize error: {e}")
        if os.path.exists(optimized_path):
            os.remove(optimized_path)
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
    """
    产品展款风格 prompt — 千川爆量三段论结构
    参考：《千川素材创作爆量手册》产品展款型
    - 无口播，纯视觉冲击 + 音乐/音效
    - 7-15秒，追求高完播率
    - 集中99%精力打造视觉锤，用视觉穿透卖点
    """
    category = product_info.get("category", "product")
    product_name = product_info.get("product_name", "")
    features = product_info.get("features", [])
    colors = product_info.get("colors", [])
    selling_points = product_info.get("selling_points", "")

    product_desc = product_name if product_name else category
    hero_feature = features[0] if features else "craftsmanship details"
    second_feature = features[1] if len(features) > 1 else "premium quality"
    third_feature = features[2] if len(features) > 2 else "overall design"
    color_mood = f"with {' and '.join(colors[:2])} tones" if colors else "with warm cinematic tones"

    # 产品展示三段论：全局展示(0-3s) → 局部细节(3-7s) → 全局定格(7-10s)
    # 核心原则：先全局再局部！观众先看到完整产品，再看细节
    prompt = (
        f"Premium e-commerce product showcase video for {product_desc}. "
        f"CRITICAL: Camera MUST be moving from frame 1. NO static opening. NO freeze frames. "
        f"Continuous smooth motion throughout. NO humans, NO hands, NO presenter — ONLY the product. "
        f"\n\n"
        f"=== THREE-ACT STRUCTURE ===\n"
        f"[ACT 1: FULL PRODUCT REVEAL 0-3s — 先展示完整产品全貌] "
        f"Start with the COMPLETE product clearly visible in frame — the viewer must immediately "
        f"recognize what the product is. Product centered, occupying 60-70%% of frame. "
        f"Camera slowly orbits around the product at eye level (smooth 45-degree arc), "
        f"showing the overall shape, design, and silhouette from a flattering angle. "
        f"Clean studio background {color_mood}, professional even lighting. "
        f"This establishes WHAT the product is before showing details. "
        f"\n"
        f"[ACT 2: DETAIL EXPLORATION 3-7s — 再深入局部细节] "
        f"Camera smoothly ZOOMS IN to highlight key selling points one by one: "
        f"(1) Slow zoom into {hero_feature} — showing texture, material quality at close range; "
        f"(2) Smooth transition to {second_feature} — camera glides to a new angle, gentle close-up; "
        f"(3) Brief focus on {third_feature} — revealing craftsmanship details. "
        f"Each detail transition is a SMOOTH continuous camera move — no jump cuts. "
        f"Shallow depth of field draws attention to each featured area. "
        f"\n"
        f"[ACT 3: HERO SHOT 7-10s — 回到全局完美定格] "
        f"Camera PULLS BACK to reveal the complete product again in a perfect hero composition. "
        f"Product centered, slightly below eye level, premium three-point lighting. "
        f"Very slow gentle rotation keeps the frame alive. "
        f"This is the final 'I want to buy this' moment — product at its absolute best. "
        f"\n\n"
        f"CAMERA FLOW: WIDE → CLOSE → WIDE (never start from extreme close-up!) "
        f"The product must remain EXACTLY as shown — do not modify, reshape, or distort it. "
        f"Photorealistic 4K quality. Luxury brand commercial aesthetic. "
        f"No text, no watermarks, no logos, no overlays, no humans, no hands."
    )
    return prompt


def _build_presenter_prompt(product_info: dict, video_duration: int = 30) -> str:
    """
    素人口播/达人测评风格 prompt — 千川爆量三段论
    参考：《千川素材创作爆量手册》素人口播型 + 达人测评型
    - 真人安利，同人同音，拉近用户距离
    - 开头3秒制造吸引力 → 中间展示卖点 → 结尾引导转化
    """
    category = product_info.get("category", "product")
    product_name = product_info.get("product_name", "")
    features = product_info.get("features", [])

    product_desc = product_name if product_name else category
    hero_feature = features[0] if features else "its premium quality"
    second_feature = features[1] if len(features) > 1 else "its excellent design"

    prompt = (
        f"A professional product review video with a REAL HUMAN PRESENTER demonstrating {product_desc}. "
        f"This MUST show a person — this is what makes it different from a pure product video. "
        f"CRITICAL: Action begins from frame 1. No static opening. No freeze frames. "
        f"\n\n"
        f"=== PRESENTER VIDEO STRUCTURE ===\n"
        f"[OPENING 0-2s — 真人出镜开场] "
        f"A young attractive Asian woman (waist-up framing, facing camera) is ALREADY holding "
        f"the {product_desc} at chest level. She looks directly at the camera with a warm, "
        f"enthusiastic expression and gestures toward the product — like a livestream host "
        f"introducing today's featured item. The product and the presenter are BOTH clearly visible. "
        f"\n"
        f"[DEMONSTRATION 2-7s — 真人手持展示产品] "
        f"The presenter actively interacts with the product using her hands: "
        f"(1) She holds up the product and slowly rotates it, showing {hero_feature} to the camera; "
        f"(2) She points to {second_feature} with her finger, then turns the product to show another angle; "
        f"(3) She touches/presses/operates the product naturally, demonstrating its quality and features. "
        f"Her facial expressions show genuine approval and excitement. "
        f"Camera stays mostly at medium shot — BOTH the presenter's face and the product "
        f"must be visible throughout. Occasional slight zoom toward product details. "
        f"\n"
        f"[CLOSING 7-10s — 真人推荐收尾] "
        f"Presenter holds the product prominently at chest level, gives a confident smile and nod "
        f"to the camera. She may give a subtle thumbs-up. The product is well-lit and clearly displayed. "
        f"Final frame: presenter + product, warm inviting composition. "
        f"\n\n"
        f"KEY DIFFERENCE FROM PRODUCT VIDEO: This video MUST have a human presenter throughout! "
        f"The presenter's face, upper body, and hands must be clearly visible in EVERY frame. "
        f"Clean simple studio background — solid white or light gray wall only. "
        f"NO floating graphics, NO picture-in-picture, NO overlaid visual elements. "
        f"Only the presenter and the single product she is holding. "
        f"The product must look EXACTLY as shown in the reference image. "
        f"Photorealistic 4K quality. Professional livestream / product review aesthetic. "
        f"No text, no watermarks, no logos, no split screen."
    )
    return prompt


def _build_oral_broadcast_prompt(product_info: dict, video_duration: int = 30) -> str:
    """
    口播视频风格 prompt — 千川情景种草三段论
    参考：《千川素材创作爆量手册》情景种草型
    - 产品置身使用环境，突出生活感
    - 纯产品视觉（配后期语音），无真人出镜
    - 重视场景化展示和卖点视觉表达
    """
    category = product_info.get("category", "product")
    product_name = product_info.get("product_name", "")
    features = product_info.get("features", [])
    colors = product_info.get("colors", [])

    product_desc = product_name if product_name else category
    hero_feature = features[0] if features else "product details"
    second_feature = features[1] if len(features) > 1 else "quality craftsmanship"
    color_mood = f"with {' and '.join(colors[:2])} tones" if colors else "with warm natural tones"

    prompt = (
        f"E-commerce scenario-based product video for {product_desc}. "
        f"CRITICAL: Camera MUST be moving from frame 1. NO static opening. NO freeze frames. "
        f"The video focuses ONLY on the product — NO human, NO presenter, NO hands in frame. "
        f"\n\n"
        f"=== THREE-ACT STRUCTURE (千川情景种草三段论) ===\n"
        f"[ACT 1: HOOK 0-2s — 情景钩子] "
        f"Product revealed in a LIFESTYLE CONTEXT — not just a studio, but a real usage environment. "
        f"Camera slides in from the side with a dramatic reveal, product appears on a "
        f"stylish surface (marble countertop, wooden desk, fabric backdrop) {color_mood}. "
        f"Warm ambient lighting creates an inviting atmosphere. "
        f"\n"
        f"[ACT 2: SHOWCASE 2-7s — 卖点视觉化] "
        f"Camera explores the product in detail with CONTINUOUS smooth motion: "
        f"(1) Slow zoom into {hero_feature} — macro detail showing texture/quality at close range; "
        f"(2) Smooth transition to {second_feature} — slight orbit revealing new angle; "
        f"(3) Pull back to show product in its lifestyle context, natural light play on surface. "
        f"Shallow depth of field draws focus to each selling point as it's featured. "
        f"\n"
        f"[ACT 3: HERO 7-10s — 全貌定格] "
        f"Camera pulls back and slowly orbits to reveal the complete product "
        f"in its beautiful lifestyle setting. Product perfectly lit, occupying the center of frame. "
        f"Gentle continued motion keeps the image alive and premium-feeling. "
        f"\n\n"
        f"The product must remain EXACTLY as shown — do not modify or distort it. "
        f"Photorealistic 4K quality. Premium lifestyle photography aesthetic. "
        f"No text, no watermarks, no logos, no overlays, no humans."
    )
    return prompt


async def _generate_dynamic_video_prompt(
    product_info: dict,
    video_style: str,
    video_duration: int,
) -> Optional[str]:
    """
    用 Qwen-Max + PromptEngine 动态生成视频 prompt。
    如果失败，返回 None，由调用方回退到硬编码模板。
    """
    try:
        from dashscope import Generation

        system_prompt = prompt_engine.build_video_system_prompt(
            product_info=product_info,
            video_style=video_style,
            video_duration=video_duration,
        )

        response = await asyncio.to_thread(
            Generation.call,
            model="qwen-max",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": (
                    f"Generate a detailed video prompt for this {product_info.get('category', 'product')}. "
                    f"Style: {video_style}, Duration: {video_duration}s. "
                    "Output ONLY the prompt text."
                )},
            ],
        )

        if response and response.output:
            text = response.output.get("text", "")
            if not text:
                choices = response.output.get("choices", [])
                if choices:
                    text = choices[0].get("message", {}).get("content", "")
            if text and len(text) > 50:
                logger.info(
                    f"[VIDEO_GEN] Dynamic prompt generated ({len(text)} chars): "
                    f"{text[:100]}..."
                )
                return text

        logger.warning("[VIDEO_GEN] Dynamic prompt empty, falling back to template")
        return None
    except Exception as e:
        logger.warning(f"[VIDEO_GEN] Dynamic prompt generation failed: {e}")
        return None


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
    Generate product short video using Volcengine Jimeng (即梦) ti2v v30 pro.

    Strategy:
    1. Use the BEST generated main image (with professional background) as source
    2. Fall back to uploaded originals only if no generated images available
    3. Build cinematic prompt → submit to Jimeng API → poll → download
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

    # Build video prompt: 先尝试 Qwen-Max 动态生成，失败则回退硬编码模板
    video_prompt = await _generate_dynamic_video_prompt(
        product_info, video_style, video_duration
    )

    if not video_prompt:
        # 回退到硬编码模板
        if video_style == "presenter":
            video_prompt = _build_presenter_prompt(product_info, video_duration=video_duration)
            logger.info(f"[VIDEO_GEN] Using PRESENTER template, duration={video_duration}s")
        elif video_style == "oral_broadcast":
            video_prompt = _build_oral_broadcast_prompt(product_info, video_duration=video_duration)
            logger.info(f"[VIDEO_GEN] Using ORAL_BROADCAST template, duration={video_duration}s")
        else:
            video_prompt = _build_cinematic_prompt(product_info, video_duration=video_duration)
            logger.info(f"[VIDEO_GEN] Using PRODUCT template, duration={video_duration}s")
    else:
        logger.info(f"[VIDEO_GEN] Using DYNAMIC prompt from Qwen-Max, duration={video_duration}s, length={len(video_prompt)}")

    if progress_callback:
        await progress_callback(88, "正在用 AI 生成电影级视频...")

    # ── 使用火山引擎即梦 (Jimeng) 生成视频 ──
    from app.services.volcengine_video import generate_video_jimeng

    video_filename = f"{uuid.uuid4()}.mp4"
    video_path = os.path.join(output_dir, video_filename)

    # 后台逐步递增进度（88→96），避免长时间卡在88%
    _progress_done = asyncio.Event()

    async def _tick_progress():
        p = 89
        hints = [
            "AI 正在生成视频帧...",
            "渲染产品运镜画面中...",
            "合成光影与动态效果...",
            "优化视频画面质量...",
            "精细渲染中，预计还需30秒...",
            "视频帧合成处理中...",
            "最终画面优化中...",
            "即将完成，请稍候...",
        ]
        while not _progress_done.is_set() and p <= 96:
            try:
                await asyncio.wait_for(_progress_done.wait(), timeout=8)
                break  # event set, stop
            except asyncio.TimeoutError:
                if progress_callback:
                    hint = hints[min(p - 89, len(hints) - 1)]
                    await progress_callback(p, hint)
                p += 1

    tick_task = asyncio.create_task(_tick_progress())

    # 即梦参数：5s=121帧, 10s=241帧，竖屏 9:16
    jimeng_frames = 241 if video_duration >= 10 else 121
    saved = await generate_video_jimeng(
        image_path=source_image,
        prompt=video_prompt,
        save_path=video_path,
        frames=jimeng_frames,
        aspect_ratio="9:16",
    )

    _progress_done.set()
    await tick_task

    # 后处理：裁剪开头的静止帧（I2V模型常见问题）
    if saved and os.path.exists(saved):
        saved = await _trim_static_opening(saved, output_dir)

    # 后处理：限制最大时长 + 优化加载速度（faststart）
    if saved and os.path.exists(saved):
        saved = await _optimize_video(saved, output_dir, max_duration=10)

    if saved and os.path.exists(saved):
        # 更新文件名（可能被后处理改了）
        video_filename = os.path.basename(saved)
        video_url = f"/api/generated/{task_id}/video/{video_filename}"
        logger.info(f"[VIDEO_GEN] ✅ Jimeng Video generated: {video_url}")

        if progress_callback:
            await progress_callback(98, "视频生成完成！")

        result = {
            "status": "video_ready",
            "message": "AI视频已生成",
            "script": {"source": "jimeng-ti2v-v30-pro", "prompt": video_prompt[:200]},
            "video_url": video_url,
        }
        if save_partial_fn:
            await save_partial_fn(task_id, "video", result)
        return result

    # Fallback to local Ken Burns rendering
    logger.warning("[VIDEO_GEN] Jimeng Video failed, falling back to Ken Burns rendering")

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
