"""
状态管理基础类

提供三个基类：
1. BaseState - 最基础的状态类
2. BaseAnalysisState - 分析工具状态（联合类型）
3. BaseAgentState - Agent 级别状态

这些类用于在长程 Agent 任务中管理和传递状态。
"""

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, List, Dict, Any


@dataclass
class BaseState:
    """
    状态基类 - 所有 Agent/Tool 状态的基础

    只包含最通用、必要的字段

    Attributes:
        id: 唯一标识符
        status: 当前状态 (pending/running/completed/failed)
        progress: 进度百分比 (0-100)
        message: 当前消息（用于前端显示）
        error: 错误信息（如有）
        created_at: 创建时间戳
        updated_at: 更新时间戳

    Example:
        >>> state = BaseState()
        >>> state.update(status="running", progress=50)
        >>> state.save("state.json")
    """
    # 唯一标识
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])

    # 当前状态: pending/running/completed/failed
    status: str = "pending"

    # 进度 (0-100)
    progress: int = 0

    # 当前消息（用于前端显示）
    message: str = ""

    # 错误信息（如有）
    error: Optional[str] = None

    # 时间戳
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def update(self, **kwargs):
        """
        更新字段并刷新时间戳

        Args:
            **kwargs: 要更新的字段和值

        Example:
            >>> state.update(status="completed", progress=100, message="Done!")
        """
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.updated_at = datetime.now().isoformat()

    def to_dict(self) -> dict:
        """
        序列化为字典

        Returns:
            状态的字典表示

        Example:
            >>> state.to_dict()
            {'id': 'abc123', 'status': 'running', ...}
        """
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "BaseState":
        """
        从字典反序列化

        Args:
            data: 状态字典

        Returns:
            状态对象

        Example:
            >>> data = {'id': 'abc123', 'status': 'running'}
            >>> state = BaseState.from_dict(data)
        """
        # 只保留类定义中存在的字段
        valid_fields = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**valid_fields)

    def save(self, filepath: str):
        """
        保存状态到文件

        Args:
            filepath: 保存路径

        Example:
            >>> state.save("outputs/state.json")
        """
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, filepath: str) -> "BaseState":
        """
        从文件加载状态

        Args:
            filepath: 文件路径

        Returns:
            状态对象

        Example:
            >>> state = BaseState.load("outputs/state.json")
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls.from_dict(data)


@dataclass
class BaseAnalysisState(BaseState):
    """
    分析状态基类 - 联合类型

    将一次分析操作的所有相关数据组合在一起：
    - 数据源（从哪里来）
    - 分析结果（得到什么）
    - 可视化（图表）
    - 描述（可读摘要）

    这是一个**联合体**，保证相关数据的一致性

    Attributes:
        analysis_type: 分析类型标识 (topic_analysis / citation_analysis / custom)
        data_source: 数据源（输入数据路径或标识）
        result: 分析结果（核心数据，存储为字典）
        figures: 可视化图表列表（可选，一个分析可能产生多个图）
        summary: 可读摘要（供 LLM 和人类阅读）

    Figure Structure:
        {"id": "fig_1", "path": "/path/to.html", "caption": "说明"}

    Example:
        >>> analysis = BaseAnalysisState(
        ...     analysis_type="topic_analysis",
        ...     data_source="papers.json"
        ... )
        >>> analysis.set_result(
        ...     result={"topics": ["AI", "ML"], "counts": [10, 8]},
        ...     summary="Found 2 main topics"
        ... )
        >>> analysis.add_figure("fig1", "topic_dist.html", "Topic distribution")
    """
    # 分析类型标识
    analysis_type: str = ""  # topic_analysis / citation_analysis / custom

    # 数据源（输入数据路径或标识）
    data_source: str = ""

    # 分析结果（核心数据，存储为字典）
    result: Dict[str, Any] = field(default_factory=dict)

    # 可视化图表（可选，一个分析可能产生多个图）
    figures: List[Dict[str, str]] = field(default_factory=list)
    # figure 结构: {"id": "fig_1", "path": "/path/to.html", "caption": "说明"}

    # 可读摘要（供 LLM 和人类阅读）
    summary: str = ""

    def add_figure(self, fig_id: str, path: str, caption: str):
        """
        添加图表

        Args:
            fig_id: 图表唯一标识
            path: 图表文件路径
            caption: 图表说明

        Example:
            >>> analysis.add_figure("fig1", "output/chart.html", "Topic distribution")
        """
        self.figures.append({
            "id": fig_id,
            "path": path,
            "caption": caption
        })
        self.updated_at = datetime.now().isoformat()

    def set_result(self, result: Dict[str, Any], summary: str = ""):
        """
        设置分析结果

        Args:
            result: 分析结果数据
            summary: 结果摘要（可选）

        Example:
            >>> analysis.set_result(
            ...     result={"total": 100, "topics": [...]},
            ...     summary="Analyzed 100 papers, found 5 topics"
            ... )
        """
        self.result = result
        if summary:
            self.summary = summary
        self.status = "completed"
        self.updated_at = datetime.now().isoformat()


@dataclass
class BaseAgentState(BaseState):
    """
    Agent 状态基类

    管理整个任务的生命周期、进度、多个分析结果的聚合

    Attributes:
        query: 原始查询
        analyses: 分析结果列表（使用 BaseAnalysisState 或其子类）

    Note:
        analyses 存储为字典列表，因为可能包含不同类型的 AnalysisState

    Example:
        >>> agent_state = BaseAgentState(query="Analyze Nature 2024")
        >>> topic_analysis = BaseAnalysisState(
        ...     analysis_type="topic_analysis",
        ...     data_source="data.json",
        ...     result={...}
        ... )
        >>> agent_state.add_analysis(topic_analysis)
        >>> result = agent_state.get_analysis("topic_analysis")
    """
    # 原始查询
    query: str = ""

    # 分析结果列表（使用 BaseAnalysisState 或其子类）
    analyses: List[Dict[str, Any]] = field(default_factory=list)
    # 注：存储为字典列表，因为可能包含不同类型的 AnalysisState

    def add_analysis(self, analysis: BaseAnalysisState):
        """
        添加分析结果

        Args:
            analysis: 分析状态对象

        Example:
            >>> agent_state.add_analysis(topic_analysis)
        """
        self.analyses.append(analysis.to_dict())
        self.updated_at = datetime.now().isoformat()

    def get_analysis(self, analysis_type: str) -> Optional[Dict[str, Any]]:
        """
        获取指定类型的分析结果

        Args:
            analysis_type: 分析类型标识

        Returns:
            分析结果字典，未找到返回 None

        Example:
            >>> result = agent_state.get_analysis("topic_analysis")
            >>> if result:
            ...     topics = result["result"]["topics"]
        """
        for analysis in self.analyses:
            if analysis.get("analysis_type") == analysis_type:
                return analysis
        return None

    def get_all_figures(self) -> List[Dict[str, str]]:
        """
        获取所有图表（从所有分析结果中聚合）

        Returns:
            图表列表

        Example:
            >>> figures = agent_state.get_all_figures()
            >>> for fig in figures:
            ...     print(f"{fig['caption']}: {fig['path']}")
        """
        figures = []
        for analysis in self.analyses:
            figures.extend(analysis.get("figures", []))
        return figures

    def get_completed_analyses(self) -> List[Dict[str, Any]]:
        """
        获取已完成的分析结果

        Returns:
            已完成的分析列表

        Example:
            >>> completed = agent_state.get_completed_analyses()
            >>> print(f"Completed {len(completed)} analyses")
        """
        return [a for a in self.analyses if a.get("status") == "completed"]
