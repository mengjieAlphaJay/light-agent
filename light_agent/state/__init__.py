"""
Light Agent - State Management Module

状态管理基础类，提供三个基类：
1. BaseState - 最基础的状态类
2. BaseAnalysisState - 分析工具状态（联合类型）
3. BaseAgentState - Agent 级别状态
"""

from .base import BaseState, BaseAnalysisState, BaseAgentState

__all__ = [
    "BaseState",
    "BaseAnalysisState",
    "BaseAgentState",
]
