# Light Agent 扩展开发指南

> **目标读者**：想要基于 Light Agent 开发自定义 Agent、Tool 或 Workflow 的开发者

---

## 📚 目录

1. [开发环境设置](#开发环境设置)
2. [开发自定义工具](#开发自定义工具)
3. [开发自定义 Agent](#开发自定义-agent)
4. [使用 Workflow 编排](#使用-workflow-编排)
5. [最佳实践](#最佳实践)
6. [发布你的扩展](#发布你的扩展)

---

## 🛠️ 开发环境设置

### 1. Editable Install

推荐使用 editable install，方便实时调试：

```bash
# 克隆项目
git clone <light-agent-repo>
cd light_agent

# Editable install
uv pip install -e .

# 或使用 pip
pip install -e .
```

### 2. 目录结构建议

```
your_project/
├── light_agent/              # Light Agent 源码（editable install）
├── my_agent_project/         # 你的项目
│   ├── agents/               # 自定义 Agent
│   │   ├── __init__.py
│   │   └── my_agent.py
│   ├── tools/                # 自定义 Tool
│   │   ├── __init__.py
│   │   └── my_tool.py
│   ├── prompts/              # Prompt 配置（YAML）
│   │   └── my_agent.yaml
│   ├── workflows/            # Workflow 定义
│   └── tests/                # 测试
├── .env                      # 环境变量（API keys）
└── README.md
```

### 3. 环境变量配置

创建 `.env` 文件：

```bash
# OpenAI
OPENAI_API_KEY=sk-...

# DeepSeek
DEEPSEEK_API_KEY=sk-...
DEEPSEEK_BASE_URL=https://api.deepseek.com

# 其他配置
LOG_LEVEL=INFO
```

---

## 🔧 开发自定义工具

### 方式 1: 函数注册（简单快速）

适用于简单的无状态工具：

```python
from light_agent import TOOL

@TOOL.register_function(
    description="Convert temperature between Celsius and Fahrenheit",
    parameters={
        "type": "object",
        "properties": {
            "value": {"type": "number", "description": "Temperature value"},
            "from_unit": {"type": "string", "enum": ["C", "F"]},
            "to_unit": {"type": "string", "enum": ["C", "F"]}
        },
        "required": ["value", "from_unit", "to_unit"]
    }
)
async def temperature_converter(value: float, from_unit: str, to_unit: str) -> dict:
    """
    温度转换工具

    Args:
        value: 温度值
        from_unit: 源单位 (C/F)
        to_unit: 目标单位 (C/F)

    Returns:
        转换后的温度信息
    """
    if from_unit == to_unit:
        return {"value": value, "unit": to_unit}

    if from_unit == "C" and to_unit == "F":
        result = value * 9/5 + 32
    else:  # F to C
        result = (value - 32) * 5/9

    return {
        "original": f"{value}°{from_unit}",
        "converted": f"{result:.2f}°{to_unit}",
        "value": result,
        "unit": to_unit
    }
```

**自动参数推断**：如果不提供 `parameters`，框架会自动从函数签名推断：

```python
@TOOL.register_function(description="Add two numbers")
async def add(a: int, b: int) -> int:
    """Simple addition"""
    return a + b

# 自动生成的 JSON Schema:
# {
#     "type": "object",
#     "properties": {
#         "a": {"type": "integer"},
#         "b": {"type": "integer"}
#     },
#     "required": ["a", "b"]
# }
```

---

### 方式 2: 类注册（推荐，更灵活）

适用于有状态、需要初始化的工具：

```python
from light_agent import AsyncTool, ToolResult, TOOL

class WeatherTool(AsyncTool):
    """天气查询工具"""

    def __init__(self, api_key: str):
        super().__init__(
            name="weather",
            description="Get current weather for a city",
            parameters={
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name"},
                    "country": {"type": "string", "description": "Country code (optional)"}
                },
                "required": ["city"]
            }
        )
        self.api_key = api_key  # 保存状态

    async def forward(self, city: str, country: str = "US") -> ToolResult:
        """
        执行工具逻辑

        Args:
            city: 城市名
            country: 国家代码

        Returns:
            ToolResult 包含结果或错误信息
        """
        try:
            # 这里是实际的 API 调用逻辑
            # 示例使用模拟数据
            weather_data = {
                "city": city,
                "country": country,
                "temperature": 22.5,
                "condition": "Sunny",
                "humidity": 65
            }

            return ToolResult(
                output=weather_data,
                success=True
            )

        except Exception as e:
            return ToolResult(
                error=f"Failed to get weather: {str(e)}",
                success=False
            )

# 使用工具
weather_tool = WeatherTool(api_key="your-api-key")
```

---

### 方式 3: 类方法注册（封装多个工具）

将相关工具组织在一个类中：

```python
from light_agent import TOOL
import aiohttp

class DataTools:
    """数据处理工具集"""

    def __init__(self, api_base_url: str):
        self.api_base_url = api_base_url

    @TOOL.register_function(
        description="Fetch data from API",
        parameters={
            "type": "object",
            "properties": {
                "endpoint": {"type": "string"},
                "params": {"type": "object"}
            },
            "required": ["endpoint"]
        }
    )
    async def fetch_data(self, endpoint: str, params: dict = None) -> dict:
        """从 API 获取数据"""
        url = f"{self.api_base_url}/{endpoint}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as response:
                return await response.json()

    @TOOL.register_function(description="Process and filter data")
    async def process_data(self, data: list, filter_key: str, filter_value: str) -> list:
        """处理和过滤数据"""
        return [item for item in data if item.get(filter_key) == filter_value]

# 使用
data_tools = DataTools(api_base_url="https://api.example.com")

# 获取工具（需要绑定实例）
FetchDataTool = TOOL.get("fetch_data")
fetch_tool = FetchDataTool(instance=data_tools)

ProcessDataTool = TOOL.get("process_data")
process_tool = ProcessDataTool(instance=data_tools)

# 在 Agent 中使用
agent = BaseAgent(
    mode="react",
    model=model,
    tools=[fetch_tool, process_tool]
)
```

---

## 🤖 开发自定义 Agent

### 基础 Agent（继承 BaseAgent）

```python
import yaml
from pathlib import Path
from light_agent import BaseAgent, AGENT

@AGENT.register_module(name="research_agent")
class ResearchAgent(BaseAgent):
    """
    研究助手 Agent

    功能：
    - 搜索学术论文
    - 分析研究趋势
    - 生成文献综述
    """

    def __init__(
        self,
        model,
        tools,
        prompt_path: str = "prompts/research_agent.yaml",
        output_dir: str = "outputs",
        **kwargs
    ):
        """
        初始化研究助手

        Args:
            model: LLM 模型实例
            tools: 工具列表
            prompt_path: Prompt 配置文件路径
            output_dir: 输出目录
            **kwargs: 传递给 BaseAgent 的其他参数
        """
        # 加载 Prompt 配置
        with open(prompt_path) as f:
            prompts = yaml.safe_load(f)

        # 初始化输出目录
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 调用父类初始化
        super().__init__(
            mode="react",  # 使用 ReAct 推理模式
            model=model,
            tools=tools,
            system_prompt=prompts["system_prompt"],
            task_prompt=prompts.get("task_prompt", "{{ task }}"),
            max_steps=kwargs.get("max_steps", 10),
            **kwargs
        )

    async def post_process(self, result: str) -> dict:
        """
        后处理结果（可选）

        Args:
            result: Agent 执行结果

        Returns:
            处理后的结果字典
        """
        # 保存结果到文件
        output_file = self.output_dir / f"result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        output_file.write_text(result)

        return {
            "result": result,
            "output_file": str(output_file),
            "timestamp": datetime.now().isoformat()
        }

    async def run(self, task: str, **kwargs) -> str:
        """
        运行 Agent（覆盖以添加后处理）

        Args:
            task: 任务描述
            **kwargs: 额外参数

        Returns:
            执行结果
        """
        # 调用父类 run 方法
        result = await super().run(task, **kwargs)

        # 后处理
        processed = await self.post_process(result)

        return processed["result"]
```

**对应的 Prompt 配置** (`prompts/research_agent.yaml`):

```yaml
system_prompt: |
  You are an academic research assistant specialized in literature review and trend analysis.

  Available tools:
  {% for tool in tools %}
  - **{{ tool.name }}**: {{ tool.description }}
  {% endfor %}

  Guidelines:
  1. Search for relevant academic papers
  2. Analyze research trends and patterns
  3. Synthesize findings into coherent summaries
  4. Cite sources properly
  5. Provide evidence-based conclusions

  Output format:
  - Use markdown formatting
  - Include citations [Author, Year]
  - Organize by themes or topics
  - Highlight key findings

task_prompt: |
  Research Task: {{ task }}

  Please complete this research task using the available tools.
  Provide a comprehensive analysis with proper citations.
```

---

### 使用自定义 Agent

```python
import asyncio
from light_agent.models import OpenAIModel
from my_agent_project.agents.research_agent import ResearchAgent
from my_agent_project.tools import SearchTool, AnalyzeTool

async def main():
    # 创建模型
    model = OpenAIModel(
        model_id="gpt-4",
        api_key="your-key"
    )

    # 创建工具
    tools = [
        SearchTool(api_key="search-api-key"),
        AnalyzeTool()
    ]

    # 创建 Agent
    agent = ResearchAgent(
        model=model,
        tools=tools,
        output_dir="research_outputs"
    )

    # 运行任务
    result = await agent.run(
        "What are the latest trends in AI safety research?"
    )

    print("Research completed!")
    print(result)

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 🔀 使用 Workflow 编排

### 场景 1: 顺序执行（数据处理管道）

```python
from light_agent import Workflow

# 定义工具
fetch_tool = DataFetchTool()
clean_tool = DataCleanTool()
analyze_tool = AnalyzeTool()
visualize_tool = VisualizeTool()

# 创建 Workflow
data_pipeline = Workflow(
    nodes=[fetch_tool, clean_tool, analyze_tool, visualize_tool],
    flow="sequential"  # 顺序执行
)

# 运行
result = await data_pipeline(task="Process research data")
```

### 场景 2: 并行执行（多路分析）

```python
# 定义分析工具
topic_analyzer = TopicAnalysisTool()
citation_analyzer = CitationAnalysisTool()
sentiment_analyzer = SentimentAnalysisTool()

# 并行执行多个分析
parallel_analysis = Workflow(
    nodes=[topic_analyzer, citation_analyzer, sentiment_analyzer],
    flow="parallel"  # 并行执行
)

# 所有分析同时进行
results = await parallel_analysis(data="papers.json")
```

### 场景 3: 混合模式（Workflow + Agent）

```python
# 1. 预处理 Workflow
preprocessing = Workflow(
    nodes=[validate_input, extract_keywords],
    flow="sequential"
)

# 2. 动态推理 Agent
research_agent = ResearchAgent(
    model=model,
    tools=[search_tool, analyze_tool]
)

# 3. 后处理 Workflow
postprocessing = Workflow(
    nodes=[format_report, generate_viz],
    flow="parallel"
)

# 4. 组合为完整流程
complete_pipeline = Workflow(
    nodes=[preprocessing, research_agent, postprocessing],
    flow="sequential"
)

# 一键执行
final_result = await complete_pipeline(task="Research topic X")
```

### 场景 4: Agent 嵌套 Agent

```python
# 子 Agent 1: 数据收集专家
data_collector = BaseAgent(
    mode="react",
    model=model,
    tools=[fetch_papers, search_web],
    system_prompt="You are a data collection specialist..."
)

# 子 Agent 2: 分析专家
analyst = BaseAgent(
    mode="react",
    model=model,
    tools=[analyze_topics, plot_trends],
    system_prompt="You are a data analyst..."
)

# 父 Agent: 协调者
coordinator = BaseAgent(
    mode="react",
    model=model,
    tools=[
        data_collector,  # Agent 作为 Tool 使用
        analyst,         # Agent 作为 Tool 使用
        final_answer_tool
    ],
    system_prompt="""
    You coordinate complex research tasks:
    1. Use data_collector to gather information
    2. Use analyst to analyze the data
    3. Synthesize findings
    """
)

# 一次调用，自动分解任务
result = await coordinator.run("Analyze AI safety research trends")
```

---

## ✨ 最佳实践

### 1. 工具设计原则

**单一职责**：
```python
# ✅ Good: 一个工具做一件事
class FetchPapersTool(AsyncTool):
    async def forward(self, keywords: str) -> ToolResult:
        """只负责获取论文"""
        ...

# ❌ Bad: 一个工具做太多事
class SuperTool(AsyncTool):
    async def forward(self, action: str, **kwargs) -> ToolResult:
        """又fetch又analyze又visualize"""
        if action == "fetch": ...
        elif action == "analyze": ...
        elif action == "visualize": ...
```

**清晰的参数和返回值**：
```python
# ✅ Good: 参数明确，返回结构化数据
async def fetch_papers(
    keywords: str,
    start_year: int,
    end_year: int,
    limit: int = 100
) -> dict:
    return {
        "total": 150,
        "papers": [...],
        "query": keywords
    }

# ❌ Bad: 参数模糊，返回值不确定
async def get_data(query: str, **kwargs) -> Any:
    ...
```

**完善的错误处理**：
```python
async def forward(self, **kwargs) -> ToolResult:
    try:
        result = await some_operation()
        return ToolResult(output=result, success=True)

    except SpecificError as e:
        # 具体错误，返回有用信息
        return ToolResult(
            error=f"Failed to process: {str(e)}",
            success=False
        )

    except Exception as e:
        # 未预期错误，记录日志
        logger.exception("Unexpected error in tool")
        return ToolResult(
            error="Internal tool error",
            success=False
        )
```

---

### 2. Agent 设计原则

**Prompt 外部化**：
```python
# ✅ Good: Prompt 放在 YAML 文件中
class MyAgent(BaseAgent):
    def __init__(self, model, tools, prompt_path="prompts/my_agent.yaml", **kwargs):
        with open(prompt_path) as f:
            prompts = yaml.safe_load(f)
        super().__init__(
            system_prompt=prompts["system_prompt"],
            ...
        )

# ❌ Bad: Prompt 硬编码在代码中
class MyAgent(BaseAgent):
    def __init__(self, model, tools, **kwargs):
        super().__init__(
            system_prompt="You are a helpful assistant...",  # 难以修改和迭代
            ...
        )
```

**使用状态管理**：
```python
from light_agent.state import BaseAgentState

class MyAgent(BaseAgent):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.state = BaseAgentState(query="")

    async def run(self, task: str) -> str:
        # 更新状态
        self.state.update(status="running", progress=0)

        try:
            result = await super().run(task)
            self.state.update(status="completed", progress=100)
            return result

        except Exception as e:
            self.state.update(
                status="failed",
                error=str(e)
            )
            raise
```

**模块化设计**：
```python
# 将大型 Agent 拆分为多个子 Agent
class ComplexAgent(BaseAgent):
    def __init__(self, model, **kwargs):
        # 子 Agent
        self.data_agent = DataAgent(model, tools=[...])
        self.analysis_agent = AnalysisAgent(model, tools=[...])
        self.report_agent = ReportAgent(model, tools=[...])

        super().__init__(
            model=model,
            tools=[
                self.data_agent,
                self.analysis_agent,
                self.report_agent
            ],
            **kwargs
        )
```

---

### 3. 性能优化

**异步并发**：
```python
# ✅ Good: 使用 asyncio.gather 并发执行
async def run_multiple_analyses(data):
    results = await asyncio.gather(
        topic_analysis(data),
        citation_analysis(data),
        sentiment_analysis(data)
    )
    return combine_results(results)

# ❌ Bad: 串行执行
async def run_multiple_analyses(data):
    result1 = await topic_analysis(data)
    result2 = await citation_analysis(data)
    result3 = await sentiment_analysis(data)
    return combine_results([result1, result2, result3])
```

**缓存重复调用**：
```python
from functools import lru_cache

class DataTool(AsyncTool):
    def __init__(self):
        super().__init__(...)
        self._cache = {}

    async def forward(self, query: str) -> ToolResult:
        # 检查缓存
        if query in self._cache:
            return self._cache[query]

        # 执行查询
        result = await expensive_operation(query)
        self._cache[query] = ToolResult(output=result)

        return self._cache[query]
```

---

## 📦 发布你的扩展

### 1. 组织为 Python 包

```
my_awesome_agent/
├── setup.py / pyproject.toml
├── README.md
├── my_awesome_agent/
│   ├── __init__.py
│   ├── agent.py
│   ├── tools.py
│   └── prompts/
│       └── agent_prompts.yaml
├── examples/
│   └── example_usage.py
└── tests/
    └── test_agent.py
```

**pyproject.toml**:
```toml
[project]
name = "my-awesome-agent"
version = "0.1.0"
description = "An awesome agent built with Light Agent"
dependencies = [
    "light-agent>=0.1.0",
    # 其他依赖
]
```

### 2. 编写文档

**README.md 模板**:
```markdown
# My Awesome Agent

基于 [Light Agent](https://github.com/xxx/light-agent) 构建的 XXX 助手。

## 安装

\`\`\`bash
pip install my-awesome-agent
\`\`\`

## 快速开始

\`\`\`python
from my_awesome_agent import AwesomeAgent

agent = AwesomeAgent.from_config()
result = await agent.run("Your task")
\`\`\`

## 功能特点

- Feature 1
- Feature 2

## 文档

详见 [docs/](./docs/)
```

### 3. 发布到 PyPI

```bash
# 构建
python -m build

# 上传到 PyPI
python -m twine upload dist/*
```

---

## 🎓 进阶话题

### 自定义模型接口

如果你想使用非 OpenAI 兼容的模型：

```python
from light_agent.models.base import BaseModel as BaseModelInterface
from light_agent.core.message import ChatMessage, ToolCall

class CustomModel(BaseModelInterface):
    """自定义模型接口"""

    async def generate(
        self,
        messages: list[ChatMessage],
        tools: list[AsyncTool] | None = None,
        **kwargs
    ) -> ChatMessage:
        """
        实现你的模型调用逻辑

        Args:
            messages: 对话历史
            tools: 可用工具列表
            **kwargs: 额外参数

        Returns:
            ChatMessage 包含模型响应
        """
        # 1. 转换 messages 为你的模型格式
        model_input = self._convert_messages(messages)

        # 2. 调用你的模型 API
        response = await self.client.generate(model_input)

        # 3. 转换响应为 ChatMessage
        return ChatMessage(
            role="assistant",
            content=response.text,
            tool_calls=self._parse_tool_calls(response)
        )
```

---

## 📞 获取帮助

- 查看 [完整示例](../examples/)
- 阅读 [VISION.md](./VISION.md) 了解设计理念
- 提交 Issue 到 GitHub
- 加入社区讨论

Happy Extending! 🚀
