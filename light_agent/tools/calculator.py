"""Simple calculator tool for demonstration."""

from light_agent.core.tool import AsyncTool, ToolResult
from light_agent.core.registry import TOOL


@TOOL.register_module(name="calculator")
class CalculatorTool(AsyncTool):
    """Simple calculator tool (for demo purposes)."""

    name: str = "calculator"
    description: str = "Evaluate mathematical expressions. Supports +, -, *, /, ** (power), and parentheses. Example: '2 + 3 * 4'"
    parameters: dict = {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "Mathematical expression to evaluate",
            }
        },
        "required": ["expression"],
    }

    async def forward(self, expression: str) -> ToolResult:
        """Evaluate mathematical expression."""
        try:
            # Safe eval (restricted to basic math)
            allowed_chars = set("0123456789+-*/().** ")
            if not all(c in allowed_chars for c in expression):
                return ToolResult(
                    output=None,
                    error="Invalid expression: only numbers and operators allowed",
                )

            result = eval(expression)
            return ToolResult(output=f"{expression} = {result}")

        except Exception as e:
            return ToolResult(output=None, error=f"Calculation error: {str(e)}")
