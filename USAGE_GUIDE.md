# Light Agent 使用指南 - 从零开始

> **目标读者**：想要使用或扩展 Light Agent 框架的初学者和开发者

---

## 📚 目录

1. [快速开始](#快速开始)
2. [两种使用方式](#两种使用方式)
3. [基础使用示例](#基础使用示例)
4. [常见问题](#常见问题)
5. [下一步](#下一步)

---

## 🚀 快速开始

### 前置要求

- Python 3.10 或更高版本
- 熟悉基本的 Python 编程
- 了解异步编程（async/await）基础

### 安装方式

根据你的使用场景选择：

#### 方式 1: 本地开发（推荐）

如果你需要**修改框架代码**或**深度定制**：

```bash
# 克隆或下载 light_agent 项目
cd /path/to/light_agent

# 使用 editable install
uv pip install -e .
# 或使用 pip
pip install -e .
```

**优势**：
- ✅ 修改源码立即生效，无需重新安装
- ✅ 方便调试和开发
- ✅ 适合框架贡献者

#### 方式 2: 直接安装（生产环境）

如果你只是**使用框架**，不需要修改：

```bash
# 从 Git 仓库安装（未来支持）
pip install git+https://github.com/your-org/light-agent.git

# 或从 PyPI 安装（计划中）
pip install light-agent
```

**优势**：
- ✅ 简单快速
- ✅ 不污染项目目录
- ✅ 适合最终用户

---

## 🎯 两种使用方式

### 使用方式对比

| 特性 | Editable Install (`-e`) | 标准Install |
|------|------------------------|-------------|
| **修改框架代码** | ✅ 改完即生效 | ❌ 需重新安装 |
| **导入方式** | `from light_agent import ...` | `from light_agent import ...` |
| **适用场景** | 框架开发、深度定制 | 普通使用、生产部署 |
| **安装命令** | `pip install -e .` | `pip install light-agent` |

**推荐选择**：
- 🔧 **你是框架开发者** → 使用 Editable Install
- 📦 **你只使用框架** → 使用标准 Install
- 🎓 **你在学习/实验** → 使用 Editable Install（方便修改）

---

## 💡 基础使用示例

### 示例 1: Hello World Agent

创建一个最简单的 Agent：

```python
import asyncio
from light_agent import BaseAgent, TOOL
from light_agent.models import OpenAIModel
from light_agent.tools import FinalAnswerTool

async def main():
    # 1. 创建模型
    model = OpenAIModel(
        model_id="gpt-4o-mini",
        api_key="your-api-key",  # 或从环境变量读取
    )

    # 2. 创建 Agent
    agent = BaseAgent(
        mode="react",  # ReAct 推理模式
        model=model,
        tools=[FinalAnswerTool()],  # 内置工具
        system_prompt="You are a helpful assistant.",
        max_steps=5
    )

    # 3. 运行任务
    result = await agent.run("What is 2 + 2?")
    print(result)

if __name__ == "__main__":
    asyncio.run(main())
```

**输出**：
```
The answer is 4.
```

---

### 示例 2: 自定义工具

创建一个简单的计算器工具：

```python
from light_agent import TOOL, AsyncTool, ToolResult

# 方式 1: 使用装饰器注册函数
@TOOL.register_function(
    description="Perform basic arithmetic operations",
    parameters={
        "type": "object",
        "properties": {
            "operation": {"type": "string", "enum": ["add", "subtract", "multiply", "divide"]},
            "a": {"type": "number"},
            "b": {"type": "number"}
        },
        "required": ["operation", "a", "b"]
    }
)
async def calculator(operation: str, a: float, b: float) -> float:
    """简单计算器"""
    if operation == "add":
        return a + b
    elif operation == "subtract":
        return a - b
    elif operation == "multiply":
        return a * b
    elif operation == "divide":
        return a / b if b != 0 else float('inf')

# 方式 2: 使用类（推荐，更灵活）
class CalculatorTool(AsyncTool):
    def __init__(self):
        super().__init__(
            name="calculator",
            description="Perform arithmetic operations",
            parameters={
                "type": "object",
                "properties": {
                    "operation": {"type": "string"},
                    "a": {"type": "number"},
                    "b": {"type": "number"}
                },
                "required": ["operation", "a", "b"]
            }
        )

    async def forward(self, operation: str, a: float, b: float) -> ToolResult:
        """执行计算"""
        operations = {
            "add": lambda: a + b,
            "subtract": lambda: a - b,
            "multiply": lambda: a * b,
            "divide": lambda: a / b if b != 0 else float('inf')
        }

        try:
            result = operations[operation]()
            return ToolResult(output=result, success=True)
        except Exception as e:
            return ToolResult(error=str(e), success=False)

# 使用工具
async def use_calculator():
    model = OpenAIModel(...)

    # 从注册表获取工具类
    CalculatorToolClass = TOOL.get("calculator")
    calc_tool = CalculatorToolClass()

    # 或直接使用类实例
    calc_tool = CalculatorTool()

    agent = BaseAgent(
        mode="react",
        model=model,
        tools=[calc_tool],
        system_prompt="You can do math calculations."
    )

    result = await agent.run("Calculate 15 * 7")
    print(result)  # 105
```

---

### 示例 3: 状态管理

使用状态管理跟踪任务进度：

```python
from light_agent.state import BaseState, BaseAgentState, BaseAnalysisState

# 1. 创建基础状态
state = BaseState()
state.update(
    status="running",
    progress=50,
    message="Processing data..."
)

# 保存状态
state.save("task_state.json")

# 2. 创建分析状态
analysis = BaseAnalysisState(
    analysis_type="topic_analysis",
    data_source="papers.json"
)

analysis.set_result(
    result={"topics": ["AI", "ML"], "counts": [100, 80]},
    summary="Found 2 main topics"
)

analysis.add_figure(
    fig_id="topic_dist",
    path="output/topic_distribution.html",
    caption="Topic Distribution"
)

# 3. 创建 Agent 状态（聚合多个分析）
agent_state = BaseAgentState(query="Analyze research trends")
agent_state.add_analysis(analysis)

# 获取分析结果
topic_result = agent_state.get_analysis("topic_analysis")
all_figures = agent_state.get_all_figures()
```

---

### 示例 4: YAML 驱动的 Agent

创建一个配置驱动的 Agent：

**prompts/research_agent.yaml**:
```yaml
system_prompt: |
  You are a research assistant.

  Available tools:
  {% for tool in tools %}
  - {{ tool.name }}: {{ tool.description }}
  {% endfor %}

  Guidelines:
  1. Use tools to gather information
  2. Provide evidence-based answers
  3. Cite your sources

task_prompt: |
  Research Question: {{ task }}

  Please answer using available tools.
```

**research_agent.py**:
```python
import yaml
from light_agent import BaseAgent, AGENT

@AGENT.register_module(name="research_assistant")
class ResearchAssistant(BaseAgent):
    def __init__(self, model, tools, **kwargs):
        # 加载 YAML prompts
        with open("prompts/research_agent.yaml") as f:
            prompts = yaml.safe_load(f)

        super().__init__(
            mode="react",
            model=model,
            tools=tools,
            system_prompt=prompts["system_prompt"],
            task_prompt=prompts["task_prompt"],
            max_steps=10,
            **kwargs
        )

# 使用
async def use_research_agent():
    from light_agent.models import OpenAIModel

    agent = ResearchAssistant(
        model=OpenAIModel(model_id="gpt-4", api_key="..."),
        tools=[search_tool, analyze_tool]
    )

    result = await agent.run("What are the latest trends in AI?")
    print(result)
```

---

## ❓ 常见问题

### Q1: 如何切换模型？

```python
# OpenAI
from light_agent.models import OpenAIModel

model = OpenAIModel(
    model_id="gpt-4o-mini",  # 或 "gpt-4", "gpt-3.5-turbo" 等
    api_key="your-key"
)

# DeepSeek（兼容 OpenAI API）
model = OpenAIModel(
    model_id="deepseek-chat",
    api_key="your-deepseek-key",
    base_url="https://api.deepseek.com"
)

# 其他兼容 OpenAI API 的模型
model = OpenAIModel(
    model_id="custom-model",
    api_key="your-key",
    base_url="https://your-api-endpoint.com"
)
```

### Q2: 如何调试 Agent？

```python
# 1. 启用详细日志
import logging
logging.basicConfig(level=logging.DEBUG)

# 2. 使用 verbose 参数
agent = BaseAgent(
    ...,
    verbose=True  # 打印详细执行信息
)

# 3. 查看消息历史
result = await agent.run("task")
print(agent.messages)  # 查看完整对话历史
```

### Q3: Agent 一直不停止怎么办？

```python
# 设置最大步数
agent = BaseAgent(
    ...,
    max_steps=5  # 限制最多 5 步推理
)

# 或在运行时设置超时
import asyncio

try:
    result = await asyncio.wait_for(
        agent.run("task"),
        timeout=30.0  # 30秒超时
    )
except asyncio.TimeoutError:
    print("Agent 执行超时")
```

### Q4: 如何并发执行多个 Agent？

```python
import asyncio

async def run_multiple_agents():
    agent1 = BaseAgent(...)
    agent2 = BaseAgent(...)

    # 并发执行
    results = await asyncio.gather(
        agent1.run("Task 1"),
        agent2.run("Task 2")
    )

    print("Results:", results)

asyncio.run(run_multiple_agents())
```

### Q5: Editable Install 后修改代码不生效？

```bash
# 清除 Python 缓存
find . -name "__pycache__" -type d -exec rm -rf {} +
find . -name "*.pyc" -delete

# 重启 Python 解释器
# 或重新导入模块
import importlib
importlib.reload(your_module)
```

---

## 📖 下一步

恭喜你掌握了 Light Agent 的基础使用！接下来可以：

1. **学习扩展开发** → 查看 [`EXTENSION_GUIDE.md`](./EXTENSION_GUIDE.md)
2. **查看完整示例** → 浏览 `examples/` 目录
3. **深入理解架构** → 阅读 [`VISION.md`](./VISION.md)
4. **参与开发** → 查看 [`docs/`](./docs/) 下的设计文档

---

## 📞 获取帮助

- **问题反馈**: 提交 Issue 到 GitHub
- **讨论交流**: 加入社区讨论
- **文档补充**: 欢迎贡献文档改进

Happy Building! 🎉
