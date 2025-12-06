# 实现总结：BaseAgent 扩展与 Deep Search V2

## 完成的工作

### 1. BaseAgent 扩展 ✅

扩展了 `light_agent/core/base_agent.py`，实现了双模式支持：

#### 新增功能：
- **两种运行模式**：
  - `mode="react"`: 传统的 ReAct 循环（动态决策）
  - `mode="workflow"`: 结构化工作流执行（固定流程）

- **统一可调用接口**：
  - 实现 `__call__` 方法，Agent 可以被其他 Agent/Workflow 调用
  - Tool、Agent、Workflow 都是可调用对象

- **灵活的组合**：
  - `callables` 替代 `tools`，支持注册 Tool/Agent/Workflow
  - Agent 可以调用其他 Agent
  - Workflow 可以包含 Agent 作为节点

#### 核心代码变更：
```python
class BaseAgent:
    def __init__(
        self,
        mode: str = "react",  # 新增：模式选择
        workflow: Optional[Workflow] = None,  # 新增：工作流定义
        ...
    )

    async def __call__(self, task) -> str:  # 新增：可调用接口
        return await self.run(task)

    async def run(self, task) -> str:
        if self.mode == "react":
            return await self._run_react(task)
        elif self.mode == "workflow":
            return await self._run_workflow(task)
```

### 2. Workflow 类实现 ✅

新增 `Workflow` 类用于定义结构化执行流程：

```python
class Workflow:
    def __init__(
        self,
        nodes: List[Any],  # Tool/Agent/Workflow
        flow: str = "sequential"  # 或 "parallel"
    )

    async def __call__(self, input_data) -> str:
        # 执行工作流
```

**支持的流程类型**：
- `sequential`: 顺序执行
- `parallel`: 并行执行

### 3. Deep Search V2 Agent ✅

创建了新的 `light_agent/agents/deep_search_v2/` 目录，实现了基于 Workflow 的深度搜索和写作Agent：

#### 工作流程：
```
1. 深度研究阶段 (ReAct Agent)
   └─ 多轮信息搜索
   └─ 生成多组query调用Tavily
   └─ 直到信息足够

2. 段落写作阶段 (Workflow Agent)
   └─ Step 1: 大纲生成 (OutlineGenerator)
      └─ 基于研究结果生成结构化大纲
   └─ Step 2: 内容写作 (ContentWriter)
      └─ 根据大纲和信息写完整报告
```

#### 文件结构：
```
light_agent/agents/deep_search_v2/
├── __init__.py
├── agent.py           # DeepSearchV2Agent 实现
└── prompts.yaml       # 研究阶段的prompt配置
```

**设计原则：代码与 Prompt 分离**
- 所有 prompt 从 YAML 文件加载，不硬编码在代码中
- 便于调试、修改和版本管理
- 支持通过 `prompt_path` 参数自定义 prompt 文件

### 4. Section Writer Agent ✅ (独立Agent)

创建了独立的 `light_agent/agents/section_writer/` 目录：

**SectionWriterAgent** - 独立的工作流Agent：
- 完全独立的Agent，可被其他Agent调用
- 采用 workflow 模式，包含两个内部步骤
- 可单独使用，也可作为其他workflow的节点

**内部组件**：

1. **OutlineGenerator** (callable):
   - 基于研究结果生成结构化大纲
   - 输入：研究结果字符串
   - 输出：包含 section_title, requirements, collected_info, target_length 的字典

2. **ContentWriter** (callable):
   - 基于大纲和研究信息写完整报告
   - 输入：OutlineGenerator 的输出字典
   - 输出：完整的格式化报告
   - 支持不同长度目标：short/medium/long
   - 自动包含引用格式 [Source: URL]

**文件结构**：
```
light_agent/agents/section_writer/
├── __init__.py
├── agent.py           # SectionWriterAgent + OutlineGenerator + ContentWriter
└── prompts.yaml       # 大纲生成和内容写作的prompt配置
```

**设计原则：代码与 Prompt 分离**
- OutlineGenerator 和 ContentWriter 的 prompt 都从 YAML 加载
- 支持 `prompt_path` 参数自定义配置
- Prompt 模板使用 `.format()` 进行变量替换

**使用方式**：
```python
from light_agent.agents.section_writer import SectionWriterAgent

writer = SectionWriterAgent(model=model)
report = await writer.run(research_findings)

# 或使用自定义 prompt
writer = SectionWriterAgent(
    model=model,
    prompt_path=Path("custom_prompts.yaml")
)
```

### 5. 测试文件 ✅

创建了两个测试文件：

**`examples/test_deep_search_v2.py`**：
- 测试 DeepSearchV2Agent 的完整工作流
- 演示 ReAct 研究阶段 + Workflow 写作阶段
- 自动保存生成的报告

**`examples/test_section_writer.py`**：
- 单独测试 SectionWriterAgent
- 演示独立的大纲生成 + 内容写作流程
- 使用预定义的研究发现作为输入

## 架构设计特点

### 1. 极简设计
- 只增加了 `mode` 和 `workflow` 两个参数
- 核心逻辑清晰：react 或 workflow
- 没有引入复杂的抽象层

### 2. 统一接口
```python
# 所有这些都是可调用的
tool(input) → output
agent(task) → result
workflow(data) → result
```

### 3. 递归组合
```python
# Workflow 包含 Agent
workflow = Workflow([
    tool1,
    react_agent,  # Agent 作为节点
    sub_workflow  # Workflow 作为节点
])

# Agent 调用 Workflow
agent = BaseAgent(
    mode="react",
    tools=[search_tool, workflow]  # Workflow 作为工具
)

# 实际案例 - DeepSearchV2Agent
DeepSearchV2Agent (Workflow Agent)
├── Node 1: Research Agent (ReAct Agent)
│   └── 多轮搜索直到信息充足
└── Node 2: SectionWriterAgent (Workflow Agent) ← 独立的Agent!
    ├── Step 1: OutlineGenerator
    └── Step 2: ContentWriter
```

### 4. 向后兼容
- 现有的 ReAct Agent 完全不受影响
- `tools` 属性保留为 `callables` 的别名
- 旧代码无需修改

## 使用示例

### 基本 Workflow 使用

```python
from light_agent.core.base_agent import BaseAgent, Workflow

# 创建工作流
workflow = Workflow(
    nodes=[
        search_tool,    # 工具
        think_agent,    # ReAct Agent
        write_tool      # 工具
    ],
    flow="sequential"
)

# 创建 Workflow Agent
agent = BaseAgent(
    mode="workflow",
    workflow=workflow
)

result = await agent.run(task)
```

### Deep Search V2 使用

```python
from light_agent.agents.deep_search_v2 import DeepSearchV2Agent
from light_agent.models.openai import OpenAIModel
from light_agent.tools.tavily_search import TavilySearchTool

model = OpenAIModel(...)
search_tool = TavilySearchTool(...)

agent = DeepSearchV2Agent(
    model=model,
    search_tool=search_tool,
    max_research_steps=15
)

# 执行深度研究和写作
report = await agent.run("研究主题")
```

## 技术要点

### 1. Pydantic 兼容性
- Tool 类字段需要类型注解：`name: str = "..."`
- 私有属性使用 `PrivateAttr()`: `_model: Any = PrivateAttr()`

### 2. 可调用对象协议
- 实现 `__call__` 方法
- 接受 `str | dict` 输入
- 返回 `str` 输出

### 3. 工作流执行
- Sequential: 结果传递给下一个节点
- Parallel: 所有节点接收相同输入，结果合并

## 下一步改进方向

### 短期（可选）
- [ ] 添加条件分支支持 (ConditionalNode)
- [ ] 添加循环节点支持 (LoopNode)
- [ ] 改进结果合并策略

### 中期
- [ ] YAML 配置加载 Workflow
- [ ] 可视化工作流编辑器
- [ ] 执行追踪和调试工具

### 长期
- [ ] 分布式工作流执行
- [ ] 工作流版本管理
- [ ] 性能优化和缓存

## 测试状态

✅ BaseAgent 扩展 - 已完成
✅ Workflow 类 - 已完成
✅ Deep Search V2 Agent - 已完成
✅ Section Writer as Workflow Agent - 已完成
✅ 集成测试 - 测试通过

### 测试结果
- 成功执行了完整的研究和写作工作流
- Research Agent 执行了 3 轮搜索，生成了 8 组不同的查询
- OutlineGenerator 成功生成结构化大纲
- ContentWriter 基于大纲生成了完整的 1500+ 词报告
- 报告包含：引言、关键发现、不同视角、最新发展、结论和参考文献
- 所有工作流节点正确执行，数据正确传递

## 总结

本次实现成功将 BaseAgent 扩展为支持双模式的统一框架：
- **简洁**：只增加了最少的必要概念
- **灵活**：支持任意嵌套和组合
- **实用**：通过 Deep Search V2 验证了设计的可行性
- **优雅**：保持了代码的简洁和可读性

符合设计文档 `AGENT_ARCHITECTURE_DESIGN.md` 中的所有核心理念。