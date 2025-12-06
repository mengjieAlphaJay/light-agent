# Light Agent Framework - Project Summary

## 🎯 项目目标

创建一个**轻量级、配置驱动**的 Agent 框架,核心理念是:

> **新 Agent 只需要最少的代码 (~15-40行) - 只需要 Prompts + Tools!**

灵感来源于 Skywork DeepResearchAgent 的优雅设计。

## ✅ 已完成内容

### 1. 核心框架 (`light_agent/core/`)

| 文件 | 行数 | 描述 |
|-----|------|------|
| `base_agent.py` | ~250 | BaseAgent - 通用 ReAct 循环实现 |
| `tool.py` | ~50 | AsyncTool 基类 |
| `message.py` | ~40 | ChatMessage, ToolCall 数据结构 |
| `registry.py` | ~50 | AGENT/TOOL 注册机制 |

**核心功能**:
- ✅ 完整的异步 ReAct 循环 (Think-Act-Observe)
- ✅ 并发工具执行 (asyncio.gather)
- ✅ Jinja2 模板渲染 (动态 prompts)
- ✅ 错误处理和日志

### 2. Agent 实现 (`light_agent/agents/`)

| Agent | 行数 | 描述 |
|-------|------|------|
| `general_agent.py` | ~40 | 通用 Agent (从 YAML 加载 prompts) |
| `deep_research_agent.py` | ~40 | 深度研究 Agent (从 YAML 加载 prompts) |

**关键特性**:
- ✅ 配置驱动 - 行为由 YAML prompts 定义
- ✅ 极简代码 - 只负责加载 prompts
- ✅ 易扩展 - 新 Agent 只需复制模板

### 3. Tools 实现 (`light_agent/tools/`)

| Tool | 行数 | 描述 |
|------|------|------|
| `final_answer.py` | ~30 | 最终答案工具 (必需) |
| `tavily_search.py` | ~80 | Tavily 网络搜索 |
| `calculator.py` | ~30 | 简单计算器 |

**特性**:
- ✅ 统一的异步接口
- ✅ Pydantic 验证
- ✅ 错误处理
- ✅ OpenAI Function Calling 兼容

### 4. Model 实现 (`light_agent/models/`)

| Model | 行数 | 描述 |
|-------|------|------|
| `base.py` | ~30 | BaseModel 接口 |
| `openai.py` | ~80 | OpenAI 兼容模型 (支持 DeepSeek 等) |

**支持的模型**:
- ✅ OpenAI (gpt-4o-mini, gpt-4o)
- ✅ DeepSeek (deepseek-chat)
- ✅ 任何 OpenAI 兼容 API

### 5. Prompts (`prompts/`)

| 文件 | 行数 | 描述 |
|-----|------|------|
| `general_agent.yaml` | ~30 | 通用 Agent prompts |
| `deep_research_agent.yaml` | ~40 | 研究 Agent prompts |

**特性**:
- ✅ Jinja2 模板语法
- ✅ 自动注入工具描述
- ✅ 清晰的示例和规则

### 6. 示例和文档

| 文件 | 描述 |
|-----|------|
| `README.md` | 完整的使用文档 |
| `DESIGN.md` | 详细的设计文档 |
| `examples/run_general_agent.py` | 通用 Agent 示例 |
| `examples/run_deep_research.py` | 研究 Agent 示例 |
| `pyproject.toml` | 项目配置 |
| `.env.example` | 环境变量模板 |

## 📊 代码统计

```
总核心代码:     ~600 行
单个 Agent:      ~40 行
单个 Tool:       ~30-80 行
单个 Prompt:     ~30-40 行 (YAML)
```

**对比其他框架**:

| 框架 | 新 Agent 代码量 | 配置方式 |
|-----|---------------|---------|
| smolagents | ~200-300 行 | 硬编码 |
| Skywork | ~30-50 行 | YAML |
| **Light Agent** | **~15-40 行** | **YAML** |

## 🚀 如何使用

### 安装

```bash
cd light_agent
pip install -e .

# 设置环境变量
cp .env.example .env
# 编辑 .env 填入 API keys
```

### 运行示例

```bash
# 通用 Agent
python examples/run_general_agent.py

# 深度研究 Agent
python examples/run_deep_research.py "What is quantum computing?"
```

### 创建新 Agent (3 步)

**步骤 1**: 创建 `prompts/my_agent.yaml`

```yaml
system_prompt: |
  You are a helpful assistant.
  Tools: {{ tool_descriptions }}

task_prompt: |
  {{ task }}
```

**步骤 2**: 创建 `light_agent/agents/my_agent.py`

```python
import yaml
from pathlib import Path
from light_agent.core.base_agent import BaseAgent
from light_agent.core.registry import AGENT

@AGENT.register_module(name="my_agent")
class MyAgent(BaseAgent):
    def __init__(self, tools, model, prompt_path="prompts/my_agent.yaml", **kwargs):
        with open(Path(prompt_path)) as f:
            prompts = yaml.safe_load(f)
        super().__init__(
            tools=tools,
            model=model,
            system_prompt=prompts["system_prompt"],
            task_prompt=prompts["task_prompt"],
            **kwargs
        )
```

**步骤 3**: 使用

```python
from light_agent.agents.my_agent import MyAgent
from light_agent.models.openai import OpenAIModel

model = OpenAIModel(model_id="gpt-4o-mini", api_key="...")
agent = MyAgent(tools=[...], model=model)
result = await agent.run("Your task")
```

**就这么简单! 🎉**

## 🎨 设计亮点

### 1. 配置驱动 (Configuration-Driven)

```
Agent 行为 = Prompts (YAML) + Tools (注入)
         ≠ 大量定制代码
```

### 2. 真异步 (True Async)

```python
# 并发执行 3 个工具
tasks = [tool1(), tool2(), tool3()]
results = await asyncio.gather(*tasks)
# 耗时 = max(工具时间), not sum(工具时间)
```

### 3. 类型安全 (Type-Safe)

```python
class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str | None
    tool_calls: list[ToolCall] | None
# Pydantic 自动验证
```

### 4. 解耦设计 (Decoupled)

```
BaseAgent (通用逻辑)
    ↓
GeneralAgent (加载 YAML)
    ↓
用户代码 (注入 tools + model)
```

## 📂 项目结构

```
light_agent/
├── light_agent/           # 核心框架
│   ├── core/             # 核心模块 (BaseAgent, Tool, Message, Registry)
│   ├── agents/           # Agent 实现 (General, DeepResearch)
│   ├── tools/            # Tool 实现 (Tavily, Calculator, FinalAnswer)
│   └── models/           # Model 实现 (OpenAI)
├── prompts/              # YAML prompts
├── examples/             # 使用示例
├── README.md             # 使用文档
├── DESIGN.md             # 设计文档
├── PROJECT_SUMMARY.md    # 本文件
└── pyproject.toml        # 项目配置
```

## 🔍 与 Skywork 对比

### 相同点 ✅

| 特性 | Skywork | Light Agent |
|-----|---------|-------------|
| 配置驱动 | ✅ | ✅ |
| 异步实现 | ✅ | ✅ |
| 注册机制 | ✅ | ✅ |
| 最小化代码 | ✅ | ✅ |

### 不同点

| 维度 | Skywork | Light Agent |
|-----|---------|-------------|
| **复杂度** | 中等 (完整框架) | 极简 (核心功能) |
| **依赖** | 多 (mmengine, etc.) | 少 (openai, pydantic) |
| **代码量** | ~30-50 行/Agent | ~15-40 行/Agent |
| **学习曲线** | 中等 | 低 |
| **定位** | 生产级框架 | 轻量级原型/学习 |

## 🎯 适用场景

### ✅ 适合使用 Light Agent

- 快速原型开发
- 学习 Agent 框架设计
- 简单到中等复杂度的 Agent 任务
- 需要高度定制化
- 资源受限环境

### ❌ 不适合使用 Light Agent (目前)

- 复杂的分层多 Agent 系统 (暂不支持)
- 需要高级 Memory 管理 (暂不支持)
- 生产级大规模部署 (需要更多功能)
- GAIA benchmark 级别任务 (需要更多工具和优化)

## 🗺️ Roadmap

### ✅ Phase 1 (已完成)

- [x] BaseAgent with ReAct loop
- [x] GeneralAgent (YAML-driven)
- [x] DeepResearchAgent (YAML-driven)
- [x] Basic tools (Tavily, Calculator, FinalAnswer)
- [x] OpenAI model support
- [x] Documentation (README, DESIGN)
- [x] Examples

### 🚧 Phase 2 (下一步)

- [ ] 高级 DeepResearch (多层递归搜索,类似 Skywork)
- [ ] Planning Agent (分层协调)
- [ ] Memory 管理 (上下文压缩)
- [ ] Streaming 支持 (流式输出)
- [ ] 更多工具 (浏览器, 文件读取, Python 解释器)

### 🔮 Phase 3 (未来)

- [ ] 多 Agent 协作
- [ ] Agent as Tool (managed agents)
- [ ] 可视化 (执行图)
- [ ] Benchmark (GAIA, etc.)
- [ ] 生产级优化

## 📝 核心文件说明

### `light_agent/core/base_agent.py` (250 行)

**核心功能**: 通用 ReAct 循环实现

**关键方法**:
- `run()`: 主入口,运行 ReAct 循环
- `_think()`: Think 步骤 (调用 LLM)
- `_act()`: Act 步骤 (执行工具)
- `_observe()`: Observe 步骤 (添加结果到历史)

**设计理念**:
- 通用逻辑,不依赖特定 Agent
- 通过 prompts 控制行为
- 子类只需提供 prompts

### `light_agent/agents/general_agent.py` (40 行)

**核心功能**: 通用 Agent 实现

**关键代码**:
```python
# 1. 加载 YAML prompts
with open(prompt_path) as f:
    prompts = yaml.safe_load(f)

# 2. 传给 BaseAgent
super().__init__(
    tools=tools,
    model=model,
    system_prompt=prompts["system_prompt"],
    task_prompt=prompts["task_prompt"],
)
```

**就这么简单!**

### `prompts/general_agent.yaml` (30 行)

**核心功能**: 定义 Agent 行为

**关键部分**:
```yaml
system_prompt: |
  You are an expert assistant.

  Tools: {{ tool_descriptions }}  # 自动注入

  Rules:
  1. Use tools when needed
  2. Think step by step
  3. Call final_answer when done

task_prompt: |
  {{ task }}  # 用户任务
```

**Prompts = Agent 的"大脑"**

## 🔧 技术栈

| 类别 | 技术 |
|-----|------|
| **编程语言** | Python 3.10+ |
| **核心框架** | asyncio (异步) |
| **数据验证** | Pydantic v2 |
| **模板引擎** | Jinja2 |
| **LLM API** | OpenAI SDK |
| **搜索 API** | Tavily SDK |
| **配置格式** | YAML |

## 📚 学习路径

### 对于初学者

1. 阅读 `README.md` - 了解基本概念
2. 运行 `examples/run_general_agent.py` - 看到效果
3. 阅读 `light_agent/core/base_agent.py` - 理解 ReAct 循环
4. 修改 `prompts/general_agent.yaml` - 尝试调整行为
5. 创建自己的 Agent - 参考 `general_agent.py`

### 对于有经验的开发者

1. 阅读 `DESIGN.md` - 理解架构设计
2. 对比 `core_agent` (CoreAgent) - 看区别
3. 对比 `DeepResearchAgent` (Skywork) - 看相似点
4. 扩展框架 - 添加新工具、模型、Agent

## 🎉 总结

**Light Agent Framework 实现了目标**:

> 新 Agent 只需要 **~15-40 行代码** - 只需要 Prompts + Tools!

**核心创新**:
1. ✅ **配置驱动**: Prompts 定义行为,不是代码
2. ✅ **极简代码**: BaseAgent 完成所有工作
3. ✅ **真异步**: asyncio 实现真正并发
4. ✅ **类型安全**: Pydantic 处处验证
5. ✅ **易扩展**: 3 步创建新 Agent

**结果**: 轻量、优雅、易用的 AI Agent 框架 🚀

---

**项目位置**: `/home/dell/Desktop/smallAgent/light_agent/`

**开始使用**:
```bash
cd /home/dell/Desktop/smallAgent/light_agent
pip install -e .
python examples/run_general_agent.py
```

**Happy Coding! 🎈**
