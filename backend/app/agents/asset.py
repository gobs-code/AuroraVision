"""
Asset Agent — 资产生成
━━━━━━━━━━━━━━━━━━━━━━
职责：包装现有图片/视频/详情页生成逻辑，统一接口。
"""

import logging
from app.agents.base import AgentRole, PipelineContext
from app.ai import get_ai_provider

logger = logging.getLogger("agents.asset")


class AssetAgent:
    """
    资产生成 Agent：
    薄封装层，将 PipelineContext 转换为现有 generate_* 函数调用。
    """

    async def generate_images(self, ctx: PipelineContext) -> PipelineContext:
        """生成主图（调用现有 generate_main_images，内含 PromptEngine + Critic）。"""
        from app.services.image_gen import generate_main_images

        ctx.log(AgentRole.ASSET, f"开始生成主图, round={ctx.current_round + 1}")

        provider = get_ai_provider()

        images, product_info = await generate_main_images(
            provider=provider,
            task_id=ctx.task_id,
            image_urls=ctx.image_urls,
            selling_points=ctx.selling_points,
            style=ctx.style,
            platform=ctx.platform,
            progress_callback=ctx.progress_callback,
            save_partial_fn=ctx.save_partial_fn,
            product_info=ctx.product_info,
        )

        ctx.generated_images = images
        if product_info:
            ctx.product_info = product_info

        ctx.log(
            AgentRole.ASSET,
            f"主图生成完成: {len(images)} 张",
            image_count=len(images),
            elapsed_ms=ctx.elapsed_ms(),
        )
        return ctx

    async def generate_video(self, ctx: PipelineContext) -> PipelineContext:
        """生成视频（调用现有 generate_video）。"""
        from app.services.video_gen import generate_video

        ctx.log(AgentRole.ASSET, "开始生成视频")

        provider = get_ai_provider()

        video_result = await generate_video(
            provider=provider,
            task_id=ctx.task_id,
            product_info=ctx.product_info or {},
            image_urls=[],  # 不依赖主图，直接用上传原图
            progress_callback=ctx.progress_callback,
            uploaded_image_urls=ctx.image_urls,
            save_partial_fn=ctx.save_partial_fn,
            video_style=ctx.video_style,
            video_duration=ctx.video_duration,
        )

        ctx.video_result = video_result
        ctx.log(
            AgentRole.ASSET,
            f"视频生成完成: {video_result.get('status', 'unknown')}",
        )
        return ctx

    async def generate_detail(self, ctx: PipelineContext) -> PipelineContext:
        """生成详情页（调用现有 generate_detail_pages）。"""
        from app.services.image_gen import generate_detail_pages

        ctx.log(AgentRole.ASSET, "开始生成详情页")

        provider = get_ai_provider()

        pages = await generate_detail_pages(
            provider=provider,
            task_id=ctx.task_id,
            product_info=ctx.product_info or {},
            selling_points=ctx.selling_points,
            progress_callback=ctx.progress_callback,
            detail_modules=ctx.detail_modules or None,
            detail_style=ctx.detail_style,
            image_urls=ctx.image_urls,
            save_partial_fn=ctx.save_partial_fn,
        )

        ctx.detail_pages = pages
        ctx.log(
            AgentRole.ASSET,
            f"详情页生成完成: {len(pages)} 个模块",
        )
        return ctx
