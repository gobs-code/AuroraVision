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

    # 千川三段论：钩子(0-2s) → 卖点视觉锤(2-7s) → 英雄定格(7-10s)
    prompt = (
        f"Premium e-commerce product viral video for {product_desc}. "
        f"CRITICAL: Camera MUST be moving from frame 1. NO static opening. NO freeze frames. "
        f"Continuous dynamic motion throughout. "
        f"\n\n"
        f"=== THREE-ACT STRUCTURE (千川爆量三段论) ===\n"
        f"[ACT 1: HOOK 0-2s — 视觉钩子，制造冲击] "
        f"DRAMATIC extreme close-up macro shot — camera sweeps across product surface at ultra-close range, "
        f"revealing {hero_feature} in stunning detail (texture, material grain, light reflections). "
        f"The tight framing creates mystery and curiosity — viewer cannot immediately tell what the product is. "
        f"Camera speed: FAST lateral sweep with slight upward tilt. "
        f"\n"
        f"[ACT 2: SHOWCASE 2-7s — 卖点视觉锤，多角度展示] "
        f"Camera PULLS BACK dramatically to reveal the full product — this is the 'reveal moment'. "
        f"Then smooth orbital motion around the product showcasing selling points through PURE VISUALS: "
        f"(1) {hero_feature}: angled close-up with rim lighting emphasizing this feature; "
        f"(2) {second_feature}: camera rotates 90° to new angle, slight zoom highlighting this aspect; "
        f"(3) {third_feature}: low-angle hero perspective showing overall quality. "
        f"Each angle transition is SMOOTH with continuous motion — no cuts, no jumps. "
        f"Use SHALLOW DEPTH OF FIELD to draw attention to each feature as it's highlighted. "
        f"\n"
        f"[ACT 3: HERO SHOT 7-10s — 英雄定格，激发购买欲] "
        f"Camera settles into the PERFECT hero composition: product centered, slightly below eye level, "
        f"professional three-point lighting creating golden rim highlights and subtle shadows. "
        f"SLOW gentle rotation (barely perceptible) keeps the frame alive. "
        f"Product fills 60-70% of frame, surrounded by clean premium background. "
        f"This is the 'I want to buy this' moment — the product looks its absolute best. "
        f"\n\n"
        f"=== VISUAL TECHNIQUES (视觉化技巧) ===\n"
        f"• Macro detail shots: show material texture, stitching, finish at extreme close range\n"
        f"• Rim lighting: warm golden edge light creating premium feel\n"
        f"• Shallow DOF: creamy bokeh isolates product from background\n"
        f"• Light play: subtle light reflections moving across product surface\n"
        f"• Studio environment {color_mood}\n"
        f"\n"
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
        f"A young attractive Asian female presenter in a modern bright studio. "
        f"CRITICAL: Motion and action must begin from the very first frame. No static opening. "
        f"No freeze frames. The presenter is already moving when the video starts. "
        f"\n\n"
        f"=== THREE-ACT STRUCTURE (千川素人口播三段论) ===\n"
        f"[ACT 1: HOOK 0-2s — 吸引力开头] "
        f"Presenter is ALREADY holding the {product_desc} and actively gesturing toward camera "
        f"with an excited, surprised expression — as if sharing an amazing discovery with a close friend. "
        f"She brings the product toward the camera for a quick teasing close-up. "
        f"\n"
        f"[ACT 2: SHOWCASE 2-7s — 卖点展示] "
        f"Presenter naturally demonstrates the product: "
        f"(1) Points at and touches {hero_feature}, showing it from multiple angles; "
        f"(2) Rotates the product to reveal {second_feature}, genuine reactions of approval; "
        f"(3) Brief close-up of product in her hands, showing detail and quality. "
        f"Natural, enthusiastic hand gestures — like a professional product reviewer or livestream host. "
        f"\n"
        f"[ACT 3: CTA 7-10s — 引导转化] "
        f"Presenter holds the product at chest level, facing the camera with a warm confident smile, "
        f"nodding approvingly. The product is clearly displayed and well-lit. "
        f"Final pose communicates 'you should definitely get this'. "
        f"\n\n"
        f"Medium shot, waist-up framing, presenter centered in frame. "
        f"The presenter's face and upper body must be FULLY VISIBLE and UNOBSTRUCTED at all times. "
        f"CLEAN simple background ONLY — solid white or light gray studio wall. "
        f"ABSOLUTELY NO floating images, product screenshots, comparison graphics, phone screens, "
        f"price tags, UI elements, picture-in-picture, or any overlaid visual elements in the scene. "
        f"The ONLY objects in the frame are: the presenter and the single product she is holding. "
        f"Nothing should block or cover the presenter's body. "
        f"Natural smooth hand gestures, like a professional product reviewer or livestream host. "
        f"The product must look EXACTLY as shown in the reference image — same shape, color, texture. "
        f"Photorealistic 4K quality, professional product review aesthetic. "
        f"No text, no watermarks, no logos, no overlays, no graphics, no split screen."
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
    elif video_style == "oral_broadcast":
        video_prompt = _build_oral_broadcast_prompt(product_info, video_duration=video_duration)
        logger.info(f"[VIDEO_GEN] Using ORAL_BROADCAST style prompt, duration={video_duration}s, length={len(video_prompt)}")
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

    saved = await provider.generate_product_video(
        image_path=source_image,
        prompt=video_prompt,
        save_path=video_path,
        video_duration=video_duration,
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
