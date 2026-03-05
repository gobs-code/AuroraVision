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
    Sends a product image + prompt to Grok to generate an AI video.
    Falls back to local Ken Burns rendering if Grok is unavailable.
    """
    output_dir = os.path.join("./generated", task_id, "video")
    os.makedirs(output_dir, exist_ok=True)

    if progress_callback:
        await progress_callback(85, "正在准备视频素材...")

    # Find the best product image to use
    source_image = None

    # Prefer uploaded original images (higher quality)
    if uploaded_image_urls:
        for url in uploaded_image_urls:
            local = _resolve_local_path(url)
            if local and os.path.exists(local):
                source_image = local
                logger.info(f"[VIDEO_GEN] Using uploaded image for video: {local}")
                break

    # Fall back to generated main images
    if not source_image:
        for url in image_urls:
            local = _resolve_local_path(url)
            if local and os.path.exists(local):
                source_image = local
                logger.info(f"[VIDEO_GEN] Using generated image for video: {local}")
                break

    if not source_image:
        logger.error("[VIDEO_GEN] No images available for video generation!")
        return {
            "status": "failed",
            "message": "没有可用的图片素材，无法生成视频",
            "script": {},
            "video_url": "",
        }

    # Build video prompt
    category = product_info.get("category", "商品")
    features = product_info.get("features", [])
    product_name = product_info.get("product_name", "")
    features_text = ", ".join(features[:3]) if features else ""

    video_prompt = (
        f"Create a smooth, professional 15-second e-commerce product showcase video. "
        f"The product is a {category}"
        f"{f' ({product_name})' if product_name else ''}. "
        f"{'Key features: ' + features_text + '. ' if features_text else ''}"
        f"Start with a clean reveal of the product, then slowly rotate or pan around it "
        f"to show different angles. Use soft, professional studio lighting with subtle "
        f"shadows. The background should be clean and minimal. "
        f"The video should feel premium and suitable for a product listing on Tmall or Amazon. "
        f"Smooth camera movement, no abrupt transitions. "
        f"No text, no watermarks, no logos."
    )

    if progress_callback:
        await progress_callback(88, "正在用 AI 生成视频...")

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
            "script": {"source": "grok-video", "prompt": video_prompt},
            "video_url": video_url,
        }

    # Fallback to local Ken Burns rendering
    logger.warning("[VIDEO_GEN] Grok Video failed, falling back to Ken Burns rendering")

    if progress_callback:
        await progress_callback(90, "AI视频生成失败，正在用本地方式渲染...")

    # Collect all images for fallback
    local_images = []
    if uploaded_image_urls:
        for url in uploaded_image_urls:
            local = _resolve_local_path(url)
            if local and os.path.exists(local):
                local_images.append(local)
    for url in image_urls:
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
