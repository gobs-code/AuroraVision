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
from app.ai.qwen_provider import QwenProvider
from app.services.image_gen import generate_main_images, generate_detail_pages
from app.services.video_gen import generate_video
from app.config import get_settings

logger = logging.getLogger("task_worker")


def _ensure_absolute_urls(image_urls: list[str]) -> list[str]:
    """将相对路径的图片URL转为完整的公网URL，以便AI API能访问。"""
    settings = get_settings()
    site_url = settings.SITE_URL.rstrip("/")
    result = []
    for url in image_urls:
        if url.startswith("/"):
            result.append(f"{site_url}{url}")
        elif not url.startswith("http"):
            result.append(f"{site_url}/{url}")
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
):
    """Background task to run the full generation pipeline."""
    provider = QwenProvider()

    # 将相对URL转为绝对URL
    image_urls = _ensure_absolute_urls(image_urls)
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
                provider, task_id, product_info, selling_points, progress_callback
            )
            results["detail_pages"] = detail_pages

        # Generate video script
        if "video" in output_types:
            video_result = await generate_video(
                provider, task_id, product_info,
                [img.get("url", "") for img in results.get("main_images", [])],
                progress_callback
            )
            results["video"] = video_result

        # Mark task as completed
        logger.warning(f"[WORKER] task={task_id} done. main_images={len(results.get('main_images', []))}, detail_pages={len(results.get('detail_pages', []))}")
        async with async_session() as db:
            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    status="success", progress=100,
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
