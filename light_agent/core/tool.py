"""Base tool classes for Light Agent Framework."""

from abc import ABC, abstractmethod
from typing import Any
from pydantic import BaseModel, Field


class ToolResult(BaseModel):
    """Result returned by a tool execution."""

    output: Any = Field(description="Tool output")
    error: str | None = Field(default=None, description="Error message if failed")

    @property
    def success(self) -> bool:
        """Check if tool execution was successful."""
        return self.error is None


class AsyncTool(BaseModel, ABC):
    """
    Base class for async tools.

    Design philosophy (inspired by Skywork):
    - Simple interface: just implement forward()
    - Async-native: all tools are async by default
    - Schema-based: auto-generate tool descriptions for LLM
    """

    name: str = Field(description="Tool name (must be unique)")
    description: str = Field(description="Tool description for LLM")
    parameters: dict = Field(
        description="JSON schema for tool parameters",
        default_factory=lambda: {"type": "object", "properties": {}, "required": []},
    )

    class Config:
        arbitrary_types_allowed = True

    @abstractmethod
    async def forward(self, **kwargs) -> ToolResult:
        """
        Execute the tool.

        Args:
            **kwargs: Tool parameters

        Returns:
            ToolResult with output or error
        """
        pass

    def to_dict(self) -> dict:
        """Convert tool to dict format for LLM function calling."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }
