from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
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
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Count total
    count_result = await db.execute(
        select(Task).where(Task.user_id == user.id)
    )
    total = len(count_result.scalars().all())

    # Fetch paginated
    result = await db.execute(
        select(Task)
        .where(Task.user_id == user.id)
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
        if t.results and isinstance(t.results, dict):
            main_images = t.results.get("main_images", [])
            if main_images:
                url = main_images[0].get("url", "")
                # 确保返回完整 URL（小程序原生 image 需要）
                if url and not url.startswith("http"):
                    thumbnail = f"{site_url}{url}"
                else:
                    thumbnail = url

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
