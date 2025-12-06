"""Final Answer tool - Required for all agents."""

from light_agent.core.tool import AsyncTool, ToolResult
from light_agent.core.registry import TOOL


@TOOL.register_module(name="final_answer")
class FinalAnswerTool(AsyncTool):
    """
    Tool to return final answer and stop agent execution.

    This is a special tool that every agent should have.
    """

    name: str = "final_answer"
    description: str = "Use this tool to provide the final answer and complete the task. Call this when you have enough information to answer the user's question."
    parameters: dict = {
        "type": "object",
        "properties": {
            "answer": {
                "type": "string",
                "description": "The final answer to the user's task",
            }
        },
        "required": ["answer"],
    }

    async def forward(self, answer: str) -> ToolResult:
        """Return the final answer."""
        return ToolResult(output=answer)
