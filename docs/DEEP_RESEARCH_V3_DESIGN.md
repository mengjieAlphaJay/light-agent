# Deep Research V3 Agent 设计文档

## 概述

Deep Research V3 Agent 是一个基于 Planning + ReAct 模式的智能研究协调系统。它能够自动将复杂的研究主题分解为多个子主题，协调多轮深度研究，并最终整合成一份完整的研究报告。

## 核心特性

1. **自动研究规划**：根据主题自动生成结构化研究计划
2. **ReAct 协调循环**：智能决策下一个研究子主题
3. **上下文管理**：追踪研究进度和已完成内容
4. **工具编排**：协调 DeepSearchV2Agent 进行子主题研究
5. **自动整合**：将所有研究段落整合成完整报告

## 整体架构

```
DeepResearchV3Agent (ReAct Mode)
├── Phase 1: Planning (固定流程)
│   └── 生成研究计划（主题 → 3-6个子主题）
│
├── Phase 2: Research Loop (ReAct循环)
│   ├── Think: 决定下一步
│   │   - 输入上下文：研究计划 + 已完成sections
│   │   - 输出：下一个子主题 OR 结束信号
│   │
│   └── Act: 执行研究
│       ├── Tool 1: deep_search_v2 (研究+写作单个子主题)
│       └── Tool 2: integrate_sections (整合所有sections)
│
└── Phase 3: Output
    └── 返回完整的研究报告
```

## 核心组件

### 1. 数据结构

#### SubTopic
```python
@dataclass
class SubTopic:
    title: str              # 子主题标题
    description: str        # 研究内容描述
    target_length: str      # 目标长度 (short/medium/long)
```

#### ResearchPlan
```python
@dataclass
class ResearchPlan:
    main_topic: str             # 主研究主题
    objectives: List[str]       # 研究目标列表
    subtopics: List[SubTopic]   # 子主题列表（3-6个）
```

#### ResearchContext
```python
@dataclass
class ResearchContext:
    main_topic: str                     # 主题
    plan: ResearchPlan                  # 研究计划
    completed_sections: List[Dict]      # 已完成的sections
    final_report: str                   # 最终报告（整合后）

    # 方法
    def add_section(subtopic, content)          # 添加完成的section
    def get_completed_count() -> int            # 已完成数量
    def get_remaining_subtopics() -> List       # 剩余待研究
    def format_completed_summary() -> str       # 格式化摘要
```

### 2. 工具定义

#### DeepSearchTool
```python
class DeepSearchTool(AsyncTool):
    """包装 DeepSearchV2Agent 进行单个子主题研究"""

    parameters:
        - subtopic: str              # 要研究的子主题（必需）
        - context_note: str          # 上下文笔记（可选）

    workflow:
        1. 根据 subtopic 查找计划中的详细描述
        2. 构建增强提示（主题 + 描述 + 上下文）
        3. 调用 DeepSearchV2Agent.run()
        4. 将结果存入 ResearchContext
        5. 返回完成摘要
```

#### IntegrationTool
```python
class IntegrationTool(AsyncTool):
    """整合所有sections成最终报告"""

    parameters: 无

    workflow:
        1. 从 ResearchContext 读取所有 completed_sections
        2. 生成标题和目录
        3. 按顺序拼接所有 sections
        4. 存储到 context.final_report
        5. 返回统计信息
```

## 工作流程

### Phase 1: Planning

```yaml
输入: main_topic (字符串)

过程:
  1. 使用 planning prompt 调用 LLM
  2. LLM 分析主题，生成 3-6 个子主题
  3. 返回结构化的 ResearchPlan (JSON格式)

输出: ResearchPlan
  {
    "main_topic": "...",
    "objectives": ["目标1", "目标2", ...],
    "subtopics": [
      {
        "title": "子主题1",
        "description": "要研究的具体方面",
        "target_length": "medium"
      },
      ...
    ]
  }
```

**Planning Prompt 要点**：
- 分解为 3-6 个逻辑子主题
- 确保全面覆盖主题
- 按逻辑顺序排列（基础 → 应用 → 挑战 → 未来）
- 为每个子主题指定研究重点

### Phase 2: ReAct Loop

```yaml
每个 ReAct Step:

1. Think 阶段:
   输入 (System Prompt 包含):
     - 研究计划 (JSON)
     - 当前进度 (X/Y completed)
     - 已完成sections摘要 (简洁版)
     - 剩余待研究subtopics列表

   LLM 决策:
     - Option A: 选择下一个子主题 → 调用 deep_search_v2
     - Option B: 所有完成 → 调用 integrate_sections
     - Option C: 结束 → 调用 final_answer

2. Act 阶段:
   执行 LLM 选择的工具

   如果是 deep_search_v2:
     → 触发子主题研究
     → 更新 ResearchContext
     → 返回 Think (继续循环)

   如果是 integrate_sections:
     → 生成最终报告
     → 调用 final_answer
     → 结束
```

**Think 阶段的 System Prompt 结构**：
```
You are a research coordinator...

## Current Research Status:
Main Topic: {main_topic}
Research Plan: {plan_json}
Progress: {X}/{Y} sections completed

Completed Sections:
1. Subtopic A (1200 words)
2. Subtopic B (950 words)
...

Remaining Subtopics:
1. Subtopic C: Description...
2. Subtopic D: Description...

## Available Tools:
- deep_search_v2: Research next subtopic
- integrate_sections: Finalize report
- final_answer: Return result

## Your Task:
Decide the next action...
```

### Phase 3: Integration

```yaml
触发条件: 所有子主题研究完成

IntegrationTool workflow:
  1. 读取 context.completed_sections
  2. 生成报告结构:
     - 主标题 (# Main Topic)
     - 目录 (## Table of Contents)
     - 分隔线
     - 各个 sections (## Subtopic Title + Content)
  3. 简单拼接（不使用LLM）
  4. 存储到 context.final_report
  5. 返回统计信息

输出格式:
  # {Main Topic}

  ## Table of Contents
  1. Subtopic 1
  2. Subtopic 2
  ...

  ---

  ## Subtopic 1
  {Content from DeepSearchV2Agent}

  ## Subtopic 2
  {Content from DeepSearchV2Agent}

  ...
```

## 信息传递机制

### 上下文传递流程图

```
┌─────────────────────────────────────────────────┐
│ Planning Phase                                  │
│                                                 │
│ Input: "Impact of quantum computing"            │
│   ↓                                             │
│ LLM Planning                                    │
│   ↓                                             │
│ ResearchPlan:                                   │
│   - Subtopic 1: Fundamentals                    │
│   - Subtopic 2: Applications                    │
│   - Subtopic 3: Challenges                      │
│   - Subtopic 4: Future                          │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ ReAct Loop - Iteration 1                        │
│                                                 │
│ Think:                                          │
│   Context:                                      │
│     - Plan: [4 subtopics]                       │
│     - Completed: 0/4                            │
│     - Remaining: All 4                          │
│   Decision: Research "Fundamentals"             │
│                                                 │
│ Act: deep_search_v2("Fundamentals")             │
│   ↓                                             │
│   DeepSearchV2Agent:                            │
│     - Multi-round search                        │
│     - Generate section (1200 words)             │
│   ↓                                             │
│   Update Context:                               │
│     completed_sections.append({                 │
│       "subtopic": "Fundamentals",               │
│       "content": "...",                         │
│       "word_count": 1200                        │
│     })                                          │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ ReAct Loop - Iteration 2                        │
│                                                 │
│ Think:                                          │
│   Context:                                      │
│     - Plan: [4 subtopics]                       │
│     - Completed: 1/4                            │
│       1. Fundamentals (1200 words)              │
│     - Remaining: Applications, Challenges, ...  │
│   Decision: Research "Applications"             │
│                                                 │
│ Act: deep_search_v2("Applications",             │
│       context_note="Fundamentals covered")      │
│   ... (similar to iteration 1)                  │
└─────────────────────────────────────────────────┘
                    ↓
                  (继续...)
                    ↓
┌─────────────────────────────────────────────────┐
│ ReAct Loop - Final Iteration                    │
│                                                 │
│ Think:                                          │
│   Context:                                      │
│     - Plan: [4 subtopics]                       │
│     - Completed: 4/4                            │
│       1. Fundamentals (1200 words)              │
│       2. Applications (1350 words)              │
│       3. Challenges (980 words)                 │
│       4. Future (1100 words)                    │
│     - Remaining: None                           │
│   Decision: integrate_sections()                │
│                                                 │
│ Act: integrate_sections()                       │
│   ↓                                             │
│   Generate final report (concatenate)           │
│   context.final_report = "# ..."                │
│   ↓                                             │
│ final_answer(report)                            │
└─────────────────────────────────────────────────┘
```

### 信息层级

**Level 1: 完整内容（存储）**
```python
completed_sections = [
    {
        "subtopic": "Quantum Fundamentals",
        "content": "完整的markdown内容...(1200 words)",
        "word_count": 1200
    }
]
```

**Level 2: 摘要（用于Think）**
```python
completed_summary = """
1. Quantum Fundamentals (1200 words)
2. Quantum Applications (1350 words)
...
"""
```

这样设计的好处：
- Think 阶段只接收摘要，节省 tokens
- Act 阶段可以访问完整内容（如果需要）
- Integration 阶段使用完整内容

## 关键设计决策

### 1. 为什么不压缩上下文？

**当前实现**：传递完整的研究计划和简洁摘要

**理由**：
- 简化实现，专注核心功能
- 摘要已经足够简洁（每个section一行）
- 对于3-6个子主题，token消耗可控
- 未来可以扩展压缩机制

### 2. 为什么整合不使用 LLM？

**当前实现**：简单拼接

**理由**：
- 避免额外的LLM调用成本
- 每个section已经由DeepSearchV2Agent精心撰写
- 保持内容完整性，不引入修改
- 用户可以基于拼接结果进一步编辑

### 3. 为什么使用 ReAct 而不是固定 Workflow？

**选择 ReAct 的原因**：
- **灵活性**：LLM可以根据进度动态决策
- **智能性**：可以跳过某些子主题或调整顺序
- **可扩展性**：未来可以添加更多工具（如"修订section"）
- **容错性**：如果某个子主题研究失败，可以继续其他

### 4. 上下文传递策略

**传递内容**：
- ✅ 研究计划（完整）
- ✅ 进度信息（X/Y）
- ✅ 已完成摘要（简洁）
- ✅ 剩余列表
- ❌ 已完成sections的完整内容（太长）

**传递给 DeepSearchV2Agent**：
- ✅ 子主题标题
- ✅ 子主题描述（从计划）
- ✅ 可选的上下文笔记（1-2句话）
- ❌ 之前sections的完整内容

## 扩展方向

### 短期优化
- [ ] 添加section修订工具
- [ ] 支持动态调整研究计划
- [ ] 增加研究质量评估

### 中期扩展
- [ ] 上下文压缩机制
- [ ] 状态持久化和恢复
- [ ] 并行研究多个子主题

### 长期愿景
- [ ] 交互式研究（用户可以中途干预）
- [ ] 自适应研究深度
- [ ] 多Agent协作研究

## 使用示例

```python
from light_agent.agents.deep_research_v3 import DeepResearchV3Agent
from light_agent.agents.deep_search_v2 import DeepSearchV2Agent
from light_agent.models.openai import OpenAIModel
from light_agent.tools.tavily_search import TavilySearchTool

# 创建模型和搜索工具
model = OpenAIModel(model_id="gpt-4o-mini", ...)
search_tool = TavilySearchTool(api_key=...)

# 创建子主题研究Agent
deep_search_agent = DeepSearchV2Agent(
    model=model,
    search_tool=search_tool,
    max_research_steps=10
)

# 创建研究协调Agent
research_agent = DeepResearchV3Agent(
    model=model,
    deep_search_agent=deep_search_agent,
    max_research_rounds=10
)

# 执行研究
report = await research_agent.run("量子计算的影响与未来")

# report 包含完整的研究报告
```

## 文件结构

```
light_agent/agents/deep_research_v3/
├── __init__.py              # 导出
├── agent.py                 # 核心实现
│   ├── SubTopic             # 子主题数据类
│   ├── ResearchPlan         # 研究计划数据类
│   ├── ResearchContext      # 上下文管理器
│   ├── DeepSearchTool       # 子主题研究工具
│   ├── IntegrationTool      # 整合工具
│   └── DeepResearchV3Agent  # 主Agent
└── prompts.yaml             # Prompt配置
    ├── planning             # 研究规划prompt
    └── research_coordinator # ReAct协调prompt
```

## 与其他Agent的关系

```
DeepResearchV3Agent (协调者)
    │
    ├─→ 使用 LLM 进行 Planning
    │
    └─→ 调用 DeepSearchV2Agent (执行者)
            │
            ├─→ 使用 ReAct 进行多轮搜索
            │
            └─→ 调用 SectionWriterAgent (写作者)
                    │
                    ├─→ OutlineGenerator
                    └─→ ContentWriter
```

**职责分离**：
- **DeepResearchV3Agent**: 宏观协调，规划和进度管理
- **DeepSearchV2Agent**: 单个子主题的深度研究
- **SectionWriterAgent**: 基于研究写作单个section

## 总结

Deep Research V3 Agent 展示了如何通过 Planning + ReAct 模式构建复杂的多步骤研究系统。核心优势包括：

1. **自动化**：从主题到最终报告全自动
2. **模块化**：每个Agent职责明确
3. **可组合**：Agent之间灵活组合
4. **可扩展**：易于添加新工具和功能
5. **可控制**：通过上下文管理精确控制流程

这种设计模式可以应用到其他需要多步骤协调的任务中。
