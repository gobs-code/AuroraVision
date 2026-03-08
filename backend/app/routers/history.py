"""Legacy history router — redirects to app.api.history for the actual implementation."""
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


def _extract_first_url(img_list) -> str:
    """从图片列表中提取第一个可用的 URL"""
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


def _parse_json_field(value):
    """解析可能是 JSON 字符串的字段"""
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return None
    return value


@router.get("/history", response_model=HistoryListResponse)
async def get_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    output_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    base_query = select(Task).where(Task.user_id == user.id)

    if search and search.strip():
        keyword = f"%{search.strip()}%"
        base_query = base_query.where(
            or_(Task.selling_points.ilike(keyword), Task.style.ilike(keyword))
        )

    if output_type and output_type.strip():
        base_query = base_query.where(
            Task.output_types.cast(str).contains(output_type.strip())
        )

    count_result = await db.execute(
        select(func.count()).select_from(base_query.subquery())
    )
    total = count_result.scalar() or 0

    result = await db.execute(
        base_query.order_by(desc(Task.created_at))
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

        # 解析 results
        results_data = _parse_json_field(t.results)
        if not isinstance(results_data, dict):
            results_data = None

        if results_data:
            thumb_url = _extract_first_url(results_data.get("main_images") or [])
            if not thumb_url:
                thumb_url = _extract_first_url(results_data.get("detail_pages") or [])
            if not thumb_url:
                video = results_data.get("video")
                if isinstance(video, dict):
                    thumb_url = video.get("cover", "") or video.get("thumbnail", "") or ""

        # 解析 input_images 作为 fallback
        input_imgs = _parse_json_field(t.input_images)
        if not isinstance(input_imgs, list):
            input_imgs = []

        if not thumb_url and input_imgs:
            thumb_url = _extract_first_url(input_imgs)

        if thumb_url and not thumb_url.startswith("http"):
            thumbnail = f"{site_url}{thumb_url}"
        elif thumb_url:
            thumbnail = thumb_url

        # 解析 output_types（兼容 JSON 字符串和 list）
        ot_data = t.output_types
        if isinstance(ot_data, str):
            try:
                ot_data = json.loads(ot_data)
            except (json.JSONDecodeError, TypeError):
                ot_data = []
        if not isinstance(ot_data, list):
            ot_data = []

        try:
            items.append(HistoryItem(
                id=t.id,
                status=t.status or "",
                selling_points=t.selling_points or "",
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
