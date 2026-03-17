"""
Aurora Multi-Agent System
━━━━━━━━━━━━━━━━━━━━━━━━
Director → Asset → Critic 闭环编排，审美自进化 + 工具自发现。
"""

from app.agents.base import AgentRole, AgentMessage, PipelineContext
from app.agents.pipeline import run_pipeline

__all__ = ["AgentRole", "AgentMessage", "PipelineContext", "run_pipeline"]
