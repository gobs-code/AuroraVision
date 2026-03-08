"""
Async task worker for background generation jobs.
Supports incremental result delivery: each image is saved to DB as soon as it's generated,
so the frontend can show results progressively via polling.
"""
import asyncio
import logging
from datetime import datetime
from sqlalchemy import update, select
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


# ── 增量写入锁（防止并发写同一个 task 的 results 冲突） ──
_task_locks: dict[str, asyncio.Lock] = {}


def _get_task_lock(task_id: str) -> asyncio.Lock:
    if task_id not in _task_locks:
        _task_locks[task_id] = asyncio.Lock()
    return _task_locks[task_id]


async def save_partial(task_id: str, key: str, item):
    """增量保存单个结果到 Task.results[key]。
    key="main_images"/"detail_pages" → 追加到数组
    key="video" → 直接赋值
    使用锁防止并发写入冲突。
    """
    lock = _get_task_lock(task_id)
    async with lock:
        async with async_session() as db:
            result = await db.execute(select(Task).where(Task.id == task_id))
            task = result.scalar_one_or_none()
            if not task:
                return
            r = task.results or {"main_images": [], "detail_pages": [], "video": None}
            if key == "video":
                r["video"] = item
            else:
                r.setdefault(key, []).append(item)
            await db.execute(
                update(Task).where(Task.id == task_id).values(results=r)
            )
            await db.commit()
        logger.info(f"[WORKER] Partial save: task={task_id}, key={key}, total={len(r.get(key, [])) if key != 'video' else 1}")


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
    video_style: str = "product",
):
    """Background task to run the full generation pipeline.
    三路并行：主图 / 详情页 / 视频 同时生成，每张图完成立即写入 DB。
    """
    provider = get_ai_provider()

    # 将相对URL转为本地文件路径（SDK自动上传到OSS）
    image_urls = _to_local_file_paths(image_urls)
    logger.warning(f"[WORKER] task={task_id}, image_urls={image_urls}, output_types={output_types}")

    # 初始化 results 为空结构
    async with async_session() as db:
        await db.execute(
            update(Task).where(Task.id == task_id).values(
                results={"main_images": [], "detail_pages": [], "video": None}
            )
        )
        await db.commit()

    async def progress_callback(progress: int, message: str):
        """更新进度，前端取 max 所以乱序无所谓"""
        async with async_session() as db:
            # 只在新进度更大时更新（避免并行回退）
            await db.execute(
                update(Task).where(
                    Task.id == task_id,
                    Task.progress < progress,
                ).values(progress=progress)
            )
            await db.commit()
        if ws_manager:
            await ws_manager.send_progress(task_id, {"progress": progress, "message": message})

    try:
        # ── Step 1: 分析商品（所有任务的共享依赖） ──
        await progress_callback(5, "正在分析商品...")
        product_info = await provider.understand_product(image_urls, selling_points)
        await progress_callback(15, "商品分析完成，开始并行生成...")

        # ── Step 2: 三路并行生成 ──
        parallel_tasks = []

        if "main_image" in output_types:
            async def _gen_main():
                images, _ = await generate_main_images(
                    provider, task_id, image_urls, selling_points,
                    style, platform, progress_callback,
                    save_partial_fn=save_partial,
                    product_info=product_info,  # 复用已分析的商品信息
                )
                return ("main_images", images)
            parallel_tasks.append(_gen_main())

        if "detail_page" in output_types:
            async def _gen_detail():
                pages = await generate_detail_pages(
                    provider, task_id, product_info, selling_points,
                    progress_callback,
                    detail_modules=detail_modules, detail_style=detail_style,
                    image_urls=image_urls,
                    save_partial_fn=save_partial,  # 新参数：增量存储回调
                )
                return ("detail_pages", pages)
            parallel_tasks.append(_gen_detail())

        if "video" in output_types:
            async def _gen_video():
                video_result = await generate_video(
                    provider, task_id, product_info,
                    [],  # 不再依赖主图 clean_url，直接用上传原图
                    progress_callback,
                    uploaded_image_urls=image_urls,
                    save_partial_fn=save_partial,
                    video_style=video_style,
                )
                return ("video", video_result)
            parallel_tasks.append(_gen_video())

        # 并行执行，任何一个失败不影响其他
        gather_results = await asyncio.gather(*parallel_tasks, return_exceptions=True)

        # ── Step 3: 汇总最终结果 ──
        # 从 DB 读取最新的 results（因为增量写入已经更新过了）
        async with async_session() as db:
            result = await db.execute(select(Task).where(Task.id == task_id))
            task = result.scalar_one()
            final_results = task.results or {}

        has_results = (
            len(final_results.get("main_images", [])) > 0 or
            len(final_results.get("detail_pages", [])) > 0 or
            final_results.get("video") is not None
        )

        # 记录异常
        for r in gather_results:
            if isinstance(r, Exception):
                logger.error(f"[WORKER] task={task_id} parallel task error: {r}")

        if has_results:
            status = "success"
        else:
            status = "failed"
            final_results["error"] = "生成失败：未能生成任何结果，请重试"

        logger.warning(
            f"[WORKER] task={task_id} done. status={status}, "
            f"main_images={len(final_results.get('main_images', []))}, "
            f"detail_pages={len(final_results.get('detail_pages', []))}, "
            f"video={'yes' if final_results.get('video') else 'no'}"
        )

        async with async_session() as db:
            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    status=status, progress=100,
                    results=final_results, completed_at=datetime.utcnow(),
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
    finally:
        # 清理锁
        _task_locks.pop(task_id, None)
