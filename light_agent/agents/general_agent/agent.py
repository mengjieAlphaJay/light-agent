"""
General Agent - Configuration-driven agent for general tasks.

Key Design (Skywork-inspired):
- Just loads prompts from YAML
- No custom logic - everything in prompts
- Minimal code (~30 lines!)
"""

import yaml
from pathlib import Path

from light_agent.core.base_agent import BaseAgent
from light_agent.core.tool import AsyncTool
from light_agent.core.registry import AGENT
from light_agent.models.base import BaseModel as BaseModelInterface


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
        # Load prompts from YAML
        if prompt_path is None:
            # Default to prompt.yaml in the same directory as this file
            prompt_path = Path(__file__).parent / "prompt.yaml"
        else:
            prompt_path = Path(prompt_path)

        if not prompt_path.exists():
            raise FileNotFoundError(f"Prompt file not found: {prompt_path}")

        with open(prompt_path, "r", encoding="utf-8") as f:
            prompts = yaml.safe_load(f)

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
