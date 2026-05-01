"""OpenAI model implementation."""

import json
from typing import Any

from openai import AsyncOpenAI

from light_agent.core.message import ChatMessage, ToolCall
from light_agent.core.tool import AsyncTool
from light_agent.core.registry import MODEL
from light_agent.models.base import BaseModel as BaseModelInterface


@MODEL.register_module(name="openai")
class OpenAIModel(BaseModelInterface):
    """
    OpenAI-compatible model (supports OpenAI, DeepSeek, etc.).

    Example:
        model = OpenAIModel(
            model_id="gpt-4o-mini",
            api_key="...",
            base_url="https://api.openai.com/v1"
        )
    """

    def __init__(
        self,
        model_id: str,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        temperature: float = 0.7,
        max_tokens: int | None = None,
        http_client: Any | None = None,
    ):
        self.model_id = model_id
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url, http_client=http_client)
        self.temperature = temperature
        self.max_tokens = max_tokens

    async def generate(
        self,
        messages: list[ChatMessage],
        tools: list[AsyncTool] | None = None,
        **kwargs,
    ) -> ChatMessage:
        """Generate response from OpenAI."""
        # Convert messages to OpenAI format
        openai_messages = [msg.to_dict() for msg in messages]

        # Prepare kwargs
        call_kwargs: dict[str, Any] = {
            "model": self.model_id,
            "messages": openai_messages,
            "temperature": kwargs.get("temperature", self.temperature),
        }

        if self.max_tokens:
            call_kwargs["max_tokens"] = self.max_tokens

        # Add tools if provided
        if tools:
            call_kwargs["tools"] = [tool.to_dict() for tool in tools]
            call_kwargs["tool_choice"] = "auto"

        # Call OpenAI API
        response = await self.client.chat.completions.create(**call_kwargs)

        # Extract response
        message = response.choices[0].message

        # Convert to ChatMessage
        result = ChatMessage(
            role="assistant",
            content=message.content or "",
        )

        # Handle tool calls
        if message.tool_calls:
            tool_calls = []
            for tc in message.tool_calls:
                tool_calls.append(
                    ToolCall(
                        id=tc.id,
                        name=tc.function.name,
                        arguments=json.loads(tc.function.arguments),
                    )
                )
            result.tool_calls = tool_calls

        return result
