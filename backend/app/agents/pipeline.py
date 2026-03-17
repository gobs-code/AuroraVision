"""
Pipeline — Director → Asset → Critic 闭环编排
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
多智能体编排引擎，替代原有的线性管线。
支持 USE_AGENT_PIPELINE 开关回退到原逻辑。
"""

import asyncio
import logging
from typing import Optional, Callable

from app.agents.base import AgentRole, PipelineContext
from app.agents.director import DirectorAgent
from app.agents.asset import AssetAgent
from app.agents.critic import CriticAgent
from app.agents.memory import MemoryAgent
from app.agents.tools import tool_discovery, search_trends
from app.config import get_settings

logger = logging.getLogger("agents.pipeline")
settings = get_settings()


async def run_pipeline(
    task_id: str,
    image_urls: list[str],
    selling_points: str,
    style: str,
    platform: str,
    output_types: list[str],
    progress_callback: Optional[Callable] = None,
    save_partial_fn: Optional[Callable] = None,
    product_info: dict = None,
    user_id: str = "",
    detail_modules: list[str] = None,
    detail_style: str = "modern",
    video_style: str = "product",
    video_duration: int = 30,
) -> tuple[list[dict], dict]:
    """
    多智能体管线入口。

    Flow:
    1. ToolDiscovery → 选择最优工具组合
    2. Memory.recall → 查历史高分经验
    3. Director.plan → 分析产品 + 生成策略
    4. Asset.generate_images → 生成主图
    5. Critic.evaluate → 批次评审
    6. (if fail) Director.adjust → 调整策略 → Asset.retry
    7. Memory.record → 记录经验
    8. 并行: Asset.generate_video + Asset.generate_detail

    Returns:
        (generated_images, product_info) — 与 generate_main_images 兼容
    """
    logger.warning(
        f"[PIPELINE] Starting agent pipeline: task={task_id}, "
        f"style={style}, platform={platform}, outputs={output_types}"
    )

    # ── 初始化上下文 ──
    ctx = PipelineContext(
        task_id=task_id,
        user_id=user_id,
        image_urls=image_urls,
        selling_points=selling_points,
        style=style,
        platform=platform,
        output_types=output_types,
        product_info=product_info,
        max_rounds=settings.PIPELINE_MAX_ROUNDS,
        progress_callback=progress_callback,
        save_partial_fn=save_partial_fn,
        detail_modules=detail_modules or [],
        detail_style=detail_style,
        video_style=video_style,
        video_duration=video_duration,
    )

    # 初始化 Agents
    director = DirectorAgent()
    asset = AssetAgent()
    critic = CriticAgent()
    memory = MemoryAgent()

    # ── Step 1: 工具自发现 ──
    category = (product_info or {}).get("category", "")
    for task_type in output_types:
        tools = tool_discovery.discover(task_type, budget=1.0, category=category)
        ctx.selected_tools = [t.name for t in tools]
        ctx.estimated_cost = tool_discovery.estimate_cost(tools)

    ctx.log(
        AgentRole.DIRECTOR,
        f"工具发现: {len(ctx.selected_tools)} 工具, "
        f"预估成本 ¥{ctx.estimated_cost:.2f}",
    )

    # ── Step 2: 记忆回忆 ──
    if "memory_recall" in ctx.selected_tools:
        try:
            hints = await memory.recall(
                category=category,
                style=style,
                platform=platform,
                min_score=settings.MEMORY_MIN_SCORE,
            )
            ctx.memory_hints = hints
            if hints:
                ctx.log(
                    AgentRole.MEMORY,
                    f"回忆到 {len(hints)} 条历史经验",
                )
        except Exception as e:
            logger.warning(f"[PIPELINE] Memory recall failed: {e}")

    # ── Step 3: 搜索增强（如果选中） ──
    if "trend_search" in ctx.selected_tools:
        try:
            trends = await search_trends(category, platform, style)
            # 将趋势建议加入 memory_hints
            if trends.get("composition_tips"):
                for tip in trends["composition_tips"][:2]:
                    ctx.memory_hints.append(f"趋势建议: {tip}")
            ctx.log(
                AgentRole.DIRECTOR,
                f"趋势分析完成: {len(trends.get('trending_styles', []))} 热门风格",
            )
        except Exception as e:
            logger.warning(f"[PIPELINE] Trend search failed: {e}")

    # ══════════════════════════════════════════
    #  主图生成闭环 (Director → Asset → Critic)
    # ══════════════════════════════════════════

    if "main_image" in output_types:
        # ── Round 1 ──
        ctx.current_round = 0
        ctx = await director.plan(ctx)
        ctx = await asset.generate_images(ctx)
        ctx = await critic.evaluate(ctx)

        # ── Round 2 (if needed) ──
        if not ctx.critic_pass and ctx.current_round < ctx.max_rounds - 1:
            ctx.current_round += 1
            ctx.log(
                AgentRole.DIRECTOR,
                f"第{ctx.current_round + 1}轮调整开始 "
                f"(score={ctx.overall_score:.2f}, retry={ctx.retry_indices})",
            )
            ctx = await director.adjust(ctx)
            # 重新生成（generate_main_images 会生成全部，内含单图 critic）
            ctx = await asset.generate_images(ctx)
            ctx = await critic.evaluate(ctx)

        # ── 记录经验 ──
        try:
            ctx = await memory.record(ctx)
        except Exception as e:
            logger.warning(f"[PIPELINE] Memory record failed: {e}")

    # ══════════════════════════════════════════
    #  视频 + 详情页并行生成（不走闭环）
    # ══════════════════════════════════════════

    parallel = []
    if "video" in output_types:
        parallel.append(asset.generate_video(ctx))
    if "detail_page" in output_types:
        parallel.append(asset.generate_detail(ctx))

    if parallel:
        await asyncio.gather(*parallel, return_exceptions=True)

    # ── 汇总日志 ──
    ctx.log(
        AgentRole.DIRECTOR,
        f"管线完成: {len(ctx.generated_images)} 主图, "
        f"overall_score={ctx.overall_score:.2f}, "
        f"rounds={ctx.current_round + 1}, "
        f"elapsed={ctx.elapsed_ms()}ms",
    )

    logger.warning(
        f"[PIPELINE] Done: task={task_id}, "
        f"images={len(ctx.generated_images)}, "
        f"score={ctx.overall_score:.2f}, "
        f"rounds={ctx.current_round + 1}, "
        f"tools={ctx.selected_tools}"
    )

    return ctx.generated_images, ctx.product_info or {}
