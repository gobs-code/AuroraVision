import json
import logging
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func, or_
from app.database import get_db
from app.models import User, Task
from app.auth import get_current_user
from app.config import get_settings

logger = logging.getLogger("history")
router = APIRouter(prefix="/api", tags=["history"])


class HistoryItem(BaseModel):
    id: str
    task_type: str = "generate"
    scene_type: str = "main_image"
    status: str = ""
    selling_points: str = ""
    style: str = ""
    platform: str = ""
    output_types: list = []
    credits_cost: int = 0
    created_at: str = ""
    completed_at: Optional[str] = None
    thumbnail: Optional[str] = None


class HistoryListResponse(BaseModel):
    items: list[HistoryItem]
    total: int
    page: int
    page_size: int


@router.get("/history", response_model=HistoryListResponse)
async def get_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None, description="搜索关键词（匹配卖点）"),
    output_type: Optional[str] = Query(None, description="输出类型过滤：主图/详情页/视频"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Base query
    base_query = select(Task).where(Task.user_id == user.id)

    # Search filter: match selling_points
    if search and search.strip():
        keyword = f"%{search.strip()}%"
        base_query = base_query.where(
            or_(
                Task.selling_points.ilike(keyword),
                Task.style.ilike(keyword),
            )
        )

    # Output type filter: check if output_types JSON array contains the value
    # SQLite uses json_each for array containment; for simplicity, use LIKE on the JSON string
    if output_type and output_type.strip():
        ot = output_type.strip()
        base_query = base_query.where(
            Task.output_types.cast(str).contains(ot)
        )

    # Count total
    count_query = select(func.count()).select_from(base_query.subquery())
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0

    # Fetch paginated
    result = await db.execute(
        base_query
        .order_by(desc(Task.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    tasks = result.scalars().all()

    settings = get_settings()
    site_url = settings.SITE_URL.rstrip("/")

    items = []
    for t in tasks:
        thumbnail = None
        thumb_url = ""

        # ── 解析 results（兼容 JSON 字符串和 dict） ──
        results_data = t.results
        if isinstance(results_data, str):
            try:
                results_data = json.loads(results_data)
            except (json.JSONDecodeError, TypeError):
                results_data = None
        if not isinstance(results_data, dict):
            results_data = None

        if results_data:
            main_images = results_data.get("main_images") or []
            detail_pages = results_data.get("detail_pages") or []

            # 从任意图片列表提取第一个可用 URL
            def _extract_first_url(img_list):
                if not isinstance(img_list, list):
                    return ""
                for item in img_list:
                    if isinstance(item, str) and item:
                        return item
                    if isinstance(item, dict):
                        for key in ("url", "image_url", "src", "thumbnail"):
                            v = item.get(key, "")
                            if v and isinstance(v, str):
                                return v
                return ""

            # 优先主图
            thumb_url = _extract_first_url(main_images)

            # 其次详情页
            if not thumb_url:
                thumb_url = _extract_first_url(detail_pages)

            # 视频封面
            if not thumb_url:
                video = results_data.get("video")
                if isinstance(video, dict):
                    thumb_url = video.get("cover", "") or video.get("thumbnail", "") or video.get("poster", "") or ""
                elif isinstance(video, str) and video:
                    # video 本身是 URL，不适合做缩略图
                    pass

            # 爆款复刻（video_clone）任务：从 shot_analysis 取第一帧
            if not thumb_url:
                shots = results_data.get("shot_analysis") or []
                if isinstance(shots, list):
                    for shot in shots:
                        if isinstance(shot, dict):
                            fname = shot.get("frame_filename", "")
                            furl = shot.get("frame_url", "")
                            if furl:
                                thumb_url = furl
                                break
                            elif fname and t.id:
                                thumb_url = f"/api/generated/{t.id}/frames/{fname}"
                                break

        # ── 解析 input_images（兼容 JSON 字符串和 list） ──
        input_imgs = t.input_images
        if isinstance(input_imgs, str):
            try:
                input_imgs = json.loads(input_imgs)
            except (json.JSONDecodeError, TypeError):
                input_imgs = None
        if not isinstance(input_imgs, list):
            input_imgs = []

        # 用上传的原图做缩略图（对所有任务类型都生效）
        if not thumb_url and input_imgs:
            for img in input_imgs:
                if isinstance(img, str) and img:
                    thumb_url = img
                    break
                if isinstance(img, dict):
                    for key in ("url", "image_url", "src"):
                        v = img.get(key, "")
                        if v and isinstance(v, str):
                            thumb_url = v
                            break
                if thumb_url:
                    break

        # ── 构建完整 URL ──
        if thumb_url and not thumb_url.startswith("http"):
            thumbnail = f"{site_url}{thumb_url}"
        elif thumb_url:
            thumbnail = thumb_url

        if not thumbnail:
            logger.warning(
                f"[HISTORY] No thumbnail for task={t.id}, "
                f"output_types={t.output_types}, status={t.status}, "
                f"results_keys={list(results_data.keys()) if results_data else None}, "
                f"main_images_len={len(results_data.get('main_images', [])) if results_data else 0}, "
                f"detail_pages_len={len(results_data.get('detail_pages', [])) if results_data else 0}, "
                f"input_images_type={type(t.input_images).__name__}, "
                f"input_images_len={len(input_imgs)}"
            )

        # 解析 output_types（兼容 JSON 字符串和 list）
        ot_data = t.output_types
        if isinstance(ot_data, str):
            try:
                ot_data = json.loads(ot_data)
            except (json.JSONDecodeError, TypeError):
                ot_data = []
        if not isinstance(ot_data, list):
            ot_data = []

        # 截断过长的 selling_points（视频脚本可能很长）
        sp = (t.selling_points or "").replace("\r\n", " ").replace("\n", " ").strip()
        if len(sp) > 50:
            sp = sp[:50] + "..."

        try:
            items.append(HistoryItem(
                id=t.id,
                task_type=t.task_type or "generate",
                scene_type=getattr(t, "scene_type", None) or "main_image",
                status=t.status or "",
                selling_points=sp,
                style=t.style or "",
                platform=t.platform or "",
                output_types=ot_data,
                credits_cost=t.credits_cost or 0,
                created_at=t.created_at.isoformat() if t.created_at else "",
                completed_at=t.completed_at.isoformat() if t.completed_at else None,
                thumbnail=thumbnail,
            ))
        except Exception as e:
            logger.error(f"[HISTORY] Failed to build HistoryItem for task={t.id}: {e}")
            continue

    return HistoryListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/history/debug/{task_id}")
async def debug_task_thumbnail(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """临时调试接口：查看任务的原始数据和缩略图提取过程"""
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user.id)
    )
    task = result.scalar_one_or_none()
    if not task:
        return {"error": "task not found"}

    results_raw = task.results
    results_type = type(results_raw).__name__
    input_images_raw = task.input_images
    input_images_type = type(input_images_raw).__name__

    # Parse
    results_data = results_raw
    if isinstance(results_data, str):
        try:
            results_data = json.loads(results_data)
        except Exception:
            results_data = None

    input_imgs = input_images_raw
    if isinstance(input_imgs, str):
        try:
            input_imgs = json.loads(input_imgs)
        except Exception:
            input_imgs = None

    return {
        "task_id": task.id,
        "status": task.status,
        "output_types": task.output_types,
        "results_raw_type": results_type,
        "results_parsed": results_data,
        "input_images_raw_type": input_images_type,
        "input_images_parsed": input_imgs,
        "main_images_count": len(results_data.get("main_images", [])) if isinstance(results_data, dict) else 0,
        "detail_pages_count": len(results_data.get("detail_pages", [])) if isinstance(results_data, dict) else 0,
        "has_video": bool(results_data.get("video")) if isinstance(results_data, dict) else False,
    }
