# Light Agent 架构设计文档

## 核心理念

**"一切皆可调用"** - Tool、Agent、Workflow 都实现统一的可调用接口，可以自由组合和嵌套。

## 设计原则

1. **简单优于复杂** - 最少的概念，最大的灵活性
2. **组合优于继承** - 通过组合实现复杂功能
3. **统一接口** - 所有组件遵循相同的调用协议
4. **递归嵌套** - Agent可以调用Agent，Workflow可以包含Workflow

## 核心组件

### 1. BaseAgent - 统一的执行框架

```python
class BaseAgent:
    def __init__(
        self,
        tools: List[Callable],      # 可以是Tool/Agent/Workflow
        model: Optional[Model],     # ReAct模式需要，Workflow模式可选
        mode: str = "react",        # "react" 或 "workflow"
        workflow: Optional[Workflow] = None,  # Workflow模式的定义
        name: str = "agent"
    )

    async def run(self, task: str) -> str:
        """统一的执行入口"""
        if self.mode == "react":
            return await self._run_react(task)
        else:
            return await self._run_workflow(task)

    async def __call__(self, task: str) -> str:
        """作为可调用对象，可被其他Agent/Workflow调用"""
        return await self.run(task)
```

### 2. 两种运行模式

#### 2.1 ReAct 模式
传统的 Reasoning + Acting 循环：
- 动态决策下一步操作
- 可以调用工具、其他Agent或Workflow
- 适合探索性、开放性任务

```python
# ReAct模式示例
agent = BaseAgent(
    mode="react",
    model=OpenAIModel(...),
    tools=[
        SearchTool(),           # 普通工具
        AnalysisAgent(...),     # 另一个Agent作为工具
        SummaryWorkflow(...)    # Workflow作为工具
    ]
)
```

#### 2.2 Workflow 模式
预定义的执行流程：
- 固定的执行顺序或条件分支
- 节点可以是Tool、Agent（任何模式）或子Workflow
- 适合结构化、可重复的任务

```python
# Workflow模式示例
agent = BaseAgent(
    mode="workflow",
    workflow=Workflow(
        nodes=[
            SearchTool(),           # 直接工具调用
            ThinkAgent(...),        # ReAct Agent作为节点
            RefineWorkflow(...)     # 子Workflow作为节点
        ],
        flow="sequential"  # 或 "parallel" 或自定义图
    )
)
```

### 3. 统一的可调用协议

所有组件实现相同的接口：

```python
class Callable(Protocol):
    async def __call__(self, input: str | dict) -> str | dict:
        """统一的调用接口"""
        ...

# Tool、Agent、Workflow都实现这个接口
class Tool(Callable): ...
class BaseAgent(Callable): ...
class Workflow(Callable): ...
```

### 4. Workflow 定义

极简的工作流定义：

```python
class Workflow:
    def __init__(
        self,
        nodes: List[Callable],
        flow: str | dict = "sequential"
    ):
        self.nodes = nodes
        self.flow = flow

    async def __call__(self, input):
        """执行工作流"""
        if self.flow == "sequential":
            result = input
            for node in self.nodes:
                result = await node(result)
            return result
        elif self.flow == "parallel":
            results = await asyncio.gather(*[
                node(input) for node in self.nodes
            ])
            return self.merge_results(results)
        else:
            # 自定义流程图执行
            return await self.execute_graph(input)
```

## 实现要点

### 1. Tool 注册的扩展

现有的tool字典扩展为支持所有可调用对象：

```python
# BaseAgent._register_callables()
self.callables = {}
for item in tools:
    if hasattr(item, 'name'):
        name = item.name
    elif isinstance(item, BaseAgent):
        name = f"agent_{item.name}"
    else:
        name = f"callable_{id(item)}"

    self.callables[name] = item
```

### 2. 在 ReAct 中调用其他 Agent

```python
# BaseAgent._act() 方法中
async def _act(self, tool_calls):
    results = []
    for call in tool_calls:
        callable_obj = self.callables[call.name]

        # 统一调用，不管是Tool还是Agent
        if isinstance(call.arguments, dict):
            result = await callable_obj(**call.arguments)
        else:
            result = await callable_obj(call.arguments)

        results.append(result)
    return results
```

### 3. Planning Interval 机制（参考 Skywork）

在 ReAct 模式中加入周期性规划：

```python
class BaseAgent:
    def __init__(
        self,
        planning_interval: int = 0,  # 0表示不启用
        ...
    ):
        self.planning_interval = planning_interval

    async def _run_react(self, task):
        if self.planning_interval > 0:
            # 每N步重新规划
            step_count = 0
            while not done:
                if step_count % self.planning_interval == 0:
                    await self._replan()
                result = await self._react_step()
                step_count += 1
        else:
            # 传统ReAct循环
            return await self._traditional_react(task)
```

## 使用示例

### 示例1：深度研究系统

```python
# 研究工作流（Workflow模式）
research_workflow = BaseAgent(
    mode="workflow",
    name="research_workflow",
    workflow=Workflow(
        nodes=[
            # 1. 规划阶段 - ReAct Agent
            BaseAgent(
                mode="react",
                model=DeepSeekModel(),
                tools=[PlanningTool()],
                name="planner"
            ),

            # 2. 并行研究 - 多个ReAct Agent
            ParallelExecutor([
                BaseAgent(mode="react", tools=[SearchTool()], name="researcher1"),
                BaseAgent(mode="react", tools=[SearchTool()], name="researcher2"),
            ]),

            # 3. 写作阶段 - 带Planning Interval的Agent
            BaseAgent(
                mode="react",
                planning_interval=3,  # 每3步重新规划
                tools=[WriteTool()],
                name="writer"
            ),

            # 4. 格式化 - 直接工具调用
            FormatTool()
        ],
        flow="sequential"
    )
)

# 主Agent可以调用研究工作流
main_agent = BaseAgent(
    mode="react",
    tools=[
        CalculatorTool(),
        research_workflow,  # 整个工作流作为一个"工具"
    ]
)

# 使用
result = await main_agent.run("写一份关于AI的研究报告")
```

### 示例2：代码审查系统

```python
# 混合模式 - Workflow中包含ReAct节点
code_review = BaseAgent(
    mode="workflow",
    workflow=Workflow(
        nodes=[
            ParseCodeTool(),  # 固定工具

            # 条件分支
            ConditionalNode(
                condition=lambda x: x.get("complexity") > 5,
                if_true=BaseAgent(  # 复杂代码用ReAct深度分析
                    mode="react",
                    tools=[SecurityCheck(), LogicAnalysis()]
                ),
                if_false=QuickCheckTool()  # 简单代码快速检查
            ),

            ReportGenerator()  # 固定报告生成
        ]
    )
)
```

### 示例3：递归调用

```python
# Agent A 可以调用 Agent B
agent_b = BaseAgent(
    mode="react",
    tools=[SearchTool()],
    name="agent_b"
)

agent_a = BaseAgent(
    mode="react",
    tools=[
        CalculatorTool(),
        agent_b  # B作为A的工具
    ],
    name="agent_a"
)

# Workflow也可以作为工具被调用
workflow_c = BaseAgent(
    mode="workflow",
    workflow=Workflow([...])
)

agent_main = BaseAgent(
    mode="react",
    tools=[agent_a, workflow_c]  # 调用其他Agent和Workflow
)
```

## 配置驱动（YAML）

支持通过YAML定义Agent和Workflow：

```yaml
# agent_config.yaml
name: research_agent
mode: workflow

workflow:
  flow: sequential
  nodes:
    - type: agent
      name: planner
      mode: react
      model: deepseek-chat
      tools:
        - search
        - calculate

    - type: parallel
      nodes:
        - type: agent
          mode: react
          tools: [search]
        - type: tool
          name: database_query

    - type: tool
      name: format_report
```

## 优势

1. **极简设计**
   - 只有两个模式：react 和 workflow
   - 一个统一接口：callable
   - 核心代码不超过200行

2. **最大灵活性**
   - 任意嵌套：Agent调用Agent，Workflow包含Workflow
   - 混合模式：ReAct和Workflow自由组合
   - 递归组合：没有层级限制

3. **易于扩展**
   - 新增Tool/Agent/Workflow都遵循同一接口
   - 通过组合实现新功能，无需修改核心代码
   - 配置驱动，支持动态加载

4. **向后兼容**
   - 现有的Tool系统只需小幅调整
   - 现有的Agent可以直接作为节点使用
   - 渐进式迁移路径

## 实现计划

### Phase 1：核心功能（1周）
- [ ] 扩展BaseAgent支持两种模式
- [ ] 实现统一的Callable接口
- [ ] 支持Agent/Workflow作为Tool注册

### Phase 2：Workflow支持（1周）
- [ ] 实现Workflow类
- [ ] 支持sequential/parallel执行
- [ ] 条件分支支持

### Phase 3：增强功能（2周）
- [ ] Planning Interval机制
- [ ] YAML配置加载
- [ ] 执行追踪和调试

### Phase 4：优化（1周）
- [ ] 性能优化
- [ ] 错误处理
- [ ] 文档和示例

## 总结

这个设计的核心哲学是：**用最少的概念实现最大的灵活性**。

- 不引入ExecutionGraph、Strategy Pattern等复杂概念
- 不需要多层继承体系
- 不需要复杂的状态机

只需要：
1. 两种模式（react/workflow）
2. 一个接口（callable）
3. 自由组合（递归嵌套）

这就是 Light Agent 的设计 - 轻量、灵活、强大。