"""General Agent - configuration-driven agent for general tasks."""

from pathlib import Path

from light_agent.core.base_agent import BaseAgent
from light_agent.core.tool import AsyncTool
from light_agent.core.registry import AGENT
from light_agent.models.base import BaseModel as BaseModelInterface
from light_agent.prompt_loader import load_prompt_bundle


@AGENT.register_module(name="general_agent")
class GeneralAgent(BaseAgent):
    """
    General purpose agent driven by prompt configuration.

    Example:
        agent = GeneralAgent(
            tools=[SearchTool(), CalculatorTool()],
            model=OpenAIModel(...),
            prompt_path="prompts/general_agent.yaml"
        )
        result = await agent.run("What is 2+2?")
    """

    def __init__(
        self,
        tools: list[AsyncTool],
        model: BaseModelInterface,
        prompt_path: str | Path | None = None,
        max_steps: int = 10,
        verbose: bool = True,
    ):
        """
        Initialize General Agent.

        Args:
            tools: Available tools
            model: LLM model
            prompt_path: Path to prompt YAML file (defaults to agent's prompt.yaml)
            max_steps: Max ReAct steps
            verbose: Whether to print logs
        """
        # Load prompts from YAML or Markdown
        if prompt_path is None:
            # Default to prompt.yaml in the same directory as this file
            prompt_path = Path(__file__).parent / "prompt.yaml"
        else:
            prompt_path = Path(prompt_path)

        prompts = load_prompt_bundle(prompt_path)

        # Initialize base agent with loaded prompts
        super().__init__(
            tools=tools,
            model=model,
            system_prompt=prompts["system_prompt"],
            task_prompt=prompts["task_prompt"],
            max_steps=max_steps,
            name="general_agent",
            verbose=verbose,
        )
