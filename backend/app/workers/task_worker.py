"""
Async task worker for background generation jobs.
Currently runs as background tasks in FastAPI.
Can be extracted to a separate worker process (Celery, etc.) for scaling.
"""
import logging
from datetime import datetime
from sqlalchemy import update
from app.database import async_session
from app.models import Task
from app.ai import get_ai_provider
from app.services.image_gen import generate_main_images, generate_detail_pages
from app.services.video_gen import generate_video
from app.config import get_settings

logger = logging.getLogger("task_worker")


def _to_local_file_paths(image_urls: list[str]) -> list[str]:
    """将相对路径的图片URL转为本地 file:// 路径。
    DashScope SDK 会自动将 file:// 路径上传到阿里云 OSS，
    确保 Qwen-VL 100% 能读取到图片，无需依赖公网URL可达性。

    /api/files/{user_id}/xxx.jpg → file:///app/uploads/{user_id}/xxx.jpg
    """
    import os
    settings = get_settings()
    upload_dir = os.path.abspath(settings.UPLOAD_DIR)  # ./uploads → /app/uploads
    result = []
    for url in image_urls:
        if url.startswith("/api/files/"):
            # /api/files/{user_id}/xxx.jpg → {upload_dir}/{user_id}/xxx.jpg
            relative = url[len("/api/files/"):]
            local_path = os.path.join(upload_dir, relative)
            if os.path.exists(local_path):
                result.append(f"file://{local_path}")
                logger.info(f"[WORKER] Image resolved to local: {local_path}")
            else:
                # Fallback to HTTP URL if file not found locally
                site_url = settings.SITE_URL.rstrip("/")
                result.append(f"{site_url}{url}")
                logger.warning(f"[WORKER] Image NOT found locally: {local_path}, falling back to HTTP: {site_url}{url}")
        elif url.startswith("http"):
            result.append(url)
        elif url.startswith("/"):
            site_url = settings.SITE_URL.rstrip("/")
            result.append(f"{site_url}{url}")
        else:
            result.append(url)
    return result


async def run_generation(
    task_id: str,
    image_urls: list[str],
    selling_points: str,
    style: str,
    platform: str,
    output_types: list[str],
    ws_manager=None,
    detail_modules: list[str] = None,
    detail_style: str = "modern",
):
    """Background task to run the full generation pipeline."""
    provider = get_ai_provider()

    # 将相对URL转为本地文件路径（SDK自动上传到OSS）
    image_urls = _to_local_file_paths(image_urls)
    logger.warning(f"[WORKER] task={task_id}, image_urls={image_urls}, output_types={output_types}")

    async def progress_callback(progress: int, message: str):
        async with async_session() as db:
            await db.execute(
                update(Task).where(Task.id == task_id).values(progress=progress)
            )
            await db.commit()
        if ws_manager:
            await ws_manager.send_progress(task_id, {"progress": progress, "message": message})

    try:
        results = {"main_images": [], "detail_pages": [], "video": None}

        # Generate main images
        if "main_image" in output_types:
            main_images, product_info = await generate_main_images(
                provider, task_id, image_urls, selling_points, style, platform, progress_callback
            )
            results["main_images"] = main_images
        else:
            product_info = await provider.understand_product(image_urls, selling_points)

        # Generate detail pages
        if "detail_page" in output_types:
            detail_pages = await generate_detail_pages(
                provider, task_id, product_info, selling_points, progress_callback,
                detail_modules=detail_modules, detail_style=detail_style,
                image_urls=image_urls,
            )
            results["detail_pages"] = detail_pages

        # Generate video (actual MP4)
        if "video" in output_types:
            # Prefer clean images (no text overlay) for video generation
            video_image_urls = [
                img.get("clean_url", "") or img.get("url", "")
                for img in results.get("main_images", [])
            ]
            video_result = await generate_video(
                provider, task_id, product_info,
                video_image_urls,
                progress_callback,
                uploaded_image_urls=image_urls,  # Fallback: original uploaded images
            )
            results["video"] = video_result

        # Check if we actually got any results
        has_results = (
            len(results.get("main_images", [])) > 0 or
            len(results.get("detail_pages", [])) > 0 or
            results.get("video") is not None
        )

        if has_results:
            status = "success"
        else:
            status = "failed"
            results["error"] = "生成失败：未能生成任何结果，请重试"

        logger.warning(f"[WORKER] task={task_id} done. status={status}, main_images={len(results.get('main_images', []))}, detail_pages={len(results.get('detail_pages', []))}")
        async with async_session() as db:
            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    status=status, progress=100,
                    results=results, completed_at=datetime.utcnow(),
                )
            )
            await db.commit()

        if ws_manager:
            await ws_manager.send_progress(task_id, {
                "progress": 100, "message": "生成完成！", "status": "success"
            })

    except Exception as e:
        import traceback
        logger.error(f"[WORKER] task={task_id} FAILED: {e}\n{traceback.format_exc()}")
        async with async_session() as db:
            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    status="failed", results={"error": str(e)},
                )
            )
            await db.commit()
        if ws_manager:
            await ws_manager.send_progress(task_id, {
                "progress": 0, "message": f"生成失败: {str(e)}", "status": "failed"
            })
