import logging
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User, Task, CreditLog
from app.auth import get_current_user
from app.config import get_settings

logger = logging.getLogger("generate")
router = APIRouter(prefix="/api", tags=["generate"])
settings = get_settings()


class GenerateRequest(BaseModel):
    task_id: str | None = None  # Client can provide a pre-generated UUID
    images: list[str]
    selling_points: str
    style: str = "简约白底"
    platform: str = "淘宝800×800"
    output_types: list[str] = ["main_image", "detail_page", "video"]
    # Detail page config
    detail_modules: list[str] = ["hero", "selling_point", "params", "scene"]
    detail_style: str = "modern"
    # Video config
    video_duration: int = 30
    video_style: str = "product"  # "product" 产品展示 | "presenter" 人物讲解
    voice_option: str = "female_warm"
    scene_count: int = 6


class GenerateResponse(BaseModel):
    task_id: str


@router.post("/generate", response_model=GenerateResponse)
async def create_generate_task(
    req: GenerateRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    logger.info(f"[GENERATE] user={user.id}, images={len(req.images)}, style={req.style}")

    cost = settings.GENERATE_COST
    if user.credits < cost:
        raise HTTPException(status_code=400, detail=f"积分不足，需要{cost}积分，当前{user.credits}积分")

    user.credits -= cost
    credit_log = CreditLog(user_id=user.id, amount=-cost, reason="生成电商素材")
    db.add(credit_log)

    task_kwargs = dict(
        user_id=user.id,
        input_images=req.images,
        selling_points=req.selling_points,
        style=req.style,
        platform=req.platform,
        output_types=req.output_types,
        credits_cost=cost,
        status="processing",
    )
    # Use client-provided task_id if given (for instant redirect)
    if req.task_id:
        task_kwargs["id"] = req.task_id
    task = Task(**task_kwargs)
    db.add(task)
    credit_log.task_id = task.id
    await db.commit()
    await db.refresh(task)

    logger.info(f"[GENERATE] Task created: id={task.id}, user={user.id}, credits_left={user.credits}")

    # Dispatch to worker
    from app.workers.task_worker import run_generation
    from app.main import manager

    background_tasks.add_task(
        run_generation,
        task.id, req.images, req.selling_points, req.style, req.platform, req.output_types,
        ws_manager=manager,
        detail_modules=req.detail_modules, detail_style=req.detail_style,
        video_style=req.video_style,
        video_duration=req.video_duration,
    )

    return GenerateResponse(task_id=task.id)
