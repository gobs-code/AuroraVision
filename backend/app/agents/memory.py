"""
Memory Agent — 审美自进化
━━━━━━━━━━━━━━━━━━━━━━━━
职责：记录生成经验 + 回忆历史高分 prompt → 自进化
"""

import logging
import time
from typing import Optional
from sqlalchemy import select, desc, func, and_
from app.agents.base import AgentRole, PipelineContext
from app.database import async_session

logger = logging.getLogger("agents.memory")


class MemoryAgent:
    """
    记忆 Agent：
    1. record(): 将每张图的 prompt + score 写入 generation_records
    2. recall(): 查询同品类+风格的历史高分记录，提取经验
    3. get_stats(): 统计各品类/风格的平均分、成功率
    """

    async def record(self, ctx: PipelineContext) -> PipelineContext:
        """将生成结果记录到 generation_records 表。"""
        from app.models import GenerationRecord

        if not ctx.generated_images:
            return ctx

        records_saved = 0
        try:
            async with async_session() as db:
                for i, img in enumerate(ctx.generated_images):
                    score = ctx.scores[i] if i < len(ctx.scores) else ctx.overall_score

                    record = GenerationRecord(
                        task_id=ctx.task_id,
                        user_id=ctx.user_id,
                        category=ctx.category,
                        style=ctx.style,
                        platform=ctx.platform,
                        scheme_index=i,
                        prompt_used=img.get("description", "")[:500],
                        score=score,
                        pixel_score=0.0,
                        vl_score=0.0,
                        retry_count=ctx.current_round,
                        generation_time_ms=ctx.elapsed_ms(),
                    )
                    db.add(record)
                    records_saved += 1

                await db.commit()
        except Exception as e:
            logger.warning(f"[MEMORY] Failed to record: {e}")

        ctx.log(
            AgentRole.MEMORY,
            f"已记录 {records_saved} 条生成经验",
            records_saved=records_saved,
        )
        return ctx

    async def recall(
        self,
        category: str,
        style: str,
        platform: str = "",
        min_score: float = 0.8,
        limit: int = 5,
    ) -> list[str]:
        """
        回忆历史高分生成经验。
        查询同品类+风格的高分记录，提取 prompt 关键词作为 hints。

        Returns:
            hints: ["warm lighting效果好", "marble surface常获高分", ...]
        """
        from app.models import GenerationRecord

        hints = []
        try:
            async with async_session() as db:
                # 查询同品类+风格的高分记录
                conditions = [GenerationRecord.score >= min_score]
                if category:
                    conditions.append(GenerationRecord.category == category)
                if style:
                    conditions.append(GenerationRecord.style == style)

                result = await db.execute(
                    select(GenerationRecord)
                    .where(and_(*conditions))
                    .order_by(desc(GenerationRecord.score))
                    .limit(limit)
                )
                records = result.scalars().all()

                if not records:
                    logger.info(f"[MEMORY] No high-score records for {category}/{style}")
                    return []

                # 提取 prompt 关键词
                for record in records:
                    prompt = record.prompt_used
                    if prompt and len(prompt) > 10:
                        # 取 prompt 的核心描述（前100字符）
                        hint = (
                            f"score={record.score:.2f}: "
                            f"{prompt[:100]}"
                        )
                        hints.append(hint)

                logger.info(
                    f"[MEMORY] Recalled {len(hints)} hints for "
                    f"{category}/{style} (min_score={min_score})"
                )

        except Exception as e:
            logger.warning(f"[MEMORY] Recall failed: {e}")

        return hints

    async def get_stats(
        self, category: str = "", style: str = ""
    ) -> dict:
        """
        统计各品类/风格的平均分、成功率。

        Returns:
            {
                "total_records": int,
                "avg_score": float,
                "high_score_rate": float,  # score >= 0.8 的比例
                "top_categories": [{"category": "美妆", "avg_score": 0.82, "count": 15}],
            }
        """
        from app.models import GenerationRecord

        try:
            async with async_session() as db:
                # 总体统计
                conditions = []
                if category:
                    conditions.append(GenerationRecord.category == category)
                if style:
                    conditions.append(GenerationRecord.style == style)

                base_query = select(GenerationRecord)
                if conditions:
                    base_query = base_query.where(and_(*conditions))

                result = await db.execute(base_query)
                records = result.scalars().all()

                if not records:
                    return {"total_records": 0, "avg_score": 0, "high_score_rate": 0}

                scores = [r.score for r in records]
                total = len(scores)
                avg = sum(scores) / total
                high_count = sum(1 for s in scores if s >= 0.8)

                # 按品类统计
                cat_stats = {}
                for r in records:
                    cat = r.category or "未知"
                    if cat not in cat_stats:
                        cat_stats[cat] = {"scores": [], "count": 0}
                    cat_stats[cat]["scores"].append(r.score)
                    cat_stats[cat]["count"] += 1

                top_categories = sorted(
                    [
                        {
                            "category": cat,
                            "avg_score": round(sum(d["scores"]) / d["count"], 3),
                            "count": d["count"],
                        }
                        for cat, d in cat_stats.items()
                    ],
                    key=lambda x: x["avg_score"],
                    reverse=True,
                )[:10]

                return {
                    "total_records": total,
                    "avg_score": round(avg, 3),
                    "high_score_rate": round(high_count / total, 3),
                    "top_categories": top_categories,
                }

        except Exception as e:
            logger.warning(f"[MEMORY] Stats failed: {e}")
            return {"total_records": 0, "avg_score": 0, "high_score_rate": 0}
