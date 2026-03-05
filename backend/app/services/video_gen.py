import os
import uuid
import logging
from typing import Optional, Callable
from app.services.ai_provider import AIProvider
from app.config import get_settings

logger = logging.getLogger("video_gen")
settings = get_settings()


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


def _build_cinematic_prompt(product_info: dict) -> str:
    """Build a rich, cinematic video prompt based on product analysis."""
    category = product_info.get("category", "product")
    product_name = product_info.get("product_name", "")
    features = product_info.get("features", [])
    style_analysis = product_info.get("style_analysis", "")
    colors = product_info.get("colors", [])

    product_desc = category
    if product_name:
        product_desc = f"{product_name} ({category})"

    features_text = ", ".join(features[:3]) if features else ""
    colors_text = " and ".join(colors[:2]) if colors else ""

    prompt = (
        f"Create a cinematic, visually stunning 15-second product showcase video "
        f"for a premium e-commerce brand. This is a {product_desc}.\n\n"

        f"VISUAL STORYTELLING (must follow this sequence):\n"
        f"- 0-3s: DRAMATIC REVEAL — Start with a tight close-up on an intriguing detail "
        f"of the product (texture, material, logo), with shallow depth of field and "
        f"rack focus pulling back to reveal the full product. Atmospheric particles "
        f"floating in volumetric light.\n"
        f"- 3-7s: HERO ORBIT — Smooth, slow 180-degree orbit around the product at "
        f"a slight low angle (making it look powerful/premium). Dynamic lighting shifts "
        f"as the camera moves — rim light catches edges, creating highlights and "
        f"revealing surface details. "
        f"{'Show off: ' + features_text + '. ' if features_text else ''}\n"
        f"- 7-11s: DETAIL EXPLORATION — Camera glides in for macro-level details: "
        f"stitching, texture, material quality, mechanical parts. Use extremely shallow "
        f"depth of field with creamy bokeh. Light plays across surfaces.\n"
        f"- 11-15s: GRAND FINALE — Pull back to a wide hero shot with the product "
        f"perfectly centered. Dramatic lighting builds to peak intensity — golden hour "
        f"rim light, subtle lens flare, floating light particles settle. The product "
        f"stands majestically in its environment.\n\n"

        f"CINEMATOGRAPHY:\n"
        f"- Camera: Smooth gimbal or dolly movements, NO handheld shake\n"
        f"- Lighting: Cinematic three-point setup with dramatic rim light, "
        f"volumetric god rays, subtle lens flares\n"
        f"- Atmosphere: Floating dust/light particles, subtle fog/mist for depth\n"
        f"- Color grading: Premium {'warm tones with ' + colors_text + ' accents' if colors_text else 'cinematic color palette'}\n"
        f"- {'Style: ' + style_analysis if style_analysis else ''}\n"
        f"- Background: Rich, layered environment with depth (not plain/flat)\n"
        f"- Speed: Elegant slow motion feel, smooth easing on all movements\n\n"

        f"ABSOLUTE RULES:\n"
        f"- Keep the product EXACTLY as shown in the image, do NOT modify it\n"
        f"- No text, no watermarks, no logos, no UI elements\n"
        f"- No abrupt cuts or jarring transitions — everything flows smoothly\n"
        f"- Quality: 4K cinematic, photorealistic, flagship store commercial quality\n"
        f"- This should look like a ¥100,000+ brand commercial, NOT a simple slideshow"
    )
    return prompt


async def generate_video(
    provider: AIProvider,
    task_id: str,
    product_info: dict,
    image_urls: list[str],
    progress_callback: Optional[Callable] = None,
    uploaded_image_urls: list[str] = None,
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

    # Build cinematic video prompt
    video_prompt = _build_cinematic_prompt(product_info)
    logger.info(f"[VIDEO_GEN] Video prompt built, length={len(video_prompt)}")

    if progress_callback:
        await progress_callback(88, "正在用 AI 生成电影级视频...")

    # Try Grok Video generation
    video_filename = f"{uuid.uuid4()}.mp4"
    video_path = os.path.join(output_dir, video_filename)

    saved = await provider.generate_product_video(
        image_path=source_image,
        prompt=video_prompt,
        save_path=video_path,
    )

    if saved and os.path.exists(saved):
        video_url = f"/api/generated/{task_id}/video/{video_filename}"
        logger.info(f"[VIDEO_GEN] ✅ Grok Video generated: {video_url}")

        if progress_callback:
            await progress_callback(98, "视频生成完成！")

        return {
            "status": "video_ready",
            "message": "AI视频已生成",
            "script": {"source": "grok-video", "prompt": video_prompt[:200]},
            "video_url": video_url,
        }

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
    script = await provider.generate_video_script(product_info, image_urls)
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

    return {
        "status": "video_ready",
        "message": "视频已生成",
        "script": script,
        "video_url": video_url,
    }
