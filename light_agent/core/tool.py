"""Base tool classes for Light Agent Framework."""

from abc import ABC, abstractmethod
from typing import Any
from pydantic import BaseModel, Field


class ToolResult(BaseModel):
    """Result returned by a tool execution."""

    output: Any = Field(default=None, description="Primary tool output")
    error: str | None = Field(default=None, description="Error message if failed")
    structured_output: dict[str, Any] | None = Field(
        default=None,
        description="Structured output for adapters such as CLI, skills, or APIs",
    )
    display_text: str | None = Field(
        default=None,
        description="Human-readable text for terminal or agent display",
    )
    artifacts: dict[str, Any] | None = Field(
        default=None,
        description="Artifact metadata such as file paths or generated outputs",
    )
    metadata: dict[str, Any] | None = Field(
        default=None,
        description="Execution metadata such as timing, cache info, or source",
    )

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
    output_schema: dict = Field(
        description="Optional schema describing structured tool output",
        default_factory=dict,
    )
    tags: list[str] = Field(
        description="Optional tags for adapter routing and discovery",
        default_factory=list,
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

    def to_manifest(self) -> dict:
        """Return the canonical tool manifest used by external adapters."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
            "output_schema": self.output_schema,
            "tags": self.tags,
        }

    def to_openai_format(self) -> dict:
        """Convert tool to OpenAI function-calling format."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def to_cli_spec(self) -> dict:
        """Return a minimal CLI-facing spec derived from the manifest."""
        manifest = self.to_manifest()
        return {
            "name": manifest["name"],
            "description": manifest["description"],
            "parameters": manifest["parameters"],
        }

    def to_skill_spec(self) -> dict:
        """Return a minimal skill-facing spec derived from the manifest."""
        manifest = self.to_manifest()
        return {
            "tool_name": manifest["name"],
            "description": manifest["description"],
            "parameters": manifest["parameters"],
            "tags": manifest["tags"],
        }

    def to_dict(self) -> dict:
        """Backward-compatible alias for OpenAI tool export."""
        return self.to_openai_format()
