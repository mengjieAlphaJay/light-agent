"""
Deep Search Agent V2 - Workflow-based research and writing agent.

This agent uses a workflow approach with two main phases:
1. Multi-round deep research (ReAct mode) until information is sufficient
2. Section writing (using independent SectionWriterAgent)
"""

import yaml
from pathlib import Path
from typing import Optional

from light_agent.core.base_agent import BaseAgent, Workflow
from light_agent.core.tool import AsyncTool
from light_agent.models.base import BaseModel as BaseModelInterface
from light_agent.core.registry import AGENT


@AGENT.register_module(name="deep_search_v2")
class DeepSearchV2Agent(BaseAgent):
    """
    Deep Search Agent V2 using workflow mode.

    Workflow:
    1. Deep Research Phase (ReAct Agent)
       - Multiple rounds of information search
       - Uses Tavily search tool
       - Continues until information is deemed sufficient

    2. Writing Phase (Workflow)
       - Step 1: Generate structured outline
       - Step 2: Write full section based on outline and research

    Example:
        agent = DeepSearchV2Agent(
            model=OpenAIModel(...),
            search_tool=TavilySearchTool(...),
        )
        result = await agent.run("Research and write about AI safety")
    """

    def __init__(
        self,
        model: BaseModelInterface,
        search_tool: AsyncTool,
        max_research_steps: int = 15,
        prompt_path: Optional[Path] = None,
        verbose: bool = True,
    ):
        """
        Initialize Deep Search V2 Agent.

        Args:
            model: LLM model
            search_tool: Search tool (e.g., TavilySearchTool)
            max_research_steps: Max steps for research phase
            prompt_path: Path to prompt YAML file
            verbose: Whether to print logs
        """
        # Load prompts
        if prompt_path is None:
            prompt_path = Path(__file__).parent / "prompts.yaml"

        with open(prompt_path, "r", encoding="utf-8") as f:
            prompts = yaml.safe_load(f)

        # Create research agent (ReAct mode)
        from light_agent.tools.final_answer import FinalAnswerTool

        research_agent = BaseAgent(
            mode="react",
            tools=[search_tool, FinalAnswerTool()],
            model=model,
            system_prompt=prompts["research"]["system_prompt"],
            task_prompt=prompts["research"]["task_prompt"],
            max_steps=max_research_steps,
            name="researcher",
            verbose=verbose
        )

        # Create section writer agent (independent workflow agent)
        from light_agent.agents.section_writer import SectionWriterAgent
        section_writer = SectionWriterAgent(model=model, verbose=verbose)

        # Create main workflow
        workflow = Workflow(
            nodes=[
                research_agent,      # Step 1: Deep research
                section_writer,      # Step 2: Section writing (independent agent)
            ],
            flow="sequential",
            name="deep_search_v2"
        )

        # Initialize as workflow agent
        super().__init__(
            mode="workflow",
            workflow=workflow,
            name="deep_search_v2",
            verbose=verbose
        )
