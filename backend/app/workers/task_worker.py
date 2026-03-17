"""
Async task worker for background generation jobs.
Supports incremental result delivery: each image is saved to DB as soon as it's generated,
so the frontend can show results progressively via polling.

支持两种模式:
1. Agent Pipeline (USE_AGENT_PIPELINE=True): Director→Asset→Critic 闭环
2. 原有线性模式 (USE_AGENT_PIPELINE=False): 直接调用 generate_*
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
    video_duration: int = 30,
    scene_type: str = "main_image",
    extra_config: dict = None,
):
    """Background task to run the full generation pipeline.
    三路并行：主图 / 详情页 / 视频 同时生成，每张图完成立即写入 DB。
    支持新场景类型：product_video, talking_head, main_image, detail_page, viral_clone, livestream_clip
    """
    if extra_config is None:
        extra_config = {}
    provider = get_ai_provider()

    # 将相对URL转为本地文件路径（SDK自动上传到OSS）
    image_urls = _to_local_file_paths(image_urls)
    logger.warning(f"[WORKER] task={task_id}, scene={scene_type}, image_urls={image_urls}, output_types={output_types}")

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
        settings = get_settings()

        # ══════════════════════════════════════════════════════
        #  模式选择: Agent Pipeline vs 原有线性模式
        # ══════════════════════════════════════════════════════

        if settings.USE_AGENT_PIPELINE:
            # ── Agent Pipeline: Director→Asset→Critic 闭环 ──
            from app.agents.pipeline import run_pipeline

            logger.warning(f"[WORKER] Using Agent Pipeline for task={task_id}")

            # 获取 user_id
            user_id = ""
            async with async_session() as db:
                result = await db.execute(select(Task).where(Task.id == task_id))
                task_record = result.scalar_one_or_none()
                if task_record:
                    user_id = task_record.user_id or ""

            images, product_info = await run_pipeline(
                task_id=task_id,
                image_urls=image_urls,
                selling_points=selling_points,
                style=style,
                platform=platform,
                output_types=output_types,
                progress_callback=progress_callback,
                save_partial_fn=save_partial,
                user_id=user_id,
                detail_modules=detail_modules,
                detail_style=detail_style,
                video_style=video_style,
                video_duration=video_duration,
            )

            # Pipeline 已处理所有 output_types，无需额外 gather
            gather_results = []

        else:
            # ── 原有线性模式（向后兼容） ──
            logger.warning(f"[WORKER] Using legacy linear mode for task={task_id}")

            await progress_callback(5, "正在分析商品...")
            product_info = await provider.understand_product(image_urls, selling_points)
            await progress_callback(15, "商品分析完成，开始并行生成...")

            parallel_tasks = []

            if "main_image" in output_types:
                async def _gen_main():
                    images, _ = await generate_main_images(
                        provider, task_id, image_urls, selling_points,
                        style, platform, progress_callback,
                        save_partial_fn=save_partial,
                        product_info=product_info,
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
                        save_partial_fn=save_partial,
                    )
                    return ("detail_pages", pages)
                parallel_tasks.append(_gen_detail())

            if "video" in output_types:
                async def _gen_video():
                    video_result = await generate_video(
                        provider, task_id, product_info,
                        [],
                        progress_callback,
                        uploaded_image_urls=image_urls,
                        save_partial_fn=save_partial,
                        video_style=video_style,
                        video_duration=video_duration,
                    )
                    return ("video", video_result)
                parallel_tasks.append(_gen_video())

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


# ═══════════════════════════════════════════
# 视频爆款复刻 Worker
# ═══════════════════════════════════════════

async def run_clone_analysis(
    task_id: str,
    video_url: str | None,
    upload_id: str | None,
    user_id: str,
    ws_manager=None,
):
    """后台任务：下载视频 → 提取关键帧 → AI 分析镜头。"""
    import os
    from app.services.video_downloader import download_video, save_uploaded_video, get_video_metadata
    from app.services.frame_extractor import extract_shots
    from app.services.shot_analyzer import analyze_shots

    provider = get_ai_provider()

    async def progress(p: int, msg: str):
        async with async_session() as db:
            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    progress=p, results={"message": msg}
                )
            )
            await db.commit()
        if ws_manager:
            await ws_manager.send_progress(task_id, {"progress": p, "message": msg})

    try:
        # ── Step 1: 获取视频 ──
        await progress(5, "正在下载视频...")

        source_dir = os.path.join("./generated", task_id, "source")
        frames_dir = os.path.join("./generated", task_id, "frames")
        os.makedirs(source_dir, exist_ok=True)
        os.makedirs(frames_dir, exist_ok=True)

        video_path = None
        meta = {}

        if upload_id:
            # 从上传目录找视频
            settings = get_settings()
            upload_dir = os.path.abspath(settings.UPLOAD_DIR)
            # upload_id 格式: {user_id}/{filename}
            possible_path = os.path.join(upload_dir, user_id, upload_id)
            if os.path.exists(possible_path):
                import shutil
                video_path = os.path.join(source_dir, "video.mp4")
                shutil.copy2(possible_path, video_path)
                meta = get_video_metadata(video_path)
            else:
                # 搜索上传目录
                user_upload_dir = os.path.join(upload_dir, user_id)
                if os.path.exists(user_upload_dir):
                    for f in os.listdir(user_upload_dir):
                        if upload_id in f:
                            src = os.path.join(user_upload_dir, f)
                            video_path = os.path.join(source_dir, "video.mp4")
                            import shutil
                            shutil.copy2(src, video_path)
                            meta = get_video_metadata(video_path)
                            break

        elif video_url:
            video_path, meta = await download_video(video_url, source_dir)

        if not video_path or not os.path.exists(video_path):
            error_msg = meta.get("error", "视频获取失败")
            async with async_session() as db:
                await db.execute(
                    update(Task).where(Task.id == task_id).values(
                        status="failed",
                        results={"error": error_msg},
                    )
                )
                await db.commit()
            if ws_manager:
                await ws_manager.send_progress(task_id, {
                    "progress": 0, "message": error_msg, "status": "failed"
                })
            return

        await progress(30, "正在提取关键帧...")

        # ── Step 2: 提取帧 ──
        shots = await extract_shots(video_path, frames_dir)

        if not shots:
            async with async_session() as db:
                await db.execute(
                    update(Task).where(Task.id == task_id).values(
                        status="failed",
                        results={"error": "无法提取视频帧"},
                    )
                )
                await db.commit()
            return

        await progress(50, f"已提取{len(shots)}个镜头，正在AI分析...")

        # ── Step 3: AI 分析 ──
        analyzed_shots = await analyze_shots(shots)

        await progress(90, "分析完成！")

        # ── Step 4: 保存分析结果 ──
        # 序列化 shot 数据（去掉本地路径中的绝对前缀，保留文件名）
        serialized_shots = []
        for s in analyzed_shots:
            serialized_shots.append({
                "shot_id": s["shot_id"],
                "frame_filename": s.get("frame_filename", ""),
                "frame_path": s.get("frame_path", ""),
                "timestamp": s["timestamp"],
                "duration": s["duration"],
                "analysis": s.get("analysis", {}),
            })

        async with async_session() as db:
            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    status="analyzed",
                    progress=100,
                    results={
                        "shot_analysis": serialized_shots,
                        "video_metadata": meta,
                        "source_video_path": video_path,
                    },
                )
            )
            await db.commit()

        if ws_manager:
            await ws_manager.send_progress(task_id, {
                "progress": 100, "message": "视频分析完成！", "status": "analyzed",
                "total_shots": len(serialized_shots),
            })

        logger.info(f"[CLONE_WORKER] Analysis done: task={task_id}, shots={len(serialized_shots)}")

    except Exception as e:
        import traceback
        logger.error(f"[CLONE_WORKER] Analysis failed: task={task_id}, error={e}\n{traceback.format_exc()}")
        async with async_session() as db:
            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    status="failed", results={"error": f"分析失败: {str(e)[:200]}"},
                )
            )
            await db.commit()
        if ws_manager:
            await ws_manager.send_progress(task_id, {
                "progress": 0, "message": f"分析失败: {str(e)[:100]}", "status": "failed"
            })


async def run_clone_generation(
    task_id: str,
    shots: list[dict],
    product_image_path: str | None,
    product_info_text: str,
    scene_style: str,
    ws_manager=None,
):
    """后台任务：逐镜头生成克隆视频 → 拼接。"""
    from app.services.video_clone import clone_video

    provider = get_ai_provider()

    async def progress(p: int, msg: str):
        async with async_session() as db:
            await db.execute(
                update(Task).where(
                    Task.id == task_id,
                    Task.progress < p,
                ).values(progress=p)
            )
            await db.commit()
        if ws_manager:
            await ws_manager.send_progress(task_id, {"progress": p, "message": msg})

    try:
        await progress(15, "开始生成克隆视频...")

        # 构建简单的 product_info dict
        product_info = None
        if product_info_text:
            product_info = {
                "product_name": product_info_text[:50],
                "category": "product",
                "features": [product_info_text[:100]],
            }

        result = await clone_video(
            provider=provider,
            task_id=task_id,
            shots=shots,
            product_image=product_image_path,
            product_info=product_info,
            scene_style=scene_style,
            progress_callback=progress,
            save_partial_fn=save_partial,
        )

        # 更新最终状态
        final_status = "success" if result.get("status") in ("video_ready", "partial") else "failed"
        async with async_session() as db:
            # 保留分析数据，合并视频结果
            db_result = await db.execute(select(Task).where(Task.id == task_id))
            task = db_result.scalar_one()
            existing_results = task.results or {}
            existing_results["video"] = result

            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    status=final_status,
                    progress=100,
                    results=existing_results,
                    completed_at=datetime.utcnow(),
                )
            )
            await db.commit()

        if ws_manager:
            await ws_manager.send_progress(task_id, {
                "progress": 100,
                "message": result.get("message", "完成"),
                "status": final_status,
            })

        logger.info(f"[CLONE_WORKER] Generation done: task={task_id}, status={final_status}")

    except Exception as e:
        import traceback
        logger.error(f"[CLONE_WORKER] Generation failed: task={task_id}, error={e}\n{traceback.format_exc()}")
        async with async_session() as db:
            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    status="failed", results={"error": f"生成失败: {str(e)[:200]}"},
                )
            )
            await db.commit()
        if ws_manager:
            await ws_manager.send_progress(task_id, {
                "progress": 0, "message": f"生成失败: {str(e)[:100]}", "status": "failed"
            })
    finally:
        _task_locks.pop(task_id, None)
