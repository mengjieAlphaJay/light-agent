"""Base model interface for LLM communication."""

from abc import ABC, abstractmethod
from typing import Any
from pydantic import BaseModel, Field

from light_agent.core.message import ChatMessage
from light_agent.core.tool import AsyncTool


class ModelResponse(BaseModel):
    """Response from LLM."""

    content: str = Field(description="Response content")
    tool_calls: list[dict] | None = Field(default=None, description="Tool calls")
    model: str = Field(description="Model used")
    usage: dict | None = Field(default=None, description="Token usage info")


class BaseModel(ABC):
    """Base class for LLM models."""

    @abstractmethod
    async def generate(
        self,
        messages: list[ChatMessage],
        tools: list[AsyncTool] | None = None,
        **kwargs,
    ) -> ChatMessage:
        """
        Generate response from LLM.

        Args:
            messages: Conversation history
            tools: Available tools for function calling
            **kwargs: Additional model parameters

        Returns:
            ChatMessage with response
        """
        pass
