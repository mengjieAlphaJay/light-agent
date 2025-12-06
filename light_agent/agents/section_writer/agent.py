"""
Section Writer Agent - Workflow-based writing agent.

This agent uses a two-step workflow:
1. Generate structured outline from research
2. Write full section based on outline and research
"""

import yaml
from pathlib import Path

from light_agent.core.base_agent import BaseAgent, Workflow
from light_agent.models.base import BaseModel as BaseModelInterface
from light_agent.core.registry import AGENT


@AGENT.register_module(name="section_writer")
class SectionWriterAgent(BaseAgent):
    """
    Section Writer Agent using workflow mode.

    Workflow:
    1. Outline Generation - Create structured outline from research
    2. Content Writing - Write full section based on outline

    Example:
        agent = SectionWriterAgent(model=OpenAIModel(...))
        result = await agent.run(research_findings)
    """

    def __init__(
        self,
        model: BaseModelInterface,
        prompt_path: Path = None,
        verbose: bool = True,
    ):
        """
        Initialize Section Writer Agent.

        Args:
            model: LLM model
            prompt_path: Path to prompt YAML file
            verbose: Whether to print logs
        """
        # Load prompts
        if prompt_path is None:
            prompt_path = Path(__file__).parent / "prompts.yaml"

        with open(prompt_path, "r", encoding="utf-8") as f:
            prompts = yaml.safe_load(f)

        # Create outline generator
        outline_generator = OutlineGenerator(model, prompts["outline"])

        # Create content writer
        content_writer = ContentWriter(model, prompts["writing"])

        # Create workflow for section writing
        writing_workflow = Workflow(
            nodes=[outline_generator, content_writer],
            flow="sequential",
            name="section_writer_workflow"
        )

        # Initialize as workflow agent
        super().__init__(
            mode="workflow",
            workflow=writing_workflow,
            name="section_writer",
            verbose=verbose
        )


class OutlineGenerator:
    """
    Callable that generates a structured outline from research.
    """

    def __init__(self, model: BaseModelInterface, prompts: dict):
        self._model = model
        self._prompts = prompts
        self.name = "outline_generator"

    async def __call__(self, research_result: str) -> dict:
        """
        Generate outline from research results.

        Args:
            research_result: Research findings

        Returns:
            Dict with outline and research
        """
        from light_agent.core.message import ChatMessage

        # Use prompt from config
        target_length = "long"
        prompt = self._prompts["system_prompt"].format(
            research_result=research_result,
            target_length=target_length
        )

        messages = [ChatMessage(role="user", content=prompt)]
        response = await self._model.generate(messages, tools=None)

        outline = response.content or ""

        return {
            "section_title": "Research Report",
            "requirements": outline,
            "collected_info": research_result,
            "target_length": target_length
        }


class ContentWriter:
    """
    Callable that writes content based on outline and research.
    """

    def __init__(self, model: BaseModelInterface, prompts: dict):
        self._model = model
        self._prompts = prompts
        self.name = "content_writer"

    async def __call__(self, input_data: str | dict) -> str:
        """
        Write section based on outline and research.

        Args:
            input_data: Dict with section_title, requirements, collected_info, target_length

        Returns:
            Written section content
        """
        from light_agent.core.message import ChatMessage

        if isinstance(input_data, str):
            # If string input, treat as simple content
            return input_data

        # Extract parameters
        section_title = input_data.get("section_title", "Research Report")
        requirements = input_data.get("requirements", "")
        collected_info = input_data.get("collected_info", "")
        target_length = input_data.get("target_length", "long")

        # Define word count targets
        word_targets = {
            "short": "200-400 words",
            "medium": "400-800 words",
            "long": "800-1500 words"
        }
        target = word_targets.get(target_length, "400-800 words")

        # Use prompt from config
        prompt = self._prompts["system_prompt"].format(
            section_title=section_title,
            requirements=requirements,
            collected_info=collected_info,
            target=target
        )

        messages = [ChatMessage(role="user", content=prompt)]
        response = await self._model.generate(messages, tools=None)

        content = response.content or ""
        return content
