from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func, or_
from app.database import get_db
from app.models import User, Task
from app.auth import get_current_user
from app.config import get_settings

router = APIRouter(prefix="/api", tags=["history"])


class HistoryItem(BaseModel):
    id: str
    status: str
    selling_points: str
    style: str
    platform: str
    output_types: list
    credits_cost: int
    created_at: str
    completed_at: Optional[str]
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

        if t.results and isinstance(t.results, dict):
            main_images = t.results.get("main_images", [])
            detail_pages = t.results.get("detail_pages", [])
            video = t.results.get("video") or {}

            # 优先主图
            if main_images:
                first = main_images[0] if isinstance(main_images[0], dict) else {}
                thumb_url = first.get("url", "") or first.get("image_url", "") or first.get("src", "")

            # 其次详情页（遍历找第一个有 image_url 的）
            if not thumb_url and detail_pages:
                for dp in detail_pages:
                    if isinstance(dp, dict):
                        u = dp.get("url", "") or dp.get("image_url", "") or dp.get("src", "")
                        if u:
                            thumb_url = u
                            break

        # 如果结果里没有图片，用上传的原图做缩略图
        if not thumb_url and t.input_images:
            input_imgs = t.input_images if isinstance(t.input_images, list) else []
            if input_imgs:
                thumb_url = input_imgs[0] if isinstance(input_imgs[0], str) else ""

        if thumb_url and not thumb_url.startswith("http"):
            thumbnail = f"{site_url}{thumb_url}"
        elif thumb_url:
            thumbnail = thumb_url

        items.append(HistoryItem(
            id=t.id,
            status=t.status,
            selling_points=t.selling_points,
            style=t.style,
            platform=t.platform,
            output_types=t.output_types or [],
            credits_cost=t.credits_cost,
            created_at=t.created_at.isoformat() if t.created_at else "",
            completed_at=t.completed_at.isoformat() if t.completed_at else None,
            thumbnail=thumbnail,
        ))

    return HistoryListResponse(items=items, total=total, page=page, page_size=page_size)
