"""
Deep Search Agent - Specialized for deep web search tasks.

Key Design:
- Same as GeneralAgent - just different prompts!
- Prompts guide the agent to do multiple searches
- No custom code needed
- ~40 lines total
"""

import yaml
from pathlib import Path

from light_agent.core.base_agent import BaseAgent
from light_agent.core.tool import AsyncTool
from light_agent.core.registry import AGENT
from light_agent.models.base import BaseModel as BaseModelInterface


@AGENT.register_module(name="deep_search_agent")
class DeepSearchAgent(BaseAgent):
    """
    Deep search agent driven by search-focused prompts.

    This agent is identical to GeneralAgent in code, but uses
    different prompts that guide it to perform thorough web searches.

    Example:
        agent = DeepSearchAgent(
            tools=[TavilySearchTool(...)],
            model=OpenAIModel(...),
            prompt_path="prompts/deep_search_agent.yaml"
        )
        result = await agent.run("What is quantum computing?")
    """

    def __init__(
        self,
        tools: list[AsyncTool],
        model: BaseModelInterface,
        prompt_path: str | Path | None = None,
        max_steps: int = 15,  # More steps for deep search
        verbose: bool = True,
    ):
        """
        Initialize Deep Search Agent.

        Args:
            tools: Available tools (should include search)
            model: LLM model
            prompt_path: Path to prompt YAML file (defaults to agent's prompt.yaml)
            max_steps: Max ReAct steps (higher for deep search)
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
            name="deep_search_agent",
            verbose=verbose,
        )
