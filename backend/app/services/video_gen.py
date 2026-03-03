import os
import logging
from typing import Optional, Callable
from app.services.ai_provider import AIProvider
from app.services.video_renderer import render_video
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
    Generate actual product short video (MP4):
    1. Generate video script with AI
    2. Collect product images (uploaded + generated)
    3. Render video with Ken Burns effects, text overlays, transitions
    """
    output_dir = os.path.join("./generated", task_id, "video")
    os.makedirs(output_dir, exist_ok=True)

    if progress_callback:
        await progress_callback(85, "正在生成视频脚本...")

    # Step 1: Generate script
    script = await provider.generate_video_script(product_info, image_urls)
    logger.info(f"[VIDEO_GEN] Script generated: {len(script.get('scenes', []))} scenes")

    if progress_callback:
        await progress_callback(88, "视频脚本完成，正在收集素材...")

    # Step 2: Collect all available images (prefer uploaded originals)
    local_images = []

    # First add uploaded product images (original high-quality)
    if uploaded_image_urls:
        for url in uploaded_image_urls:
            local = _resolve_local_path(url)
            if local and os.path.exists(local):
                local_images.append(local)
                logger.info(f"[VIDEO_GEN] Using uploaded image: {local}")

    # Then add generated main images
    for url in image_urls:
        local = _resolve_local_path(url)
        if local and os.path.exists(local):
            if local not in local_images:
                local_images.append(local)
                logger.info(f"[VIDEO_GEN] Using generated image: {local}")

    if not local_images:
        logger.error("[VIDEO_GEN] No images available for video rendering!")
        return {
            "status": "failed",
            "message": "没有可用的图片素材，无法生成视频",
            "script": script,
            "video_url": "",
        }

    logger.info(f"[VIDEO_GEN] Total images for video: {len(local_images)}")

    if progress_callback:
        await progress_callback(90, f"正在渲染视频（{len(local_images)}张素材）...")

    # Step 3: Render actual video
    video_filename = await render_video(script, local_images, output_dir)

    if not video_filename:
        logger.error("[VIDEO_GEN] Video rendering failed")
        return {
            "status": "script_ready",
            "message": "视频渲染失败，已生成脚本",
            "script": script,
            "video_url": "",
        }

    video_url = f"/api/generated/{task_id}/video/{video_filename}"
    logger.info(f"[VIDEO_GEN] Video rendered: {video_url}")

    if progress_callback:
        await progress_callback(98, "视频生成完成！")

    return {
        "status": "video_ready",
        "message": "视频已生成",
        "script": script,
        "video_url": video_url,
    }
