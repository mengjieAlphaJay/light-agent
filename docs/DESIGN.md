# Light Agent Framework - Design Document

## Overview

Light Agent Framework is a minimal, configuration-driven agent framework that makes creating new agents incredibly simple. Inspired by Skywork's DeepResearchAgent design philosophy, the core principle is:

**New agents should require minimal code - just prompts + tools!**

## Design Principles

### 1. Configuration Over Code

Instead of writing 200+ lines of custom agent logic, you write:
- 1 YAML file with prompts (~30 lines)
- 1 Python file to load prompts (~15 lines)

The `BaseAgent` handles all ReAct logic generically.

### 2. Tool Injection

Tools are passed as parameters, not hardcoded:

```python
# Bad (hardcoded)
class MyAgent:
    def __init__(self):
        self.tools = [SpecificTool1(), SpecificTool2()]

# Good (injected)
class MyAgent(BaseAgent):
    def __init__(self, tools, model, ...):
        super().__init__(tools=tools, model=model, ...)
```

### 3. Async-Native

Everything is async by default:
- Tool execution: `async def forward()`
- Agent execution: `async def run()`
- Concurrent tool calls: `asyncio.gather()`

### 4. Type-Safe with Pydantic

All data structures are Pydantic models:
- `ChatMessage`: Validated message format
- `ToolCall`: Validated tool call format
- `ToolResult`: Validated result format

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      User Application                        │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                    Agent Layer                               │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐│
│  │ GeneralAgent   │  │DeepResearchAgent│  │  Your Agent   ││
│  │ (YAML prompts) │  │  (YAML prompts) │  │(YAML prompts) ││
│  └────────┬───────┘  └────────┬───────┘  └────────┬───────┘│
│           └──────────────┬─────────────────────────┘        │
│                          ▼                                   │
│              ┌───────────────────────┐                       │
│              │     BaseAgent         │                       │
│              │  (ReAct Loop Logic)   │                       │
│              └───────────┬───────────┘                       │
└──────────────────────────┼──────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  Tool Layer  │  │ Model Layer  │  │  Core Types  │
│              │  │              │  │              │
│ - Tavily     │  │ - OpenAI     │  │ - Message    │
│ - Calculator │  │ - DeepSeek   │  │ - ToolCall   │
│ - Final      │  │ - Custom     │  │ - ToolResult │
│   Answer     │  │              │  │              │
└──────────────┘  └──────────────┘  └──────────────┘
```

## Core Components

### 1. BaseAgent (Generic ReAct Loop)

**Location**: `light_agent/core/base_agent.py`

**Responsibilities**:
- Implement generic ReAct loop (Think-Act-Observe)
- Manage conversation history
- Execute tool calls concurrently
- Handle errors gracefully

**Key Methods**:

```python
class BaseAgent:
    async def run(self, task: str) -> str:
        """Main entry point - runs ReAct loop until final answer"""

    async def _think(self) -> ChatMessage:
        """Think step: Call LLM to decide next action"""

    async def _act(self, tool_calls) -> list[ToolResult]:
        """Act step: Execute tools concurrently"""

    async def _observe(self, assistant_msg, tool_results):
        """Observe step: Add results to conversation"""
```

**ReAct Loop Flow**:

```
User Task
    ↓
Initialize: system_prompt + task_prompt → messages
    ↓
    ┌─────────────────────────────────────┐
    │         ReAct Loop                  │
    │                                     │
    │  Step N (until max_steps):          │
    │                                     │
    │  1. Think: LLM(messages) → response │
    │     ├─ Has tool_calls?              │
    │     │  ├─ Yes → continue            │
    │     │  └─ No → return final answer  │
    │     │                                │
    │  2. Act: Execute tool_calls         │
    │     └─ Concurrent: asyncio.gather() │
    │                                     │
    │  3. Observe: Add to messages        │
    │     ├─ assistant message            │
    │     └─ tool result messages         │
    │                                     │
    │  Loop back to Step N+1              │
    └─────────────────────────────────────┘
    ↓
Final Answer
```

### 2. Agents (Just Load Prompts!)

**GeneralAgent** (`~40 lines`):

```python
@AGENT.register_module(name="general_agent")
class GeneralAgent(BaseAgent):
    def __init__(self, tools, model, prompt_path="prompts/general_agent.yaml", **kwargs):
        # Load prompts
        with open(prompt_path) as f:
            prompts = yaml.safe_load(f)

        # Pass to base
        super().__init__(
            tools=tools,
            model=model,
            system_prompt=prompts["system_prompt"],
            task_prompt=prompts["task_prompt"],
            **kwargs
        )
```

**DeepResearchAgent** (`~40 lines`, same structure):

```python
@AGENT.register_module(name="deep_research_agent")
class DeepResearchAgent(BaseAgent):
    def __init__(self, tools, model, prompt_path="prompts/deep_research_agent.yaml", **kwargs):
        # Identical to GeneralAgent - just different prompts!
        with open(prompt_path) as f:
            prompts = yaml.safe_load(f)

        super().__init__(
            tools=tools,
            model=model,
            system_prompt=prompts["system_prompt"],
            task_prompt=prompts["task_prompt"],
            max_steps=15,  # More steps for research
            **kwargs
        )
```

**Key Insight**: The ONLY difference between agents is their prompts!

### 3. Tools (Simple Interface)

**Base Class**:

```python
class AsyncTool(BaseModel):
    name: str
    description: str
    parameters: dict  # JSON schema

    @abstractmethod
    async def forward(self, **kwargs) -> ToolResult:
        """Implement tool logic here"""
        pass
```

**Example Tool**:

```python
@TOOL.register_module(name="calculator")
class CalculatorTool(AsyncTool):
    name: str = "calculator"
    description: str = "Evaluate math expressions"
    parameters: dict = {
        "type": "object",
        "properties": {
            "expression": {"type": "string", "description": "Math expression"}
        },
        "required": ["expression"]
    }

    async def forward(self, expression: str) -> ToolResult:
        try:
            result = eval(expression)
            return ToolResult(output=f"{expression} = {result}")
        except Exception as e:
            return ToolResult(output=None, error=str(e))
```

### 4. Models (LLM Interface)

**Base Interface**:

```python
class BaseModel(ABC):
    @abstractmethod
    async def generate(
        self,
        messages: list[ChatMessage],
        tools: list[AsyncTool] | None = None,
        **kwargs
    ) -> ChatMessage:
        """Call LLM and return response"""
        pass
```

**OpenAI Implementation**:

```python
@MODEL.register_module(name="openai")
class OpenAIModel(BaseModel):
    def __init__(self, model_id, api_key, base_url, ...):
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def generate(self, messages, tools=None, **kwargs):
        # Convert to OpenAI format
        openai_messages = [msg.to_dict() for msg in messages]
        openai_tools = [tool.to_dict() for tool in tools] if tools else None

        # Call API
        response = await self.client.chat.completions.create(
            model=self.model_id,
            messages=openai_messages,
            tools=openai_tools,
            ...
        )

        # Convert response to ChatMessage
        return ChatMessage(...)
```

### 5. Prompts (Agent Behavior Definition)

**Structure** (`prompts/agent_name.yaml`):

```yaml
system_prompt: |
  You are a [role].

  Available tools:
  {{ tool_descriptions }}  # Auto-injected by BaseAgent

  [How to use tools]
  [Rules and guidelines]
  [Examples]

task_prompt: |
  {{ task }}  # User's task, injected at runtime

  [Task-specific instructions]
```

**Key Variables**:
- `{{ tool_descriptions }}`: Auto-generated from tools
- `{{ task }}`: User's input task

**Template Engine**: Jinja2

## Code Size Comparison

### Creating a New Agent

| Framework | Code Lines | Files |
|-----------|-----------|-------|
| **smolagents** | ~200-300 | 1 Python file |
| **Skywork** | ~30-50 | 1 Python + 1 YAML |
| **Light Agent** | ~15-40 | 1 Python + 1 YAML |

### Light Agent Breakdown:

```python
# my_agent.py (~15 lines)
import yaml
from light_agent.core.base_agent import BaseAgent
from light_agent.core.registry import AGENT

@AGENT.register_module(name="my_agent")
class MyAgent(BaseAgent):
    def __init__(self, tools, model, prompt_path="prompts/my_agent.yaml", **kwargs):
        with open(prompt_path) as f:
            prompts = yaml.safe_load(f)
        super().__init__(
            tools=tools,
            model=model,
            system_prompt=prompts["system_prompt"],
            task_prompt=prompts["task_prompt"],
            **kwargs
        )
```

```yaml
# prompts/my_agent.yaml (~30 lines)
system_prompt: |
  You are a helpful assistant.
  # ... (instructions)

task_prompt: |
  {{ task }}
  # ... (task instructions)
```

**Total: ~45 lines for a fully functional agent!**

## Execution Flow Example

### Task: "What is 2 + 2?"

```
1. User calls: agent.run("What is 2 + 2?")

2. BaseAgent.run():
   - Initialize messages:
     [
       {role: "system", content: "You are an assistant..."},
       {role: "user", content: "What is 2 + 2?"}
     ]

3. Step 1:
   - _think(): LLM decides to call calculator
     → ChatMessage(tool_calls=[{name: "calculator", args: {expression: "2+2"}}])

   - _act(): Execute calculator tool
     → [ToolResult(output="2+2 = 4")]

   - _observe(): Add to messages
     [
       ...,
       {role: "assistant", tool_calls: [...]},
       {role: "tool", content: "2+2 = 4", tool_call_id: "..."}
     ]

4. Step 2:
   - _think(): LLM has answer, calls final_answer
     → ChatMessage(tool_calls=[{name: "final_answer", args: {answer: "4"}}])

   - _act(): Execute final_answer
     → [ToolResult(output="4")]

   - Check: No more tool_calls → return "4"

5. Return: "4"
```

## Concurrent Tool Execution

When LLM calls multiple tools:

```python
# Sequential (bad)
for tool_call in tool_calls:
    result = await execute_tool(tool_call)
    results.append(result)
# Total time: sum of all tool times

# Concurrent (good - Light Agent does this)
tasks = [execute_tool(tc) for tc in tool_calls]
results = await asyncio.gather(*tasks)
# Total time: max of all tool times
```

**Performance**: 3x faster for 3 independent tools!

## Extension Points

### 1. Adding a New Agent

1. Create `prompts/my_agent.yaml`
2. Create `light_agent/agents/my_agent.py` (~15 lines)
3. Done!

### 2. Adding a New Tool

1. Subclass `AsyncTool`
2. Define `name`, `description`, `parameters`
3. Implement `async def forward()`
4. Register with `@TOOL.register_module()`

### 3. Adding a New Model

1. Subclass `BaseModel`
2. Implement `async def generate()`
3. Register with `@MODEL.register_module()`

### 4. Custom ReAct Logic

If you need custom ReAct logic (rare), override methods in BaseAgent:

```python
class CustomAgent(BaseAgent):
    async def _think(self):
        # Custom thinking logic
        pass

    async def _act(self, tool_calls):
        # Custom action logic
        pass
```

## Comparison with Existing Frameworks

### vs smolagents

| Aspect | smolagents | Light Agent |
|--------|-----------|-------------|
| **Agent Code** | ~200-300 lines | ~15-40 lines |
| **Behavior Definition** | Hardcoded | YAML prompts |
| **Concurrency** | ThreadPoolExecutor | async/await |
| **Tool Injection** | Hardcoded | Parameter |
| **Extensibility** | Subclass + override | YAML + minimal code |

### vs Skywork DeepResearchAgent

| Aspect | Skywork | Light Agent |
|--------|---------|-------------|
| **Philosophy** | Config-driven ✅ | Config-driven ✅ |
| **Agent Code** | ~30-50 lines | ~15-40 lines |
| **Base Complexity** | Medium | Minimal |
| **Dependencies** | Many (mmengine, etc.) | Few (openai, pydantic) |
| **Learning Curve** | Medium | Low |

## File Structure

```
light_agent/
├── light_agent/
│   ├── __init__.py           # Main exports
│   ├── core/
│   │   ├── __init__.py
│   │   ├── base_agent.py     # BaseAgent (ReAct loop) - 250 lines
│   │   ├── tool.py           # AsyncTool base class - 50 lines
│   │   ├── message.py        # ChatMessage, ToolCall - 40 lines
│   │   └── registry.py       # AGENT/TOOL registries - 50 lines
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── general_agent.py  # GeneralAgent - 40 lines
│   │   └── deep_research_agent.py  # DeepResearchAgent - 40 lines
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── final_answer.py   # FinalAnswerTool - 30 lines
│   │   ├── tavily_search.py  # TavilySearchTool - 80 lines
│   │   └── calculator.py     # CalculatorTool - 30 lines
│   └── models/
│       ├── __init__.py
│       ├── base.py           # BaseModel interface - 30 lines
│       └── openai.py         # OpenAIModel - 80 lines
├── prompts/
│   ├── general_agent.yaml    # General agent prompts - 30 lines
│   └── deep_research_agent.yaml  # Research agent prompts - 40 lines
├── examples/
│   ├── run_general_agent.py  # Example: general agent - 100 lines
│   └── run_deep_research.py  # Example: research agent - 100 lines
├── pyproject.toml
├── README.md
└── DESIGN.md (this file)
```

**Total Core Code**: ~600 lines
**Agent Code**: ~40 lines each (minimal!)

## Future Enhancements

### Phase 1 (Current) ✅
- [x] BaseAgent with ReAct loop
- [x] GeneralAgent (YAML-driven)
- [x] DeepResearchAgent (YAML-driven)
- [x] Basic tools (Tavily, Calculator, FinalAnswer)
- [x] OpenAI model support

### Phase 2 (Next)
- [ ] Advanced Deep Research (multi-level like Skywork)
- [ ] Planning Agent (hierarchical)
- [ ] Memory management (context compression)
- [ ] Streaming support (yield partial results)
- [ ] More tools (browser, file reader, Python interpreter)

### Phase 3 (Future)
- [ ] Multi-agent collaboration
- [ ] Agent as tool (managed agents)
- [ ] Visualization (agent execution graph)
- [ ] Benchmarking (GAIA, etc.)

## Summary

Light Agent Framework achieves its goal:

**New agents require minimal code (~15-40 lines) - just prompts + tools!**

Key innovations:
1. **Configuration-driven**: Prompts define behavior, not code
2. **Minimal code**: BaseAgent does all the work
3. **True async**: Real concurrency with asyncio
4. **Type-safe**: Pydantic models everywhere
5. **Extensible**: Easy to add agents, tools, models

The result: A lightweight, elegant framework for building AI agents.
