"""
视频克隆翻拍 API 端点。
分两步：1) 分析视频 → 2) 确认后生成克隆视频。
"""
import os
import logging
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User, Task, CreditLog
from app.auth import get_current_user
from app.config import get_settings

logger = logging.getLogger("clone_video")
router = APIRouter(prefix="/api/video-clone", tags=["video-clone"])
settings = get_settings()

CREDITS_PER_SHOT = 2


# ── Request / Response Models ──

class AnalyzeRequest(BaseModel):
    video_url: str | None = None      # 视频链接（HTTP / 电商平台 / 短视频平台）
    upload_id: str | None = None      # 上传的视频文件ID（通过 /api/upload-video 获得）
    task_id: str | None = None        # 可选，客户端预生成 UUID


class AnalyzeResponse(BaseModel):
    task_id: str
    message: str


class CloneGenerateRequest(BaseModel):
    task_id: str                       # analyze 阶段的 task_id
    shot_ids: list[int] | None = None  # 用户选择的镜头（None=全部）
    product_images: list[str] = []     # 用户产品图 URL 列表
    product_info: str = ""             # 产品卖点文字
    scene_style: str = "简约白底"


class CloneGenerateResponse(BaseModel):
    task_id: str
    credits_cost: int
    message: str


# ── Endpoints ──

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_video(
    req: AnalyzeRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Step 1: 提交视频进行分析。
    后台下载视频 → 提取关键帧 → AI 分析各镜头。
    分析阶段免费，不扣积分。
    """
    if not req.video_url and not req.upload_id:
        raise HTTPException(status_code=400, detail="请提供视频链接或上传视频文件")

    # 创建分析任务
    task_kwargs = dict(
        user_id=user.id,
        task_type="video_clone",
        status="analyzing",
        selling_points=req.video_url or "",
        output_types=["video"],
        credits_cost=0,  # 分析阶段免费
    )
    if req.task_id:
        task_kwargs["id"] = req.task_id

    task = Task(**task_kwargs)
    db.add(task)
    await db.commit()
    await db.refresh(task)

    logger.info(f"[CLONE_API] Analyze task created: id={task.id}, user={user.id}, url={req.video_url}")

    # 后台执行分析
    from app.workers.task_worker import run_clone_analysis
    from app.main import manager

    background_tasks.add_task(
        run_clone_analysis,
        task.id,
        req.video_url,
        req.upload_id,
        user.id,
        ws_manager=manager,
    )

    return AnalyzeResponse(task_id=task.id, message="视频分析已开始")


@router.get("/analyze/{task_id}")
async def get_analysis_result(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    获取视频分析结果。
    前端轮询此接口等待分析完成，然后渲染分镜预览。
    """
    from sqlalchemy import select
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user.id)
    )
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    results = task.results or {}

    # 分析完成
    if task.status == "analyzed":
        shots = results.get("shot_analysis", [])
        meta = results.get("video_metadata", {})
        estimated_cost = len(shots) * CREDITS_PER_SHOT

        # 构建帧预览 URL
        for shot in shots:
            if "frame_filename" in shot:
                shot["frame_url"] = f"/api/generated/{task_id}/frames/{shot['frame_filename']}"

        return {
            "status": "analyzed",
            "shots": shots,
            "video_metadata": meta,
            "estimated_credits": estimated_cost,
            "total_shots": len(shots),
        }

    # 分析中
    if task.status == "analyzing":
        return {
            "status": "analyzing",
            "progress": task.progress,
            "message": results.get("message", "分析中..."),
        }

    # 分析失败
    if task.status == "failed":
        return {
            "status": "failed",
            "message": results.get("error", "视频分析失败"),
        }

    # 其他状态（已进入生成阶段）
    return {
        "status": task.status,
        "progress": task.progress,
        "results": results,
    }


@router.post("/generate", response_model=CloneGenerateResponse)
async def generate_clone(
    req: CloneGenerateRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Step 2: 确认分镜后提交生成。
    扣除积分，后台逐镜头生成 + 拼接。
    """
    from sqlalchemy import select
    result = await db.execute(
        select(Task).where(Task.id == req.task_id, Task.user_id == user.id)
    )
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task.status != "analyzed":
        raise HTTPException(status_code=400, detail=f"任务状态不正确: {task.status}")

    # 获取已分析的镜头
    results = task.results or {}
    all_shots = results.get("shot_analysis", [])

    if not all_shots:
        raise HTTPException(status_code=400, detail="没有可用的镜头分析数据")

    # 筛选用户选择的镜头
    if req.shot_ids:
        selected_shots = [s for s in all_shots if s.get("shot_id") in req.shot_ids]
    else:
        selected_shots = all_shots

    if not selected_shots:
        raise HTTPException(status_code=400, detail="未选择任何镜头")

    # 计算积分消耗
    cost = len(selected_shots) * CREDITS_PER_SHOT
    if user.credits < cost:
        raise HTTPException(
            status_code=400,
            detail=f"积分不足，需要{cost}积分（{len(selected_shots)}个镜头×{CREDITS_PER_SHOT}积分），当前{user.credits}积分"
        )

    # 扣除积分
    user.credits -= cost
    credit_log = CreditLog(user_id=user.id, amount=-cost, reason=f"克隆翻拍视频（{len(selected_shots)}镜头）")
    db.add(credit_log)
    credit_log.task_id = task.id

    # 更新任务状态
    task.status = "processing"
    task.credits_cost = cost
    task.progress = 10

    await db.commit()

    logger.info(f"[CLONE_API] Generate started: task={task.id}, shots={len(selected_shots)}, cost={cost}")

    # 后台执行生成
    from app.workers.task_worker import run_clone_generation
    from app.main import manager

    # 解析用户产品图本地路径
    product_image_path = None
    if req.product_images:
        from app.workers.task_worker import _to_local_file_paths
        local_paths = _to_local_file_paths(req.product_images)
        if local_paths:
            path = local_paths[0]
            if path.startswith("file://"):
                path = path[7:]
            if os.path.exists(path):
                product_image_path = path

    background_tasks.add_task(
        run_clone_generation,
        task.id,
        selected_shots,
        product_image_path,
        req.product_info,
        req.scene_style,
        ws_manager=manager,
    )

    return CloneGenerateResponse(
        task_id=task.id,
        credits_cost=cost,
        message=f"开始生成{len(selected_shots)}个镜头的克隆视频",
    )
