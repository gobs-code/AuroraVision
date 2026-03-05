import asyncio
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User, Task, CreditLog
from app.auth import get_current_user
from app.config import get_settings
from app.ai import get_ai_provider
from app.services.image_gen import generate_main_images, generate_detail_pages
from app.services.video_gen import generate_video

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
    video_style: str = "dynamic"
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

    # Run generation in background
    background_tasks.add_task(
        run_generation, task.id, req.images, req.selling_points, req.style, req.platform, req.output_types,
        detail_modules=req.detail_modules, detail_style=req.detail_style,
    )

    return GenerateResponse(task_id=task.id)


async def run_generation(
    task_id: str,
    image_urls: list[str],
    selling_points: str,
    style: str,
    platform: str,
    output_types: list[str],
    detail_modules: list[str] = None,
    detail_style: str = "modern",
):
    """Background task to run the full generation pipeline."""
    from app.database import async_session
    from app.main import manager

    provider = get_ai_provider()

    async def progress_callback(progress: int, message: str):
        # Update DB
        async with async_session() as db:
            from sqlalchemy import update
            await db.execute(
                update(Task).where(Task.id == task_id).values(progress=progress)
            )
            await db.commit()
        # Notify WebSocket clients
        await manager.send_progress(task_id, {"progress": progress, "message": message})

    try:
        results = {"main_images": [], "detail_pages": [], "video": None}

        # Generate main images
        if "main_image" in output_types:
            main_images, product_info = await generate_main_images(
                provider, task_id, image_urls, selling_points, style, platform, progress_callback
            )
            results["main_images"] = main_images
        else:
            product_info = await provider.understand_product(image_urls, selling_points)

        # Generate detail pages
        if "detail_page" in output_types:
            detail_pages = await generate_detail_pages(
                provider, task_id, product_info, selling_points, progress_callback,
                detail_modules=detail_modules, detail_style=detail_style,
                image_urls=image_urls,
            )
            results["detail_pages"] = detail_pages

        # Generate video script
        if "video" in output_types:
            video_result = await generate_video(
                provider, task_id, product_info,
                [img.get("url", "") for img in results.get("main_images", [])],
                progress_callback
            )
            results["video"] = video_result

        # Update task as completed
        async with async_session() as db:
            from sqlalchemy import update
            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    status="success",
                    progress=100,
                    results=results,
                    completed_at=datetime.utcnow(),
                )
            )
            await db.commit()

        await manager.send_progress(task_id, {"progress": 100, "message": "生成完成！", "status": "success"})

    except Exception as e:
        print(f"Generation error for task {task_id}: {e}")
        async with async_session() as db:
            from sqlalchemy import update
            await db.execute(
                update(Task).where(Task.id == task_id).values(
                    status="failed",
                    results={"error": str(e)},
                )
            )
            await db.commit()
        await manager.send_progress(task_id, {"progress": 0, "message": f"生成失败: {str(e)}", "status": "failed"})
