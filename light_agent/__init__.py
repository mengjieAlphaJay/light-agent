"""
Light Agent Framework - A lightweight, configuration-driven agent framework.

Inspired by Skywork's DeepResearchAgent design philosophy:
- Configuration-driven agent creation
- Minimal code for new agents
- Async-native implementation
- Tool injection via parameters

Quick Start:
    from light_agent import BaseAgent, AsyncTool, TOOL, AGENT
    from light_agent.models import OpenAIModel
    from light_agent.state import BaseState, BaseAgentState

Example:
    >>> from light_agent import BaseAgent, TOOL
    >>> from light_agent.models import OpenAIModel
    >>>
    >>> # Create a simple agent
    >>> agent = BaseAgent(
    ...     mode="react",
    ...     model=OpenAIModel(model_id="gpt-4", api_key="..."),
    ...     tools=[...],
    ...     system_prompt="You are a helpful assistant."
    ... )
    >>> result = await agent.run("Your task here")
"""

__version__ = "0.1.0"

# Core components
from light_agent.core.base_agent import BaseAgent, Workflow
from light_agent.core.tool import AsyncTool, ToolResult
from light_agent.core.message import ChatMessage, ToolCall
from light_agent.core.registry import AGENT, TOOL, MODEL

# Re-export models for convenience
from light_agent.models import OpenAIModel, BaseModel, ModelResponse
from light_agent.llm import LLMConfig, create_openai_client, create_openai_model
from light_agent.prompt_loader import DEFAULT_TASK_PROMPT, load_prompt_bundle

# Re-export state management
from light_agent.state import BaseState, BaseAnalysisState, BaseAgentState

__all__ = [
    # Core
    "BaseAgent",
    "Workflow",
    "AsyncTool",
    "ToolResult",
    "ChatMessage",
    "ToolCall",
    # Registry
    "AGENT",
    "TOOL",
    "MODEL",
    # Models
    "OpenAIModel",
    "BaseModel",
    "ModelResponse",
    "LLMConfig",
    "create_openai_client",
    "create_openai_model",
    "load_prompt_bundle",
    "DEFAULT_TASK_PROMPT",
    # State
    "BaseState",
    "BaseAnalysisState",
    "BaseAgentState",
]
