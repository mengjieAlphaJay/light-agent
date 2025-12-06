"""
Model implementations for Light Agent Framework.

Provides:
- BaseModel: Abstract base class for LLM models
- ModelResponse: Standard response format
- OpenAIModel: OpenAI-compatible model implementation (supports OpenAI, DeepSeek, etc.)
"""

from light_agent.models.base import BaseModel, ModelResponse
from light_agent.models.openai import OpenAIModel

# 为了兼容性，也提供 openai_model 的别名导入
# 这样 `from light_agent.models.openai_model import OpenAIModel` 也能工作
# 实际上推荐使用 `from light_agent.models import OpenAIModel`

__all__ = [
    "BaseModel",
    "ModelResponse",
    "OpenAIModel",
]
