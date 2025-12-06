# Light Agent Framework - 设计文档 (中文版)

## 1. 核心设计理念

**最重要的原则**:

> **新 Agent 只需要最少的代码 (~15-40行) - 只需要 Prompts + Tools!**

### 1.1 设计哲学

传统的 Agent 框架 (如 smolagents) 需要为每个新 Agent 编写大量代码 (~200-300 行),包括:
- ReAct 循环逻辑
- 工具调用逻辑
- 消息管理
- 错误处理
- ... 等等

**Light Agent 的创新**:
- ✅ ReAct 循环逻辑 → `BaseAgent` 实现一次,所有 Agent 复用
- ✅ Agent 行为 → YAML Prompts 定义,不是代码
- ✅ 工具列表 → 参数注入,不是硬编码
- ✅ 新 Agent → 只需加载 Prompts (~15-40 行)

### 1.2 设计对比

```
┌─────────────────────────────────────────────────────────┐
│ 传统方式 (smolagents)                                    │
│                                                          │
│  每个 Agent:                                             │
│  ├─ 实现 ReAct 循环          (~100 行)                   │
│  ├─ 实现工具调用             (~50 行)                    │
│  ├─ 实现消息管理             (~30 行)                    │
│  ├─ 实现错误处理             (~20 行)                    │
│  └─ 其他定制逻辑             (~50 行)                    │
│                                                          │
│  总计: ~250 行/Agent                                     │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│ Light Agent 方式                                         │
│                                                          │
│  BaseAgent (写一次,250 行):                             │
│  ├─ ReAct 循环               (~50 行)                    │
│  ├─ Think 步骤               (~20 行)                    │
│  ├─ Act 步骤 (并发)          (~30 行)                    │
│  ├─ Observe 步骤             (~30 行)                    │
│  ├─ 消息管理                 (~40 行)                    │
│  ├─ 错误处理                 (~30 行)                    │
│  └─ Prompt 渲染              (~50 行)                    │
│                                                          │
│  每个新 Agent (15-40 行):                                │
│  └─ 加载 YAML Prompts        (~15 行)                    │
│                                                          │
│  Prompts (YAML, 30-40 行):                               │
│  ├─ system_prompt            (~20 行)                    │
│  └─ task_prompt              (~10 行)                    │
│                                                          │
│  总计: ~40 行代码 + ~30 行配置                           │
└─────────────────────────────────────────────────────────┘
```

---

## 2. ReAct 框架实现

### 2.1 什么是 ReAct?

ReAct = **Rea**soning (推理) + **Act**ing (行动)

**核心思想**:
1. **Think (思考)**: LLM 分析当前情况,决定下一步行动
2. **Act (行动)**: 执行工具调用
3. **Observe (观察)**: 观察工具执行结果
4. **循环**: 重复上述过程,直到完成任务

### 2.2 ReAct 在哪里实现?

**核心文件**: `light_agent/core/base_agent.py`

所有 ReAct 逻辑都在这个文件中实现,任何继承 `BaseAgent` 的 Agent 自动获得 ReAct 能力。

### 2.3 ReAct 主循环实现

**位置**: `base_agent.py` 第 105-155 行

```python
async def run(self, task: str) -> str:
    """
    ReAct 主循环

    这是整个 Agent 的核心逻辑!
    所有继承 BaseAgent 的 Agent 都会执行这个循环
    """

    # ========================================
    # 初始化: 准备对话历史
    # ========================================
    self.messages = [
        ChatMessage(role="system", content=self._render_system_prompt()),
        ChatMessage(role="user", content=self._render_task_prompt(task)),
    ]

    # ========================================
    # ReAct 循环: Think → Act → Observe
    # ========================================
    while self.step_count < self.max_steps:
        self.step_count += 1

        # ┌─────────────────────────────────┐
        # │ 步骤 1: THINK (思考)            │
        # └─────────────────────────────────┘
        response = await self._think()

        # LLM 分析 self.messages (对话历史)
        # 决定:
        #   - 调用什么工具? (tool_calls)
        #   - 还是直接给出答案? (content)

        # 检查: LLM 是否直接给出答案 (没有工具调用)
        if response.tool_calls is None or len(response.tool_calls) == 0:
            # 没有工具调用 = 任务完成
            final_answer = response.content or "No answer provided"
            self._log(f"Final answer: {final_answer}")
            return final_answer

        # ┌─────────────────────────────────┐
        # │ 步骤 2: ACT (行动)              │
        # └─────────────────────────────────┘
        tool_results = await self._act(response.tool_calls)

        # 并发执行所有工具调用
        # 例如: 同时执行 3 个搜索 → 耗时 = max(3个搜索时间)

        # 检查: 是否调用了 final_answer 工具?
        for i, tool_call in enumerate(response.tool_calls):
            if tool_call.name == "final_answer" and tool_results[i].success:
                # final_answer 工具被成功调用 = 任务完成
                final_answer = tool_results[i].output
                self._log(f"Final answer: {final_answer}")
                return str(final_answer)

        # ┌─────────────────────────────────┐
        # │ 步骤 3: OBSERVE (观察)          │
        # └─────────────────────────────────┘
        await self._observe(response, tool_results)

        # 将 LLM 的响应 + 工具结果 添加到 self.messages
        # 下一次循环时,LLM 会看到这些新信息,继续推理

    # 达到最大步数限制
    self._log("Max steps reached without final answer")
    return "Agent stopped due to max steps limit."
```

### 2.4 Think 步骤详解

**位置**: `base_agent.py` 第 157-177 行

```python
async def _think(self) -> ChatMessage:
    """
    Think 步骤: LLM 分析当前情况,决定下一步行动

    工作流程:
    1. 将 self.messages (对话历史) 发送给 LLM
    2. LLM 分析历史,决定:
       - 需要调用什么工具? → 返回 tool_calls
       - 还是已经有答案? → 返回 content
    3. 返回 LLM 的响应
    """
    self._log("Thinking...")

    # 调用 LLM
    response = await self.model.generate(
        messages=self.messages,           # 完整的对话历史
        tools=list(self.tools.values()),  # 可用工具列表
    )

    # 打印日志: LLM 的决定
    if response.tool_calls:
        self._log(f"Planning to call {len(response.tool_calls)} tools")
        for tc in response.tool_calls:
            self._log(f"  - {tc.name}({tc.arguments})")
    else:
        self._log(f"Response: {response.content[:100]}...")

    return response
```

**LLM 看到的消息格式示例**:

```python
# 第 1 次 Think:
self.messages = [
    {
        "role": "system",
        "content": "You are an assistant. Tools: calculator, search, final_answer..."
    },
    {
        "role": "user",
        "content": "What is 2 + 2?"
    }
]

# LLM 决定: 需要调用 calculator 工具
# 返回: ChatMessage(tool_calls=[{name: "calculator", args: {expression: "2+2"}}])

# 第 2 次 Think:
self.messages = [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "What is 2 + 2?"},
    {"role": "assistant", "tool_calls": [...]},  # LLM 的上一次响应
    {"role": "tool", "content": "2+2 = 4", "name": "calculator"},  # 工具结果
]

# LLM 看到 calculator 返回 "4"
# 决定: 任务完成,调用 final_answer
# 返回: ChatMessage(tool_calls=[{name: "final_answer", args: {answer: "4"}}])
```

### 2.5 Act 步骤详解

**位置**: `base_agent.py` 第 179-210 行

```python
async def _act(self, tool_calls: list[ToolCall]) -> list[ToolResult]:
    """
    Act 步骤: 并发执行所有工具调用

    关键创新: 使用 asyncio.gather 实现真正的并发执行!

    工作流程:
    1. 为每个工具调用创建异步任务
    2. 使用 asyncio.gather 并发执行所有任务
    3. 收集所有结果
    4. 处理异常
    """
    self._log(f"Executing {len(tool_calls)} tools...")

    # ========================================
    # 关键: 并发执行工具
    # ========================================
    tasks = [self._execute_tool(tc) for tc in tool_calls]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # 处理结果和异常
    tool_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            # 工具执行出错
            tool_results.append(
                ToolResult(
                    output=None,
                    error=f"Tool execution failed: {str(result)}"
                )
            )
            self._log(f"Tool {tool_calls[i].name} failed: {result}", level="ERROR")
        else:
            # 工具执行成功
            tool_results.append(result)
            status = "✓" if result.success else "✗"
            self._log(f"{status} {tool_calls[i].name}: {str(result.output)[:100]}...")

    return tool_results
```

**并发执行示例**:

```python
# 场景: LLM 决定调用 3 个工具
tool_calls = [
    ToolCall(name="tavily_search", args={"query": "Python latest version"}),
    ToolCall(name="tavily_search", args={"query": "AI developments"}),
    ToolCall(name="calculator", args={"expression": "2+2"}),
]

# ========================================
# 传统方式: 顺序执行
# ========================================
results = []
for tc in tool_calls:
    result = await execute_tool(tc)  # 假设每个工具耗时 2 秒
    results.append(result)

# 总耗时: 2 + 2 + 2 = 6 秒

# ========================================
# Light Agent 方式: 并发执行
# ========================================
tasks = [execute_tool(tc) for tc in tool_calls]
results = await asyncio.gather(*tasks)  # 3 个工具同时执行!

# 总耗时: max(2, 2, 2) = 2 秒

# 性能提升: 6秒 → 2秒 = 3倍加速!
```

### 2.6 Observe 步骤详解

**位置**: `base_agent.py` 第 228-260 行

```python
async def _observe(
    self,
    assistant_message: ChatMessage,
    tool_results: list[ToolResult]
):
    """
    Observe 步骤: 将 LLM 的响应 + 工具结果 添加到对话历史

    为什么需要这一步?
    - ReAct 是一个循环: Think → Act → Observe → Think → ...
    - 下一次 Think 时,LLM 需要看到工具的执行结果
    - 这样 LLM 才能基于新信息继续推理

    工作流程:
    1. 添加 LLM 的响应消息 (包含 tool_calls)
    2. 为每个工具调用添加结果消息 (role="tool")
    """

    # 1. 添加 LLM 的响应
    self.messages.append(assistant_message)

    # 2. 为每个工具调用添加结果
    if assistant_message.tool_calls:
        for tool_call, result in zip(assistant_message.tool_calls, tool_results):
            # 格式化工具结果
            if result.success:
                content = str(result.output)
            else:
                content = f"Error: {result.error}"

            # 添加工具结果消息
            self.messages.append(
                ChatMessage(
                    role="tool",                    # 工具角色
                    content=content,                # 工具输出
                    tool_call_id=tool_call.id,      # 关联到哪个工具调用
                    name=tool_call.name,            # 工具名称
                )
            )

    self._log(f"Observation added. Total messages: {len(self.messages)}")
```

**消息历史的增长过程**:

```python
# ========================================
# 初始状态
# ========================================
self.messages = [
    {"role": "system", "content": "You are an assistant..."},
    {"role": "user", "content": "What is 2+2?"},
]

# ========================================
# Step 1: Think
# ========================================
# LLM 分析 messages,决定调用 calculator
# (此时 messages 不变)

# ========================================
# Step 1: Act
# ========================================
# 执行 calculator("2+2") → 返回 "4"
# (此时 messages 不变)

# ========================================
# Step 1: Observe
# ========================================
# 添加 LLM 的响应 + 工具结果
self.messages = [
    {"role": "system", "content": "You are an assistant..."},
    {"role": "user", "content": "What is 2+2?"},
    # 新增: LLM 的响应
    {
        "role": "assistant",
        "tool_calls": [
            {"id": "call_1", "name": "calculator", "arguments": {"expression": "2+2"}}
        ]
    },
    # 新增: 工具结果
    {
        "role": "tool",
        "content": "2+2 = 4",
        "tool_call_id": "call_1",
        "name": "calculator"
    },
]

# ========================================
# Step 2: Think
# ========================================
# LLM 看到 calculator 返回 "4"
# 决定调用 final_answer("The answer is 4")

# ========================================
# Step 2: Act
# ========================================
# 执行 final_answer → 检测到 final_answer
# → 返回结果,停止循环!

# 最终的 messages 历史:
self.messages = [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "What is 2+2?"},
    {"role": "assistant", "tool_calls": [...]},
    {"role": "tool", "content": "2+2 = 4", ...},
    {"role": "assistant", "tool_calls": [...]},
    {"role": "tool", "content": "The answer is 4", ...},
]
```

---

## 3. 完整执行流程示例

### 3.1 场景: 用户问 "What is 2+2?"

```
┌─────────────────────────────────────────────────────────────┐
│ 用户调用: agent.run("What is 2+2?")                          │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ 初始化阶段                                                   │
│                                                              │
│ self.messages = [                                            │
│     {"role": "system", "content": "You are an assistant..."} │
│     {"role": "user", "content": "What is 2+2?"}              │
│ ]                                                            │
│                                                              │
│ self.step_count = 0                                          │
│ self.max_steps = 10                                          │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│                     ReAct 循环开始                           │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 1: THINK                                                │
│                                                              │
│ → self.step_count = 1                                        │
│ → 调用: response = await self._think()                       │
│                                                              │
│   LLM 输入:                                                  │
│   - messages: [system, user]                                 │
│   - tools: [calculator, tavily_search, final_answer]         │
│                                                              │
│   LLM 分析:                                                  │
│   "用户问 2+2,我需要用 calculator 工具计算"                  │
│                                                              │
│   LLM 输出:                                                  │
│   response = ChatMessage(                                    │
│       role="assistant",                                      │
│       tool_calls=[{                                          │
│           id: "call_1",                                      │
│           name: "calculator",                                │
│           arguments: {"expression": "2+2"}                   │
│       }]                                                     │
│   )                                                          │
│                                                              │
│ → 日志: "Planning to call 1 tools"                          │
│ → 日志: "  - calculator({'expression': '2+2'})"             │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 1: ACT                                                  │
│                                                              │
│ → 调用: tool_results = await self._act(response.tool_calls)  │
│                                                              │
│   执行 calculator 工具:                                      │
│   - 工具: CalculatorTool                                     │
│   - 参数: {"expression": "2+2"}                              │
│   - 执行: eval("2+2") = 4                                    │
│   - 返回: ToolResult(output="2+2 = 4")                       │
│                                                              │
│ → 日志: "Executing 1 tools..."                              │
│ → 日志: "✓ calculator: 2+2 = 4..."                          │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 1: 检查 final_answer                                    │
│                                                              │
│ → tool_call.name = "calculator" ≠ "final_answer"             │
│ → 继续执行 (不返回)                                          │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 1: OBSERVE                                              │
│                                                              │
│ → 调用: await self._observe(response, tool_results)          │
│                                                              │
│   添加消息:                                                  │
│   1. assistant 消息 (包含 tool_calls)                        │
│   2. tool 消息 (包含工具结果)                                │
│                                                              │
│   更新后的 self.messages:                                    │
│   [                                                          │
│       {"role": "system", "content": "..."},                  │
│       {"role": "user", "content": "What is 2+2?"},           │
│       {"role": "assistant", "tool_calls": [...]},   # 新增  │
│       {"role": "tool", "content": "2+2 = 4", ...},  # 新增  │
│   ]                                                          │
│                                                              │
│ → 日志: "Observation added. Total messages: 4"              │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 2: THINK                                                │
│                                                              │
│ → self.step_count = 2                                        │
│ → 调用: response = await self._think()                       │
│                                                              │
│   LLM 输入:                                                  │
│   - messages: [system, user, assistant, tool] (4条消息)      │
│   - tools: [calculator, tavily_search, final_answer]         │
│                                                              │
│   LLM 分析:                                                  │
│   "calculator 返回了 '2+2 = 4'"                              │
│   "我已经有答案了,调用 final_answer 返回结果"               │
│                                                              │
│   LLM 输出:                                                  │
│   response = ChatMessage(                                    │
│       role="assistant",                                      │
│       tool_calls=[{                                          │
│           id: "call_2",                                      │
│           name: "final_answer",                              │
│           arguments: {"answer": "The answer is 4"}           │
│       }]                                                     │
│   )                                                          │
│                                                              │
│ → 日志: "Planning to call 1 tools"                          │
│ → 日志: "  - final_answer({'answer': 'The answer is 4'})"   │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 2: ACT                                                  │
│                                                              │
│ → 调用: tool_results = await self._act(response.tool_calls)  │
│                                                              │
│   执行 final_answer 工具:                                    │
│   - 工具: FinalAnswerTool                                    │
│   - 参数: {"answer": "The answer is 4"}                      │
│   - 返回: ToolResult(output="The answer is 4")               │
│                                                              │
│ → 日志: "✓ final_answer: The answer is 4..."                │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ Step 2: 检查 final_answer                                    │
│                                                              │
│ → tool_call.name = "final_answer" ✓                          │
│ → tool_results[0].success = True ✓                           │
│                                                              │
│ → final_answer = "The answer is 4"                           │
│ → 日志: "Final answer: The answer is 4"                     │
│ → return "The answer is 4"                                   │
│                                                              │
│ → ReAct 循环终止!                                            │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│ 返回给用户: "The answer is 4"                                │
│                                                              │
│ 统计信息:                                                    │
│ - 总步数: 2 步                                               │
│ - 工具调用: calculator, final_answer                         │
│ - 耗时: ~2-3 秒 (取决于 LLM 速度)                            │
└─────────────────────────────────────────────────────────────┘
```

---

## 4. 为什么子类 Agent 不需要实现 ReAct?

### 4.1 核心原因

**ReAct 循环的逻辑是通用的,对所有 Agent 都一样!**

无论是:
- GeneralAgent (通用助手)
- DeepResearchAgent (深度研究)
- CodeAgent (代码助手)
- ... 任何其他 Agent

它们的 ReAct 循环都是:
1. Think: LLM 分析历史,决定下一步
2. Act: 执行工具
3. Observe: 记录结果
4. 循环直到完成

**唯一的区别**: 不同 Agent 的 `system_prompt` 不同,这会影响 LLM 在 Think 步骤中的决策!

### 4.2 GeneralAgent 实现

**文件**: `light_agent/agents/general_agent.py` (40 行)

```python
import yaml
from pathlib import Path
from light_agent.core.base_agent import BaseAgent
from light_agent.core.registry import AGENT

@AGENT.register_module(name="general_agent")
class GeneralAgent(BaseAgent):
    """
    通用 Agent - 只需加载 Prompts!

    ReAct 循环在 BaseAgent 中实现,这里不需要重复
    """

    def __init__(
        self,
        tools,
        model,
        prompt_path="prompts/general_agent.yaml",
        max_steps=10,
        verbose=True,
    ):
        # ========================================
        # 步骤 1: 加载 YAML Prompts
        # ========================================
        prompt_path = Path(prompt_path)
        with open(prompt_path, "r", encoding="utf-8") as f:
            prompts = yaml.safe_load(f)

        # ========================================
        # 步骤 2: 传给 BaseAgent
        # ========================================
        super().__init__(
            tools=tools,
            model=model,
            system_prompt=prompts["system_prompt"],  # 唯一的定制!
            task_prompt=prompts["task_prompt"],
            max_steps=max_steps,
            name="general_agent",
            verbose=verbose,
        )

        # ========================================
        # 就这样! 没有其他代码了!
        # ReAct 循环逻辑全部继承自 BaseAgent
        # ========================================
```

### 4.3 DeepResearchAgent 实现

**文件**: `light_agent/agents/deep_research_agent.py` (40 行)

```python
import yaml
from pathlib import Path
from light_agent.core.base_agent import BaseAgent
from light_agent.core.registry import AGENT

@AGENT.register_module(name="deep_research_agent")
class DeepResearchAgent(BaseAgent):
    """
    深度研究 Agent - 结构完全相同!

    唯一区别: 加载不同的 YAML 文件
    """

    def __init__(
        self,
        tools,
        model,
        prompt_path="prompts/deep_research_agent.yaml",  # 不同的 YAML
        max_steps=15,  # 研究任务需要更多步骤
        verbose=True,
    ):
        # 步骤 1: 加载 YAML Prompts (不同的文件)
        prompt_path = Path(prompt_path)
        with open(prompt_path, "r", encoding="utf-8") as f:
            prompts = yaml.safe_load(f)

        # 步骤 2: 传给 BaseAgent (完全相同的逻辑)
        super().__init__(
            tools=tools,
            model=model,
            system_prompt=prompts["system_prompt"],  # 不同的 prompt
            task_prompt=prompts["task_prompt"],
            max_steps=max_steps,
            name="deep_research_agent",
            verbose=verbose,
        )

        # 就这样! 代码完全相同!
        # 行为的区别来自不同的 Prompts
```

### 4.4 代码对比

```python
# ============================================
# GeneralAgent vs DeepResearchAgent
# ============================================

# 相同部分 (100%):
# 1. 导入语句                    ✓
# 2. 类定义                      ✓
# 3. __init__ 方法结构            ✓
# 4. 加载 YAML 的代码             ✓
# 5. 调用 super().__init__() 的代码  ✓

# 不同部分:
# 1. prompt_path 默认值           ← 不同的 YAML 文件
# 2. max_steps 默认值             ← 研究任务需要更多步骤
# 3. name 参数                    ← Agent 名称

# 代码相似度: 95%!
```

---

## 5. Prompts 如何影响 Agent 行为?

### 5.1 GeneralAgent 的 Prompt

**文件**: `prompts/general_agent.yaml`

```yaml
system_prompt: |
  You are an expert assistant who can solve any task using tool calls.
  You will be given a task to solve as best you can.

  To do so, you have been given access to the following tools:
  {{ tool_descriptions }}  # 自动注入工具列表

  ## How to use tools:

  The tool call you make is an "action". After the tool is executed,
  you will get the result as an "observation".
  This Action/Observation cycle can repeat multiple times.

  ## Rules:

  1. ALWAYS provide a tool call when you need information
  2. Use the right arguments for tools
  3. Only call tools when needed
  4. Never repeat the exact same tool call
  5. When you have enough information, call 'final_answer' tool

  ## Example workflow:

  Task: "What is the weather in Beijing?"

  Step 1 - Think: I need to search for Beijing weather
  Step 1 - Act: Call search tool
  Step 1 - Observe: "Beijing: 15°C, sunny"

  Step 2 - Think: I have the answer
  Step 2 - Act: Call final_answer with "Beijing is 15°C and sunny"

  Now begin!

task_prompt: |
  Here is your task:
  {{ task }}  # 用户的任务

  Think step by step and use tools to help you solve this task.
```

**结果**: LLM 会根据需要调用工具,完成任务后调用 `final_answer`

### 5.2 DeepResearchAgent 的 Prompt

**文件**: `prompts/deep_research_agent.yaml`

```yaml
system_prompt: |
  You are a deep research specialist who excels at finding
  comprehensive information through web searches.

  Your tools:
  {{ tool_descriptions }}

  ## Your Research Process:

  1. **Search broadly first**: Start with a general search to understand the topic
  2. **Identify gaps**: After reading initial results, identify missing information
  3. **Search specifically**: Make targeted searches to fill the gaps (2-3 searches)
  4. **Synthesize**: Combine all information into a comprehensive answer

  ## Best Practices:

  - Make 2-3 searches to get diverse perspectives
  - Use different search queries to explore various aspects
  - Extract key insights from search results
  - Cite sources in your final answer (mention URLs)
  - Be thorough but concise

  ## Example Research Flow:

  Task: "What are the latest developments in quantum computing?"

  Search 1: "quantum computing latest developments 2024"
  → Observe: General overview, company announcements

  Search 2: "quantum computing breakthrough 2024"
  → Observe: Specific technical achievements

  Search 3: "quantum computing applications industry"
  → Observe: Real-world use cases

  Final Answer: Synthesize all findings with source citations

  Now conduct your research!

task_prompt: |
  Research Task: {{ task }}

  Instructions:
  - Perform multiple searches to gather comprehensive information
  - Think critically about what information you need
  - Provide a well-structured answer with source citations
```

**结果**: LLM 会进行多次搜索,然后综合结果并引用来源

### 5.3 Prompt 如何影响 LLM 决策?

**场景**: 用户问 "What is quantum computing?"

#### GeneralAgent 的行为:

```
Step 1 - Think:
LLM 思考: "我需要搜索 quantum computing 的信息"
决定: 调用 tavily_search("quantum computing")

Step 2 - Think:
LLM 看到搜索结果
思考: "我有足够的信息了,可以回答了"
决定: 调用 final_answer("Quantum computing is...")

总步数: 2 步
搜索次数: 1 次
```

#### DeepResearchAgent 的行为:

```
Step 1 - Think:
LLM 思考: "按照研究流程,先做 broad search"
决定: 调用 tavily_search("quantum computing overview")

Step 2 - Think:
LLM 看到搜索结果
思考: "这是概述,我需要更具体的信息"
决定: 调用 tavily_search("quantum computing applications")

Step 3 - Think:
LLM 看到第二次搜索结果
思考: "还需要最新发展的信息"
决定: 调用 tavily_search("quantum computing latest developments 2024")

Step 4 - Think:
LLM 综合所有搜索结果
思考: "现在信息全面了,可以综合回答了"
决定: 调用 final_answer("Quantum computing is... [综合回答 + 来源引用]")

总步数: 4 步
搜索次数: 3 次
结果质量: 更全面,有来源引用
```

**区别来源**: 完全是 Prompts 的不同!

---

## 6. 架构全景图

```
┌─────────────────────────────────────────────────────────────┐
│                       用户应用层                              │
│                                                              │
│   from light_agent.agents.general_agent import GeneralAgent │
│                                                              │
│   agent = GeneralAgent(                                      │
│       tools=[TavilySearch(), Calculator()],                  │
│       model=OpenAIModel(...),                                │
│       prompt_path="prompts/general_agent.yaml"               │
│   )                                                          │
│                                                              │
│   result = await agent.run("Your task")                      │
└─────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────┐
│                      Agent 层                                │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │GeneralAgent  │  │DeepResearch  │  │ YourAgent    │      │
│  │              │  │Agent         │  │              │      │
│  │ (~40 lines)  │  │ (~40 lines)  │  │ (~40 lines)  │      │
│  │              │  │              │  │              │      │
│  │ 唯一功能:    │  │ 唯一功能:    │  │ 唯一功能:    │      │
│  │ 加载 YAML    │  │ 加载 YAML    │  │ 加载 YAML    │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                 │                 │              │
│         └─────────────────┴─────────────────┘              │
│                           ↓                                 │
│                  继承 BaseAgent                             │
│                           ↓                                 │
│         ┌─────────────────────────────────┐                │
│         │      BaseAgent (~250 lines)     │                │
│         │                                 │                │
│         │  ┌───────────────────────────┐  │                │
│         │  │ run() - ReAct 主循环      │  │                │
│         │  │  while step < max_steps:  │  │                │
│         │  │    response = _think()    │  │                │
│         │  │    results = _act(...)    │  │                │
│         │  │    _observe(...)          │  │                │
│         │  └───────────────────────────┘  │                │
│         │                                 │                │
│         │  ┌───────────────────────────┐  │                │
│         │  │ _think() - Think 步骤     │  │                │
│         │  │  调用 LLM,获取响应        │  │                │
│         │  └───────────────────────────┘  │                │
│         │                                 │                │
│         │  ┌───────────────────────────┐  │                │
│         │  │ _act() - Act 步骤         │  │                │
│         │  │  并发执行工具             │  │                │
│         │  │  asyncio.gather(...)      │  │                │
│         │  └───────────────────────────┘  │                │
│         │                                 │                │
│         │  ┌───────────────────────────┐  │                │
│         │  │ _observe() - Observe 步骤 │  │                │
│         │  │  添加结果到消息历史       │  │                │
│         │  └───────────────────────────┘  │                │
│         └─────────────────────────────────┘                │
└─────────────────────────────────────────────────────────────┘
                        ↓
        ┌───────────────┴───────────────┬──────────────────┐
        ↓                               ↓                  ↓
┌──────────────┐              ┌──────────────┐   ┌──────────────┐
│  Tool 层     │              │  Model 层    │   │  Core 层     │
│              │              │              │   │              │
│ TavilySearch │              │ OpenAIModel  │   │ ChatMessage  │
│ Calculator   │              │ DeepSeek     │   │ ToolCall     │
│ FinalAnswer  │              │ Custom...    │   │ ToolResult   │
│ ...          │              │              │   │ Registry     │
└──────────────┘              └──────────────┘   └──────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    Prompts 配置层                            │
│                                                              │
│  prompts/general_agent.yaml                                  │
│  ├─ system_prompt: "You are an assistant..."                │
│  └─ task_prompt: "{{ task }}"                                │
│                                                              │
│  prompts/deep_research_agent.yaml                            │
│  ├─ system_prompt: "You are a researcher..."                │
│  └─ task_prompt: "Research: {{ task }}"                      │
└─────────────────────────────────────────────────────────────┘
```

---

## 7. 关键设计决策

### 7.1 为什么使用 Jinja2 模板?

**需求**: Prompts 需要动态内容
- 工具列表 (每个 Agent 的工具可能不同)
- 用户任务 (每次调用不同)

**传统方式**:
```python
system_prompt = f"""
You are an assistant.

Tools:
{'\n'.join([f"- {tool.name}: {tool.description}" for tool in tools])}
"""
```

**Light Agent 方式**:
```python
# Prompt 模板 (YAML)
system_prompt: |
  You are an assistant.

  Tools:
  {{ tool_descriptions }}  # Jinja2 变量

# 渲染
template = Template(prompts["system_prompt"])
rendered = template.render(tool_descriptions=formatted_tools)
```

**优势**:
- ✅ 分离配置和代码
- ✅ 更容易修改 prompts
- ✅ 支持条件、循环等复杂逻辑

### 7.2 为什么使用异步 (async/await)?

**对比**:

```python
# ========================================
# 同步方式 (smolagents)
# ========================================
def execute_tools(tool_calls):
    results = []
    for tc in tool_calls:
        result = execute_tool(tc)  # 阻塞
        results.append(result)
    return results

# 耗时: sum(所有工具时间)

# ========================================
# 异步方式 (Light Agent)
# ========================================
async def execute_tools(tool_calls):
    tasks = [execute_tool(tc) for tc in tool_calls]
    results = await asyncio.gather(*tasks)  # 并发
    return results

# 耗时: max(所有工具时间)
```

**实际场景**:
```python
# 3 个搜索任务,每个 2 秒

# 同步: 2 + 2 + 2 = 6 秒
# 异步: max(2, 2, 2) = 2 秒

# 加速: 3倍!
```

### 7.3 为什么使用注册机制?

**传统方式**:
```python
# 需要手动导入
from agents.general_agent import GeneralAgent
from agents.research_agent import ResearchAgent

agent = GeneralAgent(...)
```

**Light Agent 方式**:
```python
# 自动注册
@AGENT.register_module(name="general_agent")
class GeneralAgent(BaseAgent):
    pass

# 使用
agent_cls = AGENT.get("general_agent")
agent = agent_cls(...)

# 或者从配置构建
config = {"type": "general_agent", "max_steps": 10, ...}
agent = AGENT.build(config)
```

**优势**:
- ✅ 解耦: 不需要直接导入
- ✅ 配置驱动: 可以从 YAML 配置构建
- ✅ 插件化: 容易添加新 Agent/Tool

### 7.4 为什么使用 Pydantic?

**Pydantic** 提供:
- ✅ 类型验证 (自动检查数据类型)
- ✅ 数据转换 (自动转换兼容类型)
- ✅ 序列化 (to_dict, model_dump)
- ✅ IDE 支持 (自动补全、类型提示)

**示例**:
```python
class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str | None
    tool_calls: list[ToolCall] | None

# 创建消息
msg = ChatMessage(role="user", content="Hello")  # ✓

# 类型错误会被捕获
msg = ChatMessage(role="invalid", content="Hello")  # ✗ 报错!

# 自动转换
msg = ChatMessage(role="user", content=123)  # 自动转为 "123"
```

---

## 8. 使用示例

### 8.1 使用 GeneralAgent

```python
import asyncio
from light_agent.agents.general_agent import GeneralAgent
from light_agent.models.openai import OpenAIModel
from light_agent.tools.calculator import CalculatorTool
from light_agent.tools.tavily_search import TavilySearchTool
from light_agent.tools.final_answer import FinalAnswerTool

async def main():
    # 1. 初始化模型
    model = OpenAIModel(
        model_id="gpt-4o-mini",
        api_key="your-key",
        base_url="https://api.openai.com/v1",
    )

    # 2. 初始化工具
    tools = [
        CalculatorTool(),
        TavilySearchTool(api_key="your-tavily-key"),
        FinalAnswerTool(),
    ]

    # 3. 创建 Agent (自动加载 prompts/general_agent.yaml)
    agent = GeneralAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbose=True,
    )

    # 4. 运行任务
    result = await agent.run("What is 123 * 456?")
    print(f"Result: {result}")

asyncio.run(main())
```

### 8.2 使用 DeepResearchAgent

```python
import asyncio
from light_agent.agents.deep_research_agent import DeepResearchAgent
from light_agent.models.openai import OpenAIModel
from light_agent.tools.tavily_search import TavilySearchTool
from light_agent.tools.final_answer import FinalAnswerTool

async def main():
    # 1. 初始化模型
    model = OpenAIModel(
        model_id="gpt-4o-mini",
        api_key="your-key",
    )

    # 2. 初始化工具 (研究 Agent 主要用搜索)
    tools = [
        TavilySearchTool(api_key="your-tavily-key"),
        FinalAnswerTool(),
    ]

    # 3. 创建研究 Agent (自动加载 prompts/deep_research_agent.yaml)
    agent = DeepResearchAgent(
        tools=tools,
        model=model,
        max_steps=15,  # 研究任务需要更多步骤
        verbose=True,
    )

    # 4. 运行研究任务
    result = await agent.run("What are the latest developments in quantum computing?")
    print(f"Research Result:\n{result}")

asyncio.run(main())
```

### 8.3 创建自定义 Agent

**步骤 1**: 创建 Prompt 文件

```yaml
# prompts/code_agent.yaml
system_prompt: |
  You are a coding assistant who helps with programming tasks.

  Available tools:
  {{ tool_descriptions }}

  Guidelines:
  - Write clean, well-documented code
  - Explain your approach
  - Test the code if possible
  - Use best practices

  When writing code, call the python_interpreter tool to test it.
  When done, call final_answer with the code and explanation.

task_prompt: |
  Coding Task: {{ task }}

  Please provide working code with explanations.
```

**步骤 2**: 创建 Agent 类

```python
# light_agent/agents/code_agent.py
import yaml
from pathlib import Path
from light_agent.core.base_agent import BaseAgent
from light_agent.core.registry import AGENT

@AGENT.register_module(name="code_agent")
class CodeAgent(BaseAgent):
    """代码助手 Agent"""

    def __init__(
        self,
        tools,
        model,
        prompt_path="prompts/code_agent.yaml",
        max_steps=10,
        verbose=True,
    ):
        # 加载 prompts
        with open(Path(prompt_path), "r", encoding="utf-8") as f:
            prompts = yaml.safe_load(f)

        # 初始化 BaseAgent
        super().__init__(
            tools=tools,
            model=model,
            system_prompt=prompts["system_prompt"],
            task_prompt=prompts["task_prompt"],
            max_steps=max_steps,
            name="code_agent",
            verbose=verbose,
        )

# 就这样! 15 行代码完成!
```

**步骤 3**: 使用

```python
from light_agent.agents.code_agent import CodeAgent

agent = CodeAgent(
    tools=[PythonInterpreterTool(), FinalAnswerTool()],
    model=model,
)

result = await agent.run("Write a function to calculate fibonacci numbers")
```

---

## 9. 总结

### 9.1 核心创新

1. **配置驱动**
   - Agent 行为由 Prompts 定义
   - 不需要写代码实现逻辑
   - 修改行为只需编辑 YAML

2. **ReAct 复用**
   - BaseAgent 实现一次
   - 所有 Agent 继承使用
   - 修复 bug 只需改一处

3. **真异步并发**
   - asyncio.gather 并发执行工具
   - 性能提升 3-5 倍
   - 更好的资源利用

4. **极简代码**
   - 新 Agent: ~15-40 行
   - 新 Tool: ~30-80 行
   - 易于维护和扩展

### 9.2 代码统计

```
核心框架:
├─ BaseAgent:     ~250 行 (写一次,永久复用)
├─ Tool 基类:      ~50 行
├─ Message:        ~40 行
├─ Registry:       ~50 行
└─ Model 接口:     ~30 行

每个 Agent:       ~40 行 (只加载 prompts)
每个 Tool:        ~30-80 行
每个 Prompt:      ~30-40 行 (YAML)
```

### 9.3 与其他框架对比

| 框架 | 新 Agent 代码量 | 行为定义方式 | 并发方式 | 学习曲线 |
|-----|---------------|------------|---------|---------|
| **smolagents** | ~200-300 行 | 硬编码 | ThreadPoolExecutor | 中等 |
| **Skywork** | ~30-50 行 | YAML 配置 | async/await | 中等 |
| **Light Agent** | **~15-40 行** | **YAML 配置** | **async/await** | **低** |

### 9.4 适用场景

**✅ 适合使用 Light Agent**:
- 快速原型开发
- 学习 Agent 框架
- 简单到中等复杂度任务
- 需要高度定制化
- 资源受限环境

**🔮 未来扩展**:
- 多层递归搜索 (类似 Skywork)
- Planning Agent (分层协调)
- Memory 管理 (上下文压缩)
- 更多工具 (浏览器、文件、Python 解释器)
- Multi-Agent 协作

---

## 10. 附录: 文件结构

```
light_agent/
├── light_agent/                # 核心框架
│   ├── core/                   # 核心模块
│   │   ├── base_agent.py       # BaseAgent (ReAct 循环) - 250 行
│   │   ├── tool.py             # AsyncTool 基类 - 50 行
│   │   ├── message.py          # ChatMessage, ToolCall - 40 行
│   │   └── registry.py         # AGENT/TOOL 注册 - 50 行
│   ├── agents/                 # Agent 实现
│   │   ├── general_agent.py    # GeneralAgent - 40 行
│   │   └── deep_research_agent.py  # DeepResearchAgent - 40 行
│   ├── tools/                  # Tool 实现
│   │   ├── final_answer.py     # FinalAnswerTool - 30 行
│   │   ├── tavily_search.py    # TavilySearchTool - 80 行
│   │   └── calculator.py       # CalculatorTool - 30 行
│   └── models/                 # Model 实现
│       ├── base.py             # BaseModel 接口 - 30 行
│       └── openai.py           # OpenAIModel - 80 行
├── prompts/                    # Prompts 配置
│   ├── general_agent.yaml      # GeneralAgent prompts - 30 行
│   └── deep_research_agent.yaml  # DeepResearchAgent prompts - 40 行
├── examples/                   # 示例
│   ├── run_general_agent.py    # GeneralAgent 示例
│   └── run_deep_research.py    # DeepResearchAgent 示例
├── README.md                   # 使用文档
├── DESIGN.md                   # 设计文档 (英文)
├── DESIGN_CN.md                # 设计文档 (中文) - 本文件
└── pyproject.toml              # 项目配置
```

---

**文档版本**: 1.0
**创建日期**: 2025-11-12
**语言**: 中文
**作者**: Claude Code
