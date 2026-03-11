import logging
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.database import get_db
from app.models import User, Task
from app.auth import get_current_user

logger = logging.getLogger("tasks")
router = APIRouter(prefix="/api", tags=["tasks"])


class TaskResponse(BaseModel):
    id: str
    status: str
    progress: int
    input_images: list
    selling_points: str
    style: str
    platform: str
    output_types: list
    results: dict
    credits_cost: int
    created_at: str
    completed_at: Optional[str]
    task_type: str = "generate"

    class Config:
        from_attributes = True


class TaskSummary(BaseModel):
    """轻量任务摘要，用于任务列表"""
    id: str
    task_type: str
    status: str
    progress: int
    output_types: list
    credits_cost: int
    created_at: str
    completed_at: Optional[str]
    # 结果概览：图片数 + 是否有视频
    image_count: int = 0
    has_video: bool = False


@router.get("/tasks", response_model=List[TaskSummary])
async def list_tasks(
    status: Optional[str] = Query(None, description="Filter by status: pending/processing/success/failed"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取当前用户的任务列表，按创建时间倒序"""
    query = select(Task).where(Task.user_id == user.id)
    if status:
        # 支持多个状态用逗号分隔: ?status=pending,processing
        statuses = [s.strip() for s in status.split(",")]
        query = query.where(Task.status.in_(statuses))
    query = query.order_by(desc(Task.created_at)).offset(offset).limit(limit)

    result = await db.execute(query)
    tasks = result.scalars().all()

    summaries = []
    for t in tasks:
        results = t.results or {}
        main_imgs = results.get("main_images") or results.get("images") or []
        detail_imgs = results.get("detail_pages") or results.get("detail_images") or []
        video = results.get("video") or results.get("video_url") or ""
        has_video = bool(video and (isinstance(video, str) and video) or (isinstance(video, dict) and video.get("video_url")))

        summaries.append(TaskSummary(
            id=t.id,
            task_type=t.task_type or "generate",
            status=t.status,
            progress=t.progress,
            output_types=t.output_types or [],
            credits_cost=t.credits_cost,
            created_at=t.created_at.isoformat() if t.created_at else "",
            completed_at=t.completed_at.isoformat() if t.completed_at else None,
            image_count=len(main_imgs) + len(detail_imgs),
            has_video=has_video,
        ))

    return summaries


@router.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    logger.info(f"[TASK] Fetching task={task_id}, user={user.id}")

    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user.id)
    )
    task = result.scalar_one_or_none()
    if not task:
        # Debug: check if task exists at all (without user filter)
        result2 = await db.execute(select(Task).where(Task.id == task_id))
        task_any = result2.scalar_one_or_none()
        if task_any:
            logger.warning(f"[TASK] Task {task_id} exists but belongs to user={task_any.user_id}, requesting user={user.id}")
        else:
            logger.warning(f"[TASK] Task {task_id} does NOT exist in database at all")
        raise HTTPException(status_code=404, detail="任务不存在")

    logger.info(f"[TASK] Found task={task_id}, status={task.status}, progress={task.progress}")

    return TaskResponse(
        id=task.id,
        status=task.status,
        progress=task.progress,
        input_images=task.input_images or [],
        selling_points=task.selling_points,
        style=task.style,
        platform=task.platform,
        output_types=task.output_types or [],
        results=task.results or {},
        credits_cost=task.credits_cost,
        created_at=task.created_at.isoformat() if task.created_at else "",
        completed_at=task.completed_at.isoformat() if task.completed_at else None,
        task_type=task.task_type or "generate",
    )
