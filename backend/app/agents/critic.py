"""
Critic Agent — 评审
━━━━━━━━━━━━━━━━━━━
职责：单图评分（已在 image_gen 内完成）+ 批次多样性 + 整体美学评审
"""

import os
import asyncio
import logging
from app.agents.base import AgentRole, PipelineContext
from app.services.quality_critic import quality_critic
from app.config import get_settings

logger = logging.getLogger("agents.critic")
settings = get_settings()


class CriticAgent:
    """
    评审 Agent：
    1. 批次多样性检查（perceptual hash）
    2. 整体美学评审（Qwen-VL 看全部生成图）
    3. 标记需要重生的方案
    """

    async def evaluate(self, ctx: PipelineContext) -> PipelineContext:
        """
        综合评估生成结果。
        单图质检已经在 image_gen.py 的 gen_ai_scene 中完成（PromptEngine + QualityCritic）。
        这里做批次级评审。
        """
        ctx.log(AgentRole.CRITIC, f"开始批次评审, {len(ctx.generated_images)} 张图")

        if len(ctx.generated_images) < 2:
            ctx.critic_pass = len(ctx.generated_images) > 0
            ctx.overall_score = 0.7 if ctx.critic_pass else 0.0
            ctx.log(AgentRole.CRITIC, f"图片不足，跳过批次评审 (pass={ctx.critic_pass})")
            return ctx

        # ── 1. 批次多样性检查 ──
        image_paths = self._collect_image_paths(ctx)
        if image_paths:
            diversity = quality_critic.check_batch_diversity(image_paths)
            ctx.diversity_ok = diversity["diverse"]
            ctx.log(
                AgentRole.CRITIC,
                f"多样性检查: diverse={diversity['diverse']}, "
                f"avg_distance={diversity['avg_distance']}, "
                f"similar_pairs={diversity['pairs_too_similar']}",
            )

            # 标记需要重生的图（太相似的那张）
            if not diversity["diverse"]:
                for i, j in diversity["pairs_too_similar"]:
                    if j not in ctx.retry_indices and j > 0:  # 不重生白底图(index=0)
                        ctx.retry_indices.append(j)

        # ── 2. 整体美学评审 ──
        aesthetic_score = await self._aesthetic_review(image_paths, ctx)

        # ── 3. 综合评分 ──
        # 多样性占 30%，美学占 70%
        diversity_score = 1.0 if ctx.diversity_ok else 0.5
        ctx.overall_score = round(diversity_score * 0.3 + aesthetic_score * 0.7, 3)

        # 判定是否通过
        threshold = settings.CRITIC_QUALITY_THRESHOLD
        ctx.critic_pass = ctx.overall_score >= threshold and len(ctx.retry_indices) == 0

        ctx.log(
            AgentRole.CRITIC,
            f"批次评审完成: overall={ctx.overall_score:.2f}, "
            f"pass={ctx.critic_pass}, "
            f"retry_indices={ctx.retry_indices}",
            overall_score=ctx.overall_score,
            diversity_ok=ctx.diversity_ok,
            aesthetic_score=aesthetic_score,
        )
        return ctx

    def _collect_image_paths(self, ctx: PipelineContext) -> list[str]:
        """从生成结果收集本地图片路径。"""
        paths = []
        for img in ctx.generated_images:
            url = img.get("url", "")
            local_path = url.replace("/api/generated/", "./generated/")
            if os.path.exists(local_path):
                paths.append(local_path)
        return paths

    async def _aesthetic_review(
        self, image_paths: list[str], ctx: PipelineContext
    ) -> float:
        """
        用 Qwen-VL 做整体美学评审。
        将所有生成图发给 Qwen-VL，评判整体搭配度和专业度。
        """
        if not image_paths or len(image_paths) < 2:
            return 0.7  # 默认中等分

        # 最多取4张图（控制 token 消耗）
        review_paths = image_paths[:4]

        try:
            from dashscope import MultiModalConversation
            import json

            # 构建图片 data URI
            image_content = []
            for path in review_paths:
                uri = quality_critic._image_to_data_uri(path, max_size=512)
                if uri:
                    image_content.append({"image": uri})

            if len(image_content) < 2:
                return 0.7

            messages = [
                {
                    "role": "system",
                    "content": [{"text": (
                        "你是电商视觉总监。评估一组商品主图的整体质量。"
                        "关注：1)整组图是否视觉风格统一 2)是否有足够的构图变化 "
                        "3)是否像真实电商平台的专业主图 4)色彩搭配是否和谐"
                    )}],
                },
                {
                    "role": "user",
                    "content": [
                        *image_content,
                        {"text": (
                            f"这是同一商品的 {len(image_content)} 张电商主图。"
                            f"风格要求: {ctx.style}\n品类: {ctx.category}\n\n"
                            "请严格按 JSON 格式回复:\n"
                            '{"score": 0.0-1.0, "feedback": "一句话评价"}\n\n'
                            "评分标准: 0.9+=优秀 0.7-0.9=良好 0.5-0.7=一般 <0.5=差"
                        )},
                    ],
                },
            ]

            response = await asyncio.to_thread(
                MultiModalConversation.call,
                model="qwen-vl-max",
                messages=messages,
            )

            if response and response.output:
                choices = response.output.get("choices", [])
                if choices:
                    text = choices[0].get("message", {}).get("content", [{}])[0].get("text", "")
                    if text:
                        # 提取 JSON
                        if "```" in text:
                            text = text.split("```")[1]
                            if text.startswith("json"):
                                text = text[4:]
                            text = text.strip()

                        result = json.loads(text)
                        score = float(result.get("score", 0.7))
                        feedback = result.get("feedback", "")
                        ctx.critic_feedback = feedback
                        ctx.log(
                            AgentRole.CRITIC,
                            f"美学评审: score={score:.2f}, feedback={feedback}",
                        )
                        return max(0.0, min(1.0, score))

        except Exception as e:
            logger.warning(f"[CRITIC] Aesthetic review failed (non-blocking): {e}")

        return 0.7  # 失败时默认中等分
