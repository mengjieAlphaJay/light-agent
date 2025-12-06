# Node-Based Workflow 设计模式解析

## 概述

本文档深入解析 **DeepSearchAgent-Demo** 项目中采用的 **Node-Based Workflow（基于节点的工作流）** 设计模式，这是一种在 ReAct 循环之外补充必要工作流的架构设计。

## 设计哲学对比

### 传统 ReAct Agent (Light Agent)

```
┌─────────────────────────────────────┐
│         BaseAgent (ReAct Loop)      │
│                                     │
│  while step < max_steps:            │
│    1. Think (LLM 决策)              │
│    2. Act (调用 Tool)               │
│    3. Observe (接收结果)            │
│                                     │
│  ✓ 灵活通用                         │
│  ✗ 缺少结构化工作流                 │
│  ✗ 不适合复杂多阶段任务             │
└─────────────────────────────────────┘
```

### Node-Based Workflow (DeepSearchAgent)

```
┌─────────────────────────────────────────────────────────┐
│            DeepSearchAgent (编排层)                     │
│                                                         │
│  研究流程:                                              │
│    Phase 1: 生成报告结构                                │
│      → ReportStructureNode                             │
│                                                         │
│    Phase 2: 遍历每个段落                                │
│      → FirstSearchNode (生成查询)                       │
│      → 执行搜索 (Tavily Tool)                           │
│      → FirstSummaryNode (初始总结)                      │
│                                                         │
│      反思循环 (max_reflections 次):                     │
│        → ReflectionNode (反思查询)                      │
│        → 执行搜索 (Tavily Tool)                         │
│        → ReflectionSummaryNode (更新总结)               │
│                                                         │
│    Phase 3: 生成最终报告                                │
│      → ReportFormattingNode                            │
│                                                         │
│  ✓ 结构化多阶段流程                                     │
│  ✓ 专用节点明确职责                                     │
│  ✓ 可控的工作流编排                                     │
│  ✗ 灵活性较低                                           │
└─────────────────────────────────────────────────────────┘
```

## 核心架构

### 1. Node 层次结构

```python
BaseNode (抽象基类)
├── run(input_data) → output              # 执行节点逻辑
├── validate_input(input_data) → bool     # 验证输入
├── process_output(output) → processed    # 处理输出
└── log_info/log_error                    # 日志记录

StateMutationNode (状态修改节点)
└── mutate_state(input, state) → new_state  # 修改全局状态
```

### 2. 专用节点类型

#### A. ReportStructureNode - 结构生成节点
**职责**: 将用户查询转化为报告大纲

```python
输入: 用户查询 "2025年AI发展趋势"
处理: LLM 分析 → 生成结构化大纲
输出: [
  {title: "概述", content: "总体介绍"},
  {title: "技术突破", content: "主要技术进展"},
  {title: "应用场景", content: "实际应用案例"},
  ...
]
状态修改: state.paragraphs = [Paragraph(...), ...]
```

**关键特性**:
- 继承 `StateMutationNode`
- 直接修改全局 `State` 对象
- 使用 `SYSTEM_PROMPT_REPORT_STRUCTURE` 提示词
- JSON 解析和验证机制

#### B. FirstSearchNode - 初始搜索节点
**职责**: 为段落生成搜索查询

```python
输入: {
  title: "技术突破",
  content: "2025年AI主要技术进展"
}
处理: LLM 分析 → 生成搜索查询
输出: {
  search_query: "2025 artificial intelligence breakthrough technical progress",
  reasoning: "需要了解最新技术进展和创新点"
}
状态修改: 无 (纯查询生成节点)
```

**关键特性**:
- 继承 `BaseNode` (不修改状态)
- 生成可执行的搜索查询
- 提供推理过程 (reasoning)

#### C. FirstSummaryNode - 初始总结节点
**职责**: 根据搜索结果生成段落初稿

```python
输入: {
  title: "技术突破",
  content: "...",
  search_query: "...",
  search_results: [...]  # Tavily 返回的搜索结果
}
处理: LLM 综合搜索结果 → 生成段落内容
输出: "2025年AI技术取得了显著突破，主要体现在..."
状态修改: paragraph.research.latest_summary = 输出内容
```

**关键特性**:
- 继承 `StateMutationNode`
- 更新特定段落的 `latest_summary`
- 使用 `SYSTEM_PROMPT_FIRST_SUMMARY` 提示词

#### D. ReflectionNode - 反思节点
**职责**: 发现当前总结的不足，生成补充查询

```python
输入: {
  title: "技术突破",
  content: "...",
  paragraph_latest_state: "当前已有的段落内容"
}
处理: LLM 分析缺失信息 → 生成补充查询
输出: {
  search_query: "2025 AI技术 应用场景 实际案例",
  reasoning: "当前内容缺少具体应用案例"
}
状态修改: 无
```

**关键特性**:
- 基于当前状态进行反思
- 识别信息缺口
- 生成针对性补充查询

#### E. ReflectionSummaryNode - 反思总结节点
**职责**: 将新搜索结果整合到现有内容中

```python
输入: {
  title: "技术突破",
  content: "...",
  search_query: "补充查询",
  search_results: [新搜索结果],
  paragraph_latest_state: "当前段落内容"
}
处理: LLM 整合新旧信息 → 更新段落
输出: "2025年AI技术取得了显著突破... [新增内容] ..."
状态修改:
  - paragraph.research.latest_summary = 更新后的内容
  - paragraph.research.reflection_iteration += 1
```

**关键特性**:
- 增量更新而非重写
- 跟踪反思迭代次数
- 使用 `SYSTEM_PROMPT_REFLECTION_SUMMARY` 提示词

#### F. ReportFormattingNode - 报告格式化节点
**职责**: 将所有段落整合为 Markdown 报告

```python
输入: [
  {title: "概述", paragraph_latest_state: "..."},
  {title: "技术突破", paragraph_latest_state: "..."},
  ...
]
处理: LLM 格式化 + 添加标题/目录
输出: "# 2025年AI发展趋势报告\n\n## 目录\n..."
状态修改: state.final_report = 输出内容
```

**关键特性**:
- 统一 Markdown 格式
- 添加元数据和结构
- 提供备用手动格式化方法

### 3. 状态管理系统

```python
State (全局状态)
├── query: str                    # 用户原始查询
├── report_title: str             # 报告标题
├── paragraphs: List[Paragraph]   # 段落列表
├── final_report: str             # 最终报告
├── created_at: str               # 创建时间
└── updated_at: str               # 更新时间

Paragraph (段落状态)
├── title: str                    # 段落标题
├── content: str                  # 段落要求描述
├── order: int                    # 段落顺序
└── research: Research            # 研究过程状态

Research (研究状态)
├── search_history: List[Search]  # 所有搜索记录
├── latest_summary: str           # 当前最新总结
├── reflection_iteration: int     # 反思次数
└── is_completed: bool            # 是否完成

Search (单次搜索记录)
├── query: str                    # 搜索查询
├── url: str                      # 搜索结果URL
├── title: str                    # 搜索结果标题
├── content: str                  # 搜索内容
├── score: float                  # 相关度评分
└── timestamp: str                # 时间戳
```

## 工作流编排

### 完整执行流程

```python
def research(query: str) -> str:
    # Phase 1: 结构生成
    report_structure_node = ReportStructureNode(llm, query)
    state = report_structure_node.mutate_state(state)
    # 结果: state.paragraphs = [段落1, 段落2, ...]

    # Phase 2: 段落处理循环
    for i, paragraph in enumerate(state.paragraphs):
        # 2.1 初始搜索
        search_output = first_search_node.run({
            "title": paragraph.title,
            "content": paragraph.content
        })

        # 2.2 执行搜索 (外部 Tool)
        search_results = tavily_search(search_output["search_query"])
        paragraph.research.add_search_results(...)

        # 2.3 初始总结
        state = first_summary_node.mutate_state({
            "title": paragraph.title,
            "search_results": search_results
        }, state, paragraph_index=i)

        # 2.4 反思循环
        for j in range(max_reflections):
            # 反思搜索
            reflection_output = reflection_node.run({
                "paragraph_latest_state": paragraph.research.latest_summary
            })

            # 执行搜索
            search_results = tavily_search(reflection_output["search_query"])

            # 反思总结
            state = reflection_summary_node.mutate_state({
                "search_results": search_results,
                "paragraph_latest_state": paragraph.research.latest_summary
            }, state, paragraph_index=i)

        paragraph.research.mark_completed()

    # Phase 3: 报告格式化
    report_data = [
        {
            "title": p.title,
            "paragraph_latest_state": p.research.latest_summary
        }
        for p in state.paragraphs
    ]
    final_report = report_formatting_node.run(report_data)
    state.final_report = final_report

    return final_report
```

## 设计优势

### 1. 职责分离 (Separation of Concerns)
每个节点有明确的单一职责：
- **ReportStructureNode**: 只负责结构生成
- **SearchNode**: 只负责查询生成
- **SummaryNode**: 只负责内容总结
- **FormattingNode**: 只负责格式化

### 2. 可测试性 (Testability)
每个节点可独立测试：
```python
def test_first_search_node():
    node = FirstSearchNode(mock_llm)
    result = node.run({"title": "测试", "content": "内容"})
    assert "search_query" in result
    assert "reasoning" in result
```

### 3. 可扩展性 (Extensibility)
轻松添加新节点：
```python
class CitationNode(StateMutationNode):
    """为段落添加引用信息"""
    def run(self, input_data):
        # 从搜索结果提取引用
        citations = self._extract_citations(input_data)
        return citations

    def mutate_state(self, input_data, state, paragraph_index):
        citations = self.run(input_data)
        state.paragraphs[paragraph_index].citations = citations
        return state
```

### 4. 状态可恢复 (State Recovery)
完整的状态序列化：
```python
# 保存状态
state.save_to_file("research_state.json")

# 恢复状态
state = State.load_from_file("research_state.json")
# 可以继续未完成的研究
```

### 5. 工作流可视化 (Workflow Visualization)
明确的执行路径：
```
用户查询
  ↓
ReportStructureNode → State (paragraphs=[...])
  ↓
For each paragraph:
  ↓
  FirstSearchNode → search_query
  ↓
  Tavily Search → search_results
  ↓
  FirstSummaryNode → State (latest_summary)
  ↓
  For reflection in [0..max_reflections]:
    ↓
    ReflectionNode → reflection_query
    ↓
    Tavily Search → new_results
    ↓
    ReflectionSummaryNode → State (updated_summary)
  ↓
ReportFormattingNode → final_report
  ↓
保存报告
```

## 与 ReAct 循环的对比

### ReAct Agent 的局限性

在 **Light Agent Framework** 中，ReAct 循环提供了通用性：

```python
# BaseAgent 的 ReAct 循环
while step_count < max_steps:
    # Think
    response = await model.generate(messages)

    # Act
    if response.tool_calls:
        results = await execute_tools(response.tool_calls)

    # Observe
    messages.append(results)

    # Check if done
    if "final_answer" in tool_calls:
        return result
```

**优点**:
- ✅ 灵活应对各种任务
- ✅ LLM 自主决策
- ✅ 代码简洁通用

**缺点**:
- ❌ 缺少结构化流程
- ❌ 难以保证任务完整性
- ❌ 不适合复杂多阶段任务
- ❌ 状态管理困难

**示例问题**:
```
任务: "研究量子计算的发展趋势"

ReAct 可能的执行:
Step 1: search("量子计算")
Step 2: summarize(results)
Step 3: final_answer(summary)

问题:
- 可能只搜索一次就结束
- 没有系统化的多维度研究
- 缺少反思和补充机制
- 报告结构不完整
```

### Node-Based Workflow 的优势

在 **DeepSearchAgent** 中，节点化工作流提供了结构化保证：

```python
# 明确的多阶段流程
def research(query):
    # 必须完成: 结构生成
    state = report_structure_node.mutate_state(state)

    # 必须完成: 每个段落的研究
    for paragraph in state.paragraphs:
        # 必须完成: 初始搜索和总结
        state = initial_research(paragraph, state)

        # 必须完成: N 轮反思
        for i in range(max_reflections):
            state = reflection_research(paragraph, state)

    # 必须完成: 最终格式化
    final_report = formatting_node.run(state)

    return final_report
```

**优点**:
- ✅ 保证完整的研究流程
- ✅ 系统化的多轮搜索
- ✅ 明确的状态管理
- ✅ 可预测的执行路径

**缺点**:
- ❌ 灵活性降低
- ❌ 工作流固定
- ❌ 代码量增加

## 最佳实践建议

### 何时使用 ReAct Agent (Light Agent)

适用场景:
- ✅ 任务类型多样，难以预定义流程
- ✅ 需要 LLM 自主决策
- ✅ 快速原型开发
- ✅ 通用助手类应用

示例:
```python
# 通用助手 - 适合 ReAct
agent = GeneralAgent(tools=[search, calculator, final_answer])
result = agent.run("帮我查一下北京明天天气，然后计算...")
```

### 何时使用 Node-Based Workflow

适用场景:
- ✅ 复杂多阶段任务
- ✅ 需要保证流程完整性
- ✅ 需要详细的中间状态
- ✅ 研究/分析类应用

示例:
```python
# 深度研究 - 适合 Node Workflow
agent = DeepSearchAgent(config)
result = agent.research("量子计算发展趋势")
# 保证: 结构化大纲 + 多轮搜索 + 反思优化 + 完整报告
```

## 混合模式的可能性

### 设计思路: ReAct + Node Workflow

在 **Light Agent** 中，可以将节点作为工具集成：

```python
from light_agent import BaseAgent
from light_agent.tools import AsyncTool

class DeepResearchTool(AsyncTool):
    """将 Node-Based Workflow 包装为 Tool"""
    name = "deep_research"
    description = "执行深度结构化研究，生成完整报告"

    def __init__(self):
        self.workflow = DeepSearchWorkflow()

    async def forward(self, query: str) -> ToolResult:
        # 执行完整的节点工作流
        report = await self.workflow.execute(query)
        return ToolResult(output=report)

# 使用方式
agent = GeneralAgent(
    tools=[
        DeepResearchTool(),    # 复杂研究任务
        SearchTool(),          # 简单搜索
        CalculatorTool(),      # 计算
        FinalAnswerTool()
    ]
)

# Agent 自主决策何时使用 deep_research
result = await agent.run("分析AI发展趋势并给出投资建议")
# LLM 可能会:
# 1. 调用 deep_research("AI发展趋势")
# 2. 基于报告调用 calculator 计算投资回报
# 3. 综合给出 final_answer
```

## 实现建议

如果要在 **Light Agent** 中实现类似的节点工作流：

### 方案 1: 创建专用 Agent

```python
# light_agent/agents/structured_research_agent.py
@AGENT.register_module(name="structured_research_agent")
class StructuredResearchAgent(BaseAgent):
    """结构化研究 Agent - 使用节点工作流"""

    def __init__(self, tools, model, **kwargs):
        super().__init__(tools, model, **kwargs)
        self._init_nodes()

    def _init_nodes(self):
        """初始化节点"""
        self.structure_node = ReportStructureNode(self.model)
        self.search_node = FirstSearchNode(self.model)
        self.summary_node = FirstSummaryNode(self.model)
        self.reflection_node = ReflectionNode(self.model)
        self.formatting_node = ReportFormattingNode(self.model)

    async def run(self, task: str) -> str:
        """覆盖 run 方法，使用节点工作流而非 ReAct"""
        # Phase 1: 结构生成
        structure = await self.structure_node.run(task)

        # Phase 2: 段落处理
        for paragraph in structure:
            await self._process_paragraph(paragraph)

        # Phase 3: 生成报告
        report = await self.formatting_node.run(structure)
        return report
```

### 方案 2: 混合模式 Agent

```python
@AGENT.register_module(name="hybrid_agent")
class HybridAgent(BaseAgent):
    """混合 Agent - ReAct + 结构化工作流"""

    async def run(self, task: str) -> str:
        # 判断任务类型
        task_type = self._classify_task(task)

        if task_type == "structured_research":
            # 使用节点工作流
            return await self._run_structured_workflow(task)
        else:
            # 使用 ReAct 循环
            return await super().run(task)
```

## 总结

**Node-Based Workflow** 是对 **ReAct 循环** 的重要补充：

| 特性 | ReAct Agent | Node Workflow |
|------|------------|---------------|
| **灵活性** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| **可控性** | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **完整性保证** | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| **状态管理** | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| **代码复杂度** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| **适用范围** | 通用任务 | 特定复杂任务 |

### 核心差异

1. **执行模式**:
   - ReAct: LLM 自主决策 → 动态执行路径
   - Node: 预定义流程 → 固定执行路径

2. **状态管理**:
   - ReAct: 简单的消息历史
   - Node: 结构化的 State 对象

3. **完整性**:
   - ReAct: 依赖 LLM 的"自觉性"
   - Node: 强制执行完整流程

4. **适用场景**:
   - ReAct: 通用助手、快速原型
   - Node: 深度研究、数据分析、报告生成

### 设计启示

在 **Light Agent** 的未来发展中，可以考虑：

1. **保留 ReAct 作为核心**: 通用性和灵活性是核心优势
2. **添加 Workflow 组件**: 为复杂任务提供结构化支持
3. **提供混合模式**: 让用户根据需求选择执行模式
4. **工具化节点工作流**: 将完整工作流包装为 Tool，供 ReAct Agent 调用

---

*文档生成时间: 2025-11-12*
*参考项目: DeepSearchAgent-Demo*
