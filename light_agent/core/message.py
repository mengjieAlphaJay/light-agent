"""Message data structures for agent communication."""

import json
from typing import Any, Literal
from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    """Tool call representation."""

    id: str = Field(description="Unique ID for this tool call")
    name: str = Field(description="Name of the tool to call")
    arguments: dict[str, Any] = Field(description="Arguments for the tool call")
    type: str = Field(default="function", description="Type of tool call")

    def to_dict(self) -> dict:
        """Convert to OpenAI tool call format."""
        return {
            "id": self.id,
            "type": self.type,
            "function": {
                "name": self.name,
                "arguments": json.dumps(self.arguments) if isinstance(self.arguments, dict) else self.arguments
            }
        }


class ChatMessage(BaseModel):
    """Chat message for LLM communication."""

    role: Literal["system", "user", "assistant", "tool"] = Field(
        description="Role of the message sender"
    )
    content: str | None = Field(default=None, description="Message content")
    tool_calls: list[ToolCall] | None = Field(
        default=None, description="Tool calls made by assistant"
    )
    tool_call_id: str | None = Field(
        default=None, description="ID of tool call this message responds to"
    )
    name: str | None = Field(default=None, description="Name of the tool (for tool role)")

    @classmethod
    def from_dict(cls, data: dict) -> "ChatMessage":
        """Create ChatMessage from dict (for compatibility)."""
        return cls(**data)

    def to_dict(self) -> dict:
        """Convert to dict, properly formatting tool_calls for OpenAI API."""
        result = self.model_dump(exclude_none=True)

        # Convert tool_calls to proper format
        if "tool_calls" in result and result["tool_calls"]:
            result["tool_calls"] = [tc.to_dict() if hasattr(tc, 'to_dict') else tc
                                   for tc in self.tool_calls]

        return result
