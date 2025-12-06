# Light Agent Framework

> **A lightweight, configuration-driven agent framework for building powerful AI agents**
>
> **Philosophy**: New agents should require minimal code - just prompts + tools!

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## ✨ Why Light Agent?

**The Problem**: Building AI agents is either too complex (heavy frameworks) or too manual (from scratch).

**Our Solution**: A framework that's:
- 🎯 **Simple** - ~15 lines for a new agent + YAML prompts
- 🔄 **Flexible** - ReAct (dynamic) + Workflow (fixed) modes
- 🧩 **Composable** - Infinite nesting: Tools → Agents → Workflows
- ⚡ **Fast** - Async-first with automatic parallelization
- 📝 **Clean** - Separate prompts from code for rapid iteration

### Comparison

| Feature | Light Agent | LangChain | AutoGPT | From Scratch |
|---------|-------------|-----------|---------|--------------|
| **Code for New Agent** | ~15 lines | ~100 lines | ~200 lines | ~300 lines |
| **Learning Curve** | Low (3 concepts) | High (10+ concepts) | Medium | Low |
| **Flexibility** | High | Medium | Low | High |
| **Debugging** | Easy | Hard | Medium | Easy |
| **Performance** | High (async) | Medium | Medium | Depends |
| **Production Ready** | ✅ | ✅ | ❌ | Depends |

---

## 🚀 Quick Start

### Installation

```bash
# For development/learning (recommended)
cd /path/to/light_agent
pip install -e .

# Or from Git (coming soon)
pip install git+https://github.com/your-org/light-agent.git
```

### Hello World in 30 Seconds

```python
import asyncio
from light_agent import BaseAgent, TOOL
from light_agent.models import OpenAIModel

# 1. Define a tool
@TOOL.register_function(description="Add two numbers")
async def calculator(a: int, b: int) -> int:
    return a + b

# 2. Create agent
async def main():
    agent = BaseAgent(
        mode="react",
        model=OpenAIModel(model_id="gpt-4o-mini", api_key="your-key"),
        tools=[TOOL.get("calculator")()],
        system_prompt="You are a math assistant."
    )

    result = await agent.run("What is 123 + 456?")
    print(result)  # "The answer is 579"

asyncio.run(main())
```

**That's it!** No complex setup, no boilerplate.

---

## 📚 Core Concepts

### 1. Three Building Blocks

#### Tool - The Basic Unit

```python
from light_agent import AsyncTool, ToolResult

class WeatherTool(AsyncTool):
    def __init__(self, api_key: str):
        super().__init__(
            name="weather",
            description="Get current weather",
            parameters={
                "type": "object",
                "properties": {
                    "city": {"type": "string"}
                },
                "required": ["city"]
            }
        )
        self.api_key = api_key

    async def forward(self, city: str) -> ToolResult:
        # Your API logic here
        weather_data = {"temp": 22, "condition": "Sunny"}
        return ToolResult(output=weather_data, success=True)
```

**Quick registration** with decorators:

```python
@TOOL.register_function(description="Search the web")
async def search(query: str, limit: int = 5) -> list:
    # Search logic
    return results
```

#### Agent - The Brain

```python
# Option 1: Use BaseAgent directly (simple tasks)
agent = BaseAgent(
    mode="react",
    model=OpenAIModel(...),
    tools=[search_tool, calculator_tool],
    system_prompt="You are a helpful assistant.",
    max_steps=10
)

# Option 2: Create custom agent (complex tasks)
@AGENT.register_module(name="research_agent")
class ResearchAgent(BaseAgent):
    def __init__(self, model, tools, **kwargs):
        # Load prompts from YAML
        prompts = yaml.safe_load(open("prompts/research.yaml"))

        super().__init__(
            mode="react",
            model=model,
            tools=tools,
            system_prompt=prompts["system_prompt"],
            task_prompt=prompts["task_prompt"],
            **kwargs
        )
```

#### Workflow - The Orchestrator

```python
# Sequential execution
pipeline = Workflow(
    nodes=[fetch_data, clean_data, analyze, visualize],
    flow="sequential"
)

# Parallel execution
parallel_tasks = Workflow(
    nodes=[analyze_topics, analyze_citations, analyze_sentiment],
    flow="parallel"
)
```

---

### 2. Two Execution Modes

#### ReAct Mode (Dynamic Reasoning)

**When to use**: Exploratory tasks, complex problem-solving

```python
agent = BaseAgent(
    mode="react",  # Agent decides what to do
    tools=[search, analyze, plot],
    max_steps=10
)

# Agent thinks:
# Step 1: "I need data" → calls search_tool
# Step 2: "Now analyze" → calls analyze_tool
# Step 3: "Visualize results" → calls plot_tool
# Step 4: "Done!" → returns final answer
```

**Features**:
- ✅ Flexible - adapts to task complexity
- ✅ Powerful - can handle unexpected scenarios
- ❌ Unpredictable - may take different paths
- ❌ Slower - multiple LLM calls

#### Workflow Mode (Fixed Steps)

**When to use**: Structured tasks, production pipelines

```python
workflow = Workflow(
    nodes=[step1, step2, step3],
    flow="sequential"
)

# Always executes: step1 → step2 → step3
```

**Features**:
- ✅ Predictable - same steps every time
- ✅ Fast - no LLM reasoning overhead
- ✅ Reliable - easier to debug
- ❌ Rigid - can't adapt to changes

---

### 3. Infinite Nesting

**The Power**: Everything is callable, so you can compose freely!

#### Pattern 1: Agent → Tools

```python
agent = BaseAgent(tools=[search_tool, calc_tool])
```

#### Pattern 2: Agent → Agents (Task Decomposition)

```python
# Sub-agents
data_agent = BaseAgent(tools=[fetch, clean])
analysis_agent = BaseAgent(tools=[analyze, plot])

# Coordinator
coordinator = BaseAgent(
    tools=[
        data_agent,      # Agent as tool!
        analysis_agent   # Agent as tool!
    ],
    system_prompt="You coordinate complex tasks by delegating to specialists."
)
```

#### Pattern 3: Workflow → Mixed (Hybrid)

```python
# Combine fixed steps with dynamic reasoning
pipeline = Workflow([
    validate_input,    # Fixed tool
    research_agent,    # Dynamic agent (ReAct)
    format_output      # Fixed tool
])
```

#### Pattern 4: Full Nesting (Complex Systems)

```python
complete_system = Workflow([
    # Preprocessing (fixed)
    Workflow([extract_keywords, validate]),

    # Research (dynamic)
    BaseAgent(
        tools=[
            search_tool,
            # Even workflows as tools!
            Workflow([fetch_citations, build_network])
        ]
    ),

    # Postprocessing (parallel)
    Workflow([format_report, generate_viz], flow="parallel")
])
```

---

## 🎯 Complete Example: Research Assistant

Let's build a real-world agent step-by-step.

### Step 1: Define Tools

```python
from light_agent import TOOL
import aiohttp

@TOOL.register_function(description="Search academic papers")
async def search_papers(
    keywords: str,
    limit: int = 10
) -> dict:
    """Search for papers using keywords"""
    # Your search logic here
    return {"papers": [...], "total": 50}

@TOOL.register_function(description="Analyze paper topics")
async def analyze_topics(papers: list) -> dict:
    """Extract topics from papers"""
    # Topic modeling logic
    return {"topics": ["AI", "ML"], "distribution": {...}}
```

### Step 2: Create Prompt (YAML)

**`prompts/research_assistant.yaml`**:

```yaml
system_prompt: |
  You are an academic research assistant specializing in literature review.

  Available tools:
  {% for tool in tools %}
  - **{{ tool.name }}**: {{ tool.description }}
    Parameters: {{ tool.parameters }}
  {% endfor %}

  Guidelines:
  1. Search for relevant papers first
  2. Analyze the results
  3. Provide evidence-based conclusions
  4. Cite sources properly

  Response format:
  - Use markdown
  - Include citations [Author, Year]
  - Organize by themes

task_prompt: |
  Research Task: {{ task }}

  Please complete this research task step-by-step.
```

### Step 3: Implement Agent

```python
import yaml
from light_agent import BaseAgent, AGENT

@AGENT.register_module(name="research_assistant")
class ResearchAssistant(BaseAgent):
    def __init__(
        self,
        model,
        tools,
        prompt_path="prompts/research_assistant.yaml",
        **kwargs
    ):
        # Load prompts
        with open(prompt_path) as f:
            prompts = yaml.safe_load(f)

        # Initialize with ReAct mode
        super().__init__(
            mode="react",
            model=model,
            tools=tools,
            system_prompt=prompts["system_prompt"],
            task_prompt=prompts["task_prompt"],
            max_steps=10,
            **kwargs
        )
```

### Step 4: Use It

```python
import asyncio
from light_agent.models import OpenAIModel

async def main():
    # Create agent
    agent = ResearchAssistant(
        model=OpenAIModel(model_id="gpt-4", api_key="your-key"),
        tools=[
            TOOL.get("search_papers")(),
            TOOL.get("analyze_topics")()
        ]
    )

    # Run research task
    result = await agent.run(
        "What are the latest trends in AI safety research?"
    )

    print(result)

asyncio.run(main())
```

**Output**:
```markdown
# Research Analysis: AI Safety Trends

Based on analysis of 50 recent papers, the main trends are:

## 1. Alignment Research (35%)
- Focus on aligning AI with human values
- Key papers: [Smith, 2024], [Jones, 2024]

## 2. Interpretability (28%)
- Understanding AI decision-making
- Notable work: [Chen, 2024]

...
```

---

## 🧰 Built-in Features

### State Management

Track agent execution and persist results:

```python
from light_agent.state import BaseAgentState, BaseAnalysisState

# Create agent state
state = BaseAgentState(query="Research AI trends")

# Track analysis
analysis = BaseAnalysisState(
    analysis_type="topic_analysis",
    data_source="papers.json",
    result={"topics": ["AI Safety", "Alignment"]},
    summary="Found 2 main themes in 50 papers"
)
analysis.add_figure("topic_dist", "chart.html", "Topic Distribution")

state.add_analysis(analysis)
state.save("research_state.json")  # Persist to disk

# Later: retrieve results
loaded = BaseAgentState.load("research_state.json")
topics = loaded.get_analysis("topic_analysis")
figures = loaded.get_all_figures()
```

### Model Support

```python
from light_agent.models import OpenAIModel

# OpenAI
model = OpenAIModel(
    model_id="gpt-4o-mini",
    api_key="sk-...",
    temperature=0.7
)

# DeepSeek (OpenAI-compatible)
model = OpenAIModel(
    model_id="deepseek-chat",
    api_key="sk-...",
    base_url="https://api.deepseek.com"
)

# Any OpenAI-compatible API
model = OpenAIModel(
    model_id="custom-model",
    api_key="...",
    base_url="https://your-endpoint.com"
)
```

### Registry System

Organize and reuse components:

```python
from light_agent import AGENT, TOOL, MODEL

# Register components
@AGENT.register_module(name="my_agent")
class MyAgent(BaseAgent): ...

@TOOL.register_function(...)
async def my_tool(...): ...

# Retrieve and use
AgentClass = AGENT.get("my_agent")
ToolClass = TOOL.get("my_tool")

agent = AgentClass(...)
tool = ToolClass()
```

---

## 📖 Documentation

- **[VISION.md](./VISION.md)** - Framework philosophy, architecture deep-dive
- **[USAGE_GUIDE.md](./USAGE_GUIDE.md)** - Comprehensive user guide with examples
- **[EXTENSION_GUIDE.md](./EXTENSION_GUIDE.md)** - Developer guide for building extensions
- **[CHANGELOG.md](./CHANGELOG.md)** - Version history and migration guides

---

## 🏗️ Architecture

```
light_agent/
├── core/
│   ├── base_agent.py      # BaseAgent (ReAct loop + Workflow execution)
│   ├── tool.py            # AsyncTool base class
│   ├── message.py         # ChatMessage, ToolCall data structures
│   └── registry.py        # AGENT/TOOL/MODEL registry system
├── models/
│   ├── base.py            # BaseModel interface
│   └── openai.py          # OpenAI-compatible implementation
├── state/
│   └── base.py            # State management (BaseState, BaseAnalysisState, BaseAgentState)
├── tools/
│   ├── final_answer.py    # Built-in: Final answer tool
│   ├── tavily_search.py   # Built-in: Web search
│   └── calculator.py      # Built-in: Simple calculator
├── agents/                # Example agents
│   ├── general_agent/     # General purpose agent
│   ├── deep_search_v2/    # Deep search agent
│   └── deep_research_v3/  # Research agent
└── examples/              # Usage examples
```

---

## 🎓 Learn More

### Tutorials

1. **[Quick Start](./USAGE_GUIDE.md#quick-start)** - Get up and running in 5 minutes
2. **[Custom Tools](./USAGE_GUIDE.md#example-2-custom-tool)** - Build your first tool
3. **[YAML-Driven Agents](./USAGE_GUIDE.md#example-4-yaml-driven-agent)** - Separate prompts from code
4. **[State Management](./USAGE_GUIDE.md#example-3-state-management)** - Track long-running tasks

### Developer Guides

1. **[Tool Development](./EXTENSION_GUIDE.md#developing-custom-tools)** - 3 ways to build tools
2. **[Agent Development](./EXTENSION_GUIDE.md#developing-custom-agents)** - Create custom agents
3. **[Workflow Design](./EXTENSION_GUIDE.md#using-workflow-orchestration)** - 4 common patterns
4. **[Best Practices](./EXTENSION_GUIDE.md#best-practices)** - Production-ready tips

---

## 🤝 Contributing

We welcome contributions! Here's how to get started:

1. **Fork and clone** the repository
2. **Install in editable mode**: `pip install -e .`
3. **Make your changes**
4. **Test thoroughly**
5. **Submit a pull request**

See [EXTENSION_GUIDE.md](./EXTENSION_GUIDE.md) for development guidelines.

---

## 🐛 Troubleshooting

### Import errors after installation?

```bash
# Clear cache
find . -name "__pycache__" -type d -exec rm -rf {} +

# Reinstall
pip uninstall light-agent
pip install -e .
```

### Agent not stopping?

```python
# Limit reasoning steps
agent = BaseAgent(..., max_steps=5)

# Or set timeout
import asyncio
result = await asyncio.wait_for(agent.run("task"), timeout=30)
```

### Need to debug?

```python
# Enable verbose logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Or use verbose flag
agent = BaseAgent(..., verbose=True)
```

More Q&A in [USAGE_GUIDE.md](./USAGE_GUIDE.md#common-questions)

---

## 📊 Use Cases

Light Agent powers:

- **Research Assistants** - Literature review, trend analysis
- **Data Analysts** - Multi-step data processing pipelines
- **Content Creators** - Research → Write → Edit workflows
- **Customer Support** - Search → Analyze → Respond agents
- **DevOps Automation** - Monitoring → Diagnosis → Action

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 🙋 Support & Community

- **Issues**: [GitHub Issues](https://github.com/your-org/light-agent/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-org/light-agent/discussions)
- **Email**: your-email@example.com

---

## 🗺️ Roadmap

### v0.2.0 (Next Release)
- [ ] Publish to PyPI
- [ ] CI/CD pipeline
- [ ] Comprehensive test suite
- [ ] Performance benchmarks

### v0.3.0 (Future)
- [ ] Memory module (long-term memory)
- [ ] Human-in-the-loop support
- [ ] Multi-agent collaboration
- [ ] Plugin ecosystem

See [CHANGELOG.md](./CHANGELOG.md) for full version history.

---

**Happy Building!** 🎉

*Made with ❤️ for the AI community*
