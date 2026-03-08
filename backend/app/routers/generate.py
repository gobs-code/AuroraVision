from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User, Task, CreditLog
from app.auth import get_current_user
from app.config import get_settings
from app.workers.task_worker import run_generation

router = APIRouter(prefix="/api", tags=["generate"])
settings = get_settings()


class GenerateRequest(BaseModel):
    images: list[str]  # file URLs (not IDs for simplicity)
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
    # Check credits
    cost = settings.GENERATE_COST
    if user.credits < cost:
        raise HTTPException(status_code=400, detail=f"积分不足，需要{cost}积分，当前{user.credits}积分")

    # Deduct credits
    user.credits -= cost
    credit_log = CreditLog(
        user_id=user.id,
        amount=-cost,
        reason="生成电商素材",
    )
    db.add(credit_log)

    # Create task
    task = Task(
        user_id=user.id,
        input_images=req.images,
        selling_points=req.selling_points,
        style=req.style,
        platform=req.platform,
        output_types=req.output_types,
        credits_cost=cost,
        status="processing",
    )
    db.add(task)
    credit_log.task_id = task.id
    await db.commit()
    await db.refresh(task)

    # Get WebSocket manager for real-time updates
    try:
        from app.main import manager as ws_manager
    except ImportError:
        ws_manager = None

    # Run generation in background (uses task_worker with parallel + incremental delivery)
    background_tasks.add_task(
        run_generation,
        task.id, req.images, req.selling_points, req.style, req.platform, req.output_types,
        ws_manager=ws_manager,
        detail_modules=req.detail_modules, detail_style=req.detail_style,
        video_style=req.video_style,
        video_duration=req.video_duration,
    )

    return GenerateResponse(task_id=task.id)
