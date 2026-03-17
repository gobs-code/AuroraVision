"""
Tool Registry — 工具自发现
━━━━━━━━━━━━━━━━━━━━━━━━━━
注册所有可用 AI 工具，按任务类型和预算自动选择最优组合。
包含基于 Qwen-Max 的搜索增强（无需外部搜索 API）。
"""

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Callable, Optional

logger = logging.getLogger("agents.tools")


@dataclass
class Tool:
    """可用工具描述。"""
    name: str
    description: str
    category: str          # "analyze" | "generate" | "evaluate" | "optimize" | "search"
    cost_estimate: float   # 预估成本（元）
    required: bool = False # 是否必须使用

    def __repr__(self):
        return f"Tool({self.name}, cost={self.cost_estimate})"


# ═══════════════════════════════════════════
# 工具注册表
# ═══════════════════════════════════════════

TOOL_REGISTRY: dict[str, Tool] = {
    # ── 分析工具 ──
    "qwen_vl_analyze": Tool(
        name="qwen_vl_analyze",
        description="Qwen-VL 多模态商品分析（品类/风格/方案）",
        category="analyze",
        cost_estimate=0.05,
        required=True,
    ),
    # ── 生成工具 ──
    "ark_image_gen": Tool(
        name="ark_image_gen",
        description="火山方舟 Ark 图生图（doubao-seedream-4-0）",
        category="generate",
        cost_estimate=0.10,
        required=True,
    ),
    "jimeng_video_gen": Tool(
        name="jimeng_video_gen",
        description="即梦 Ti2V 视频生成",
        category="generate",
        cost_estimate=0.30,
    ),
    # ── 优化工具 ──
    "prompt_refine": Tool(
        name="prompt_refine",
        description="PromptEngine 风格/平台/品类精修",
        category="optimize",
        cost_estimate=0.0,
        required=True,
    ),
    "remove_bg": Tool(
        name="remove_bg",
        description="rembg 背景去除",
        category="optimize",
        cost_estimate=0.0,
        required=True,
    ),
    "composite": Tool(
        name="composite",
        description="产品合成到背景",
        category="optimize",
        cost_estimate=0.0,
    ),
    # ── 评估工具 ──
    "quality_check_pixel": Tool(
        name="quality_check_pixel",
        description="像素级质量检查（颜色/边缘/前景面积）",
        category="evaluate",
        cost_estimate=0.0,
        required=True,
    ),
    "quality_check_vl": Tool(
        name="quality_check_vl",
        description="Qwen-VL 语义质检评分",
        category="evaluate",
        cost_estimate=0.05,
    ),
    "aesthetic_review": Tool(
        name="aesthetic_review",
        description="Qwen-VL 整体美学评审（批次级）",
        category="evaluate",
        cost_estimate=0.05,
    ),
    # ── 搜索工具 ──
    "trend_search": Tool(
        name="trend_search",
        description="Qwen-Max 电商趋势分析（基于知识库）",
        category="search",
        cost_estimate=0.02,
    ),
    # ── 记忆工具 ──
    "memory_recall": Tool(
        name="memory_recall",
        description="历史高分 prompt 回忆",
        category="search",
        cost_estimate=0.0,
    ),
}


class ToolDiscovery:
    """
    工具自发现引擎：
    根据任务类型、预算、品类自动选择最优工具组合。
    """

    # 任务类型 → 推荐工具集
    TASK_TOOL_MAP = {
        "main_image": [
            "qwen_vl_analyze", "prompt_refine", "ark_image_gen",
            "remove_bg", "quality_check_pixel", "quality_check_vl",
            "memory_recall", "aesthetic_review",
        ],
        "detail_page": [
            "qwen_vl_analyze", "prompt_refine", "ark_image_gen",
            "remove_bg", "composite", "quality_check_pixel",
        ],
        "video": [
            "qwen_vl_analyze", "jimeng_video_gen", "trend_search",
        ],
        "product_video": [
            "qwen_vl_analyze", "jimeng_video_gen", "trend_search",
        ],
    }

    # 高端品类 → 额外推荐工具
    PREMIUM_CATEGORIES = {"美妆", "珠宝", "轻奢"}

    def discover(
        self,
        task_type: str,
        budget: float = 1.0,
        category: str = "",
    ) -> list[Tool]:
        """
        根据任务类型和预算自动选择工具组合。

        Args:
            task_type: 任务类型 ("main_image", "video", "detail_page")
            budget: 预算上限（元）
            category: 产品品类

        Returns:
            选中的工具列表（按依赖顺序排列）
        """
        # 获取推荐工具集
        tool_names = self.TASK_TOOL_MAP.get(task_type, self.TASK_TOOL_MAP["main_image"])

        # 高端品类添加额外评估工具
        if category in self.PREMIUM_CATEGORIES:
            if "aesthetic_review" not in tool_names:
                tool_names.append("aesthetic_review")
            if "trend_search" not in tool_names:
                tool_names.append("trend_search")

        # 收集工具
        selected = []
        total_cost = 0.0

        for name in tool_names:
            tool = TOOL_REGISTRY.get(name)
            if not tool:
                continue

            # 必需工具始终选中
            if tool.required:
                selected.append(tool)
                total_cost += tool.cost_estimate
                continue

            # 可选工具按预算选择
            if total_cost + tool.cost_estimate <= budget:
                selected.append(tool)
                total_cost += tool.cost_estimate

        logger.info(
            f"[TOOLS] Discovered {len(selected)} tools for {task_type} "
            f"(budget={budget:.2f}, cost={total_cost:.2f}): "
            f"{[t.name for t in selected]}"
        )
        return selected

    def estimate_cost(self, tools: list[Tool]) -> float:
        """估算工具组合的总成本。"""
        return sum(t.cost_estimate for t in tools)

    def get_all_tools(self) -> dict[str, Tool]:
        """返回所有注册工具。"""
        return TOOL_REGISTRY.copy()


# ═══════════════════════════════════════════
# 搜索增强：基于 Qwen-Max 的电商趋势分析
# ═══════════════════════════════════════════

async def search_trends(
    category: str,
    platform: str = "",
    style: str = "",
) -> dict:
    """
    让 Qwen-Max 基于电商知识库生成趋势建议。
    不调外部搜索 API，零额外成本，更稳定。

    Returns:
        {
            "trending_styles": ["简约白底", "场景化"],
            "color_trends": ["莫兰迪色系", "大地色"],
            "composition_tips": ["产品居中占比70%", "45度俯拍"],
            "platform_tips": "淘宝首图要求白底...",
        }
    """
    from dashscope import Generation

    # 注入千川方法论知识
    knowledge_context = ""
    try:
        from app.knowledge.qianchuan_methodology import QIANCHUAN_KNOWLEDGE
        knowledge_context = f"\n\n参考知识库:\n{str(QIANCHUAN_KNOWLEDGE)[:2000]}"
    except ImportError:
        pass

    try:
        response = await asyncio.to_thread(
            Generation.call,
            model="qwen-max",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是资深电商视觉趋势分析师，熟悉各大电商平台的视觉趋势。"
                        "基于你的专业知识，分析当前热门的电商视觉趋势。"
                        f"{knowledge_context}"
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"分析以下条件的电商视觉趋势:\n"
                        f"品类: {category or '通用'}\n"
                        f"平台: {platform or '全平台'}\n"
                        f"当前风格: {style or '未指定'}\n\n"
                        "请严格按 JSON 格式回复:\n"
                        "{\n"
                        '  "trending_styles": ["风格1", "风格2"],\n'
                        '  "color_trends": ["色系1", "色系2"],\n'
                        '  "composition_tips": ["技巧1", "技巧2"],\n'
                        '  "platform_tips": "平台特殊建议"\n'
                        "}"
                    ),
                },
            ],
        )

        if response and response.output:
            import json
            text = response.output.get("text", "")
            if not text:
                choices = response.output.get("choices", [])
                if choices:
                    text = choices[0].get("message", {}).get("content", "")

            if text:
                # 提取 JSON
                if "```" in text:
                    text = text.split("```")[1]
                    if text.startswith("json"):
                        text = text[4:]
                    text = text.strip()

                result = json.loads(text)
                logger.info(
                    f"[TOOLS] Trend search: {len(result.get('trending_styles', []))} styles, "
                    f"{len(result.get('color_trends', []))} colors"
                )
                return result

    except Exception as e:
        logger.warning(f"[TOOLS] Trend search failed: {e}")

    # 失败时返回通用建议
    return {
        "trending_styles": ["简约白底", "场景化", "轻奢感"],
        "color_trends": ["莫兰迪色系", "中性色调"],
        "composition_tips": ["产品居中占比70-80%", "留白干净"],
        "platform_tips": "建议使用平台推荐尺寸和白底首图",
    }


# 单例
tool_discovery = ToolDiscovery()
