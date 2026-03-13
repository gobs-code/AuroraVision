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
    task_id: str | None = None
    scene_type: str = "main_image"  # product_video/talking_head/main_image/detail_page/viral_clone/livestream_clip
    images: list[str] = []
    selling_points: str = ""
    style: str = "简约白底"
    platform: str = "淘宝800×800"
    output_types: list[str] = ["main_image"]
    # 多模态输入
    reference_video_url: str | None = None
    reference_link: str | None = None
    audio_url: str | None = None
    # Detail page config
    detail_modules: list[str] = ["hero", "selling_point", "params", "scene"]
    detail_style: str = "modern"
    # Video config
    video_duration: int = 30
    video_style: str = "product"  # product / presenter
    voice_option: str = "female_warm"
    voice_emotion: str | None = None
    scene_count: int = 6
    # 口播视频 config
    script_segments: list[dict] | None = None
    avatar_type: str | None = None
    target_language: str | None = None
    # 带货视频 config
    product_video_mode: str | None = None
    quality_enhance_category: str | None = None
    # 人物讲解 config
    presenter_style: str | None = None
    presenter_role: str | None = None
    # 引流直播间
    livestream_mode: str | None = None
    livestream_url: str | None = None


class GenerateResponse(BaseModel):
    task_id: str


# 场景类型 → output_types 映射
SCENE_OUTPUT_MAP = {
    "product_video": ["video"],
    "talking_head": ["video"],
    "oral_broadcast": ["video"],
    "main_image": ["main_image"],
    "detail_page": ["detail_page"],
    "viral_clone": ["video"],
    "livestream_clip": ["video"],
}


@router.post("/generate", response_model=GenerateResponse)
async def create_generate_task(
    req: GenerateRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    scene_type = req.scene_type or "main_image"
    logger.info(f"[GENERATE] user={user.id}, scene={scene_type}, images={len(req.images)}, style={req.style}")

    # 引流直播间暂未开放
    if scene_type == "livestream_clip":
        raise HTTPException(status_code=400, detail="引流直播间功能即将上线，敬请期待")

    cost = settings.GENERATE_COST
    if user.credits < cost:
        raise HTTPException(status_code=400, detail=f"积分不足，需要{cost}积分，当前{user.credits}积分")

    user.credits -= cost
    credit_log = CreditLog(user_id=user.id, amount=-cost, reason=f"生成电商素材({scene_type})")
    db.add(credit_log)

    # 根据 scene_type 自动确定 output_types
    output_types = req.output_types
    if scene_type in SCENE_OUTPUT_MAP:
        output_types = SCENE_OUTPUT_MAP[scene_type]

    # 根据场景类型设置 video_style
    video_style = req.video_style
    if scene_type == "product_video":
        video_style = "product"
    elif scene_type == "talking_head":
        video_style = "presenter"
    elif scene_type == "oral_broadcast":
        video_style = "oral_broadcast"

    # 构建扩展配置
    extra_config = {}
    if req.script_segments:
        extra_config["script_segments"] = req.script_segments
    if req.avatar_type:
        extra_config["avatar_type"] = req.avatar_type
    if req.target_language:
        extra_config["target_language"] = req.target_language
    if req.product_video_mode:
        extra_config["product_video_mode"] = req.product_video_mode
    if req.quality_enhance_category:
        extra_config["quality_enhance_category"] = req.quality_enhance_category
    if req.voice_emotion:
        extra_config["voice_emotion"] = req.voice_emotion
    if req.reference_video_url:
        extra_config["reference_video_url"] = req.reference_video_url
    if req.reference_link:
        extra_config["reference_link"] = req.reference_link
    if req.audio_url:
        extra_config["audio_url"] = req.audio_url
    if req.presenter_style:
        extra_config["presenter_style"] = req.presenter_style
    if req.presenter_role:
        extra_config["presenter_role"] = req.presenter_role
    if req.livestream_mode:
        extra_config["livestream_mode"] = req.livestream_mode
    if req.livestream_url:
        extra_config["livestream_url"] = req.livestream_url

    task_kwargs = dict(
        user_id=user.id,
        task_type="generate",
        scene_type=scene_type,
        input_images=req.images,
        selling_points=req.selling_points,
        style=req.style,
        platform=req.platform,
        output_types=output_types,
        credits_cost=cost,
        status="processing",
        extra_config=extra_config,
    )
    if req.task_id:
        task_kwargs["id"] = req.task_id
    task = Task(**task_kwargs)
    db.add(task)
    credit_log.task_id = task.id
    await db.commit()
    await db.refresh(task)

    logger.info(f"[GENERATE] Task created: id={task.id}, user={user.id}, scene={scene_type}, credits_left={user.credits}")

    # Dispatch to worker
    from app.workers.task_worker import run_generation
    from app.main import manager

    background_tasks.add_task(
        run_generation,
        task.id, req.images, req.selling_points, req.style, req.platform, output_types,
        ws_manager=manager,
        detail_modules=req.detail_modules, detail_style=req.detail_style,
        video_style=video_style,
        video_duration=req.video_duration,
        scene_type=scene_type,
        extra_config=extra_config,
    )

    return GenerateResponse(task_id=task.id)
