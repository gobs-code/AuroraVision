import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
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

    class Config:
        from_attributes = True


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
    )
