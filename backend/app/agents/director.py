"""
Director Agent — 导演
━━━━━━━━━━━━━━━━━━━━
职责：多模态规划 + 生成策略 + 失败后调整方案
使用 Qwen-VL 分析产品，生成/调整 scheme 策略。
"""

import asyncio
import logging
from dashscope import Generation
from app.agents.base import AgentRole, PipelineContext
from app.ai import get_ai_provider

logger = logging.getLogger("agents.director")


class DirectorAgent:
    """
    导演 Agent：
    1. plan(): 分析产品 + 生成方案（复用现有 understand_product）
    2. adjust(): 根据 Critic 反馈调整低分方案的 prompt
    """

    async def plan(self, ctx: PipelineContext) -> PipelineContext:
        """
        第一阶段：分析产品，生成生成策略。
        如果有 memory_hints，将历史经验注入分析过程。
        """
        ctx.log(AgentRole.DIRECTOR, "开始分析产品并规划生成策略...")

        provider = get_ai_provider()

        # 如果已有 product_info（如上游传入），跳过分析
        if ctx.product_info:
            ctx.log(AgentRole.DIRECTOR, "复用已有商品分析结果")
            ctx.category = ctx.product_info.get("category", "")
            ctx.schemes = ctx.product_info.get("schemes", [])
            return ctx

        # 调用现有的 understand_product
        if ctx.progress_callback:
            await ctx.progress_callback(5, "正在分析商品...")

        product_info = await provider.understand_product(
            ctx.image_urls, ctx.selling_points
        )

        ctx.product_info = product_info
        ctx.category = product_info.get("category", "")
        ctx.schemes = product_info.get("schemes", [])

        # 如果有历史经验，用 Qwen-Max 优化策略
        if ctx.memory_hints:
            ctx.log(
                AgentRole.DIRECTOR,
                f"融入 {len(ctx.memory_hints)} 条历史经验",
            )
            await self._enhance_with_memory(ctx)

        if ctx.progress_callback:
            await ctx.progress_callback(15, "商品分析完成，开始生成...")

        ctx.log(
            AgentRole.DIRECTOR,
            f"规划完成: {ctx.category}, {len(ctx.schemes)} 个方案",
            category=ctx.category,
            scheme_count=len(ctx.schemes),
        )
        return ctx

    async def adjust(self, ctx: PipelineContext) -> PipelineContext:
        """
        调整阶段：根据 Critic 反馈，用 Qwen-Max 改进低分方案的 prompt。
        只调整 retry_indices 中指定的方案。
        """
        if not ctx.retry_indices:
            ctx.log(AgentRole.DIRECTOR, "无需调整，所有方案均合格")
            return ctx

        ctx.log(
            AgentRole.DIRECTOR,
            f"调整 {len(ctx.retry_indices)} 个低分方案: {ctx.retry_indices}",
        )

        feedback = ctx.critic_feedback or "图片质量不足，需要改进"

        for idx in ctx.retry_indices:
            if idx >= len(ctx.schemes):
                continue
            scheme = ctx.schemes[idx]
            old_prompt = scheme.get("bg_prompt", "")

            try:
                new_prompt = await self._improve_prompt(
                    old_prompt, feedback, ctx.category, ctx.style
                )
                if new_prompt and len(new_prompt) > 30:
                    scheme["bg_prompt"] = new_prompt
                    ctx.log(
                        AgentRole.DIRECTOR,
                        f"方案 {idx+1} prompt 已调整",
                        old_len=len(old_prompt),
                        new_len=len(new_prompt),
                    )
            except Exception as e:
                logger.warning(f"[DIRECTOR] Prompt adjustment failed for scheme {idx}: {e}")

        return ctx

    async def _improve_prompt(
        self, old_prompt: str, feedback: str, category: str, style: str
    ) -> str:
        """用 Qwen-Max 改进单个 prompt。"""
        try:
            response = await asyncio.to_thread(
                Generation.call,
                model="qwen-max",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "你是电商产品摄影指导。根据质量反馈改进背景描述 prompt。"
                            "输出仅包含改进后的英文 prompt，不要解释。"
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"品类: {category}\n风格: {style}\n"
                            f"原 prompt: {old_prompt[:300]}\n"
                            f"质量反馈: {feedback}\n\n"
                            "请改进这个 prompt，解决反馈中的问题。"
                            "保持电商产品摄影风格，输出纯英文 prompt。"
                        ),
                    },
                ],
            )
            if response and response.output:
                text = response.output.get("text", "")
                if not text:
                    choices = response.output.get("choices", [])
                    if choices:
                        text = choices[0].get("message", {}).get("content", "")
                return text.strip()
        except Exception as e:
            logger.warning(f"[DIRECTOR] Qwen-Max improve_prompt failed: {e}")
        return ""

    async def _enhance_with_memory(self, ctx: PipelineContext):
        """将历史经验融入 scheme 的 prompt。"""
        hints_text = "; ".join(ctx.memory_hints[:5])
        for scheme in ctx.schemes:
            bg_prompt = scheme.get("bg_prompt", "")
            if bg_prompt:
                scheme["bg_prompt"] = (
                    f"{bg_prompt}. "
                    f"STYLE GUIDANCE (from past high-scoring generations): {hints_text}"
                )
