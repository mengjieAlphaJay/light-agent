"""Section Writer Tool - Generate structured report sections."""

from typing import Optional, Any
from pydantic import Field, PrivateAttr
from light_agent.core.tool import AsyncTool, ToolResult
from light_agent.models.base import BaseModel as BaseModelInterface


class SectionWriterTool(AsyncTool):
    """
    Tool for writing report sections based on collected information.

    This tool takes writing requirements and collected information,
    then generates a structured section of a report.
    """

    name: str = "section_writer"
    description: str = "Write a section of a report based on requirements and collected information"
    parameters: dict = {
        "type": "object",
        "properties": {
            "section_title": {
                "type": "string",
                "description": "Title of the section to write"
            },
            "requirements": {
                "type": "string",
                "description": "Writing requirements and guidelines for this section"
            },
            "collected_info": {
                "type": "string",
                "description": "The information collected from research to base the section on"
            },
            "target_length": {
                "type": "string",
                "description": "Target length: short (200-400 words), medium (400-800 words), or long (800-1500 words)",
                "enum": ["short", "medium", "long"],
                "default": "medium"
            }
        },
        "required": ["section_title", "requirements", "collected_info"]
    }

    _model: Any = PrivateAttr()

    def __init__(self, model: BaseModelInterface, **kwargs):
        """
        Initialize writer tool.

        Args:
            model: LLM model for generation
        """
        super().__init__(**kwargs)
        self._model = model

    async def __call__(self, input_data: str | dict) -> str:
        """Make tool callable for workflow use."""
        if isinstance(input_data, dict):
            return await self.forward(**input_data)
        else:
            # If string, treat as collected_info
            return await self.forward(
                section_title="Research Report",
                requirements="Write a comprehensive report based on the research",
                collected_info=input_data,
                target_length="long"
            )

    async def forward(
        self,
        section_title: str,
        requirements: str,
        collected_info: str,
        target_length: str = "medium"
    ) -> ToolResult:
        """
        Write a section based on requirements and information.

        Args:
            section_title: Title of the section
            requirements: Writing requirements
            collected_info: Research information
            target_length: Target length (short/medium/long)

        Returns:
            ToolResult with the written section
        """
        try:
            # Define word count targets
            word_targets = {
                "short": "200-400 words",
                "medium": "400-800 words",
                "long": "800-1500 words"
            }
            target = word_targets.get(target_length, "400-800 words")

            # Create prompt for writing
            prompt = f"""You are writing a section for a research report.

**Section Title**: {section_title}

**Writing Requirements**:
{requirements}

**Collected Information**:
{collected_info}

**Target Length**: {target}

Please write a well-structured section that:
1. Directly addresses the section title
2. Follows the writing requirements
3. Uses the collected information as evidence
4. Maintains academic/professional tone
5. Has clear paragraphs with topic sentences
6. Includes citations where appropriate (use [Source: URL] format)

Write the section now:"""

            # Generate the section
            from light_agent.core.message import ChatMessage

            messages = [
                ChatMessage(role="user", content=prompt)
            ]

            response = await self._model.generate(messages, tools=None)

            # Extract the written content
            content = response.content or ""

            return content

        except Exception as e:
            return f"Error: Section writing failed: {str(e)}"
