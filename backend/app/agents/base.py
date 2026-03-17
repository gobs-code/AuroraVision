"""
Agent 基础类型定义
━━━━━━━━━━━━━━━━━
"""

import time
import logging
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Callable, Any

logger = logging.getLogger("agents.base")


class AgentRole(Enum):
    DIRECTOR = "director"   # 导演：规划 + 策略调整
    ASSET = "asset"         # 资产：图片/视频/详情页生成
    CRITIC = "critic"       # 评审：质量评估 + 多样性检查
    MEMORY = "memory"       # 记忆：历史经验学习


@dataclass
class AgentMessage:
    """Agent 之间传递的消息。"""
    role: AgentRole
    content: str
    metadata: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


@dataclass
class PipelineContext:
    """
    管线上下文：在 Director → Asset → Critic 之间流转的全局状态。
    每个 Agent 读取并更新此上下文。
    """
    # ── 任务标识 ──
    task_id: str = ""
    user_id: str = ""

    # ── 输入参数 ──
    image_urls: list[str] = field(default_factory=list)
    selling_points: str = ""
    style: str = ""
    platform: str = ""
    output_types: list[str] = field(default_factory=list)

    # ── AI 分析结果 ──
    product_info: Optional[dict] = None
    category: str = ""

    # ── 生成结果 ──
    schemes: list[dict] = field(default_factory=list)
    generated_images: list[dict] = field(default_factory=list)
    detail_pages: list[dict] = field(default_factory=list)
    video_result: Optional[dict] = None

    # ── 质量评估 ──
    scores: list[float] = field(default_factory=list)
    overall_score: float = 0.0
    diversity_ok: bool = True
    critic_feedback: str = ""
    critic_pass: bool = False

    # ── 闭环控制 ──
    current_round: int = 0
    max_rounds: int = 2
    retry_indices: list[int] = field(default_factory=list)  # 需要重生的 scheme 索引

    # ── 审美自进化 ──
    memory_hints: list[str] = field(default_factory=list)

    # ── 工具发现 ──
    selected_tools: list[str] = field(default_factory=list)
    estimated_cost: float = 0.0

    # ── 回调 ──
    progress_callback: Optional[Callable] = field(default=None, repr=False)
    save_partial_fn: Optional[Callable] = field(default=None, repr=False)

    # ── 日志 ──
    messages: list[AgentMessage] = field(default_factory=list)
    start_time: float = field(default_factory=time.time)

    # ── 额外配置 ──
    detail_modules: list[str] = field(default_factory=list)
    detail_style: str = "modern"
    video_style: str = "product"
    video_duration: int = 30

    def log(self, role: AgentRole, content: str, **metadata):
        """记录 Agent 消息到上下文。"""
        msg = AgentMessage(role=role, content=content, metadata=metadata)
        self.messages.append(msg)
        logger.info(f"[{role.value.upper()}] {content}")

    def elapsed_ms(self) -> int:
        """返回管线已运行毫秒数。"""
        return int((time.time() - self.start_time) * 1000)
