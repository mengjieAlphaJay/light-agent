"""
Deep Research V3 Agent - Planning + ReAct coordination agent.

This agent:
1. Creates a research plan (breaks topic into subtopics)
2. Coordinates multi-round research using DeepSearchV2Agent
3. Integrates all sections into a final report
"""

import json
import yaml
from pathlib import Path
from typing import List, Dict, Any
from dataclasses import dataclass, field

from light_agent.core.base_agent import BaseAgent
from light_agent.core.tool import AsyncTool, ToolResult
from light_agent.models.base import BaseModel as BaseModelInterface
from light_agent.core.registry import AGENT


@dataclass
class SubTopic:
    """Subtopic definition"""
    title: str
    description: str
    target_length: str = "medium"

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "description": self.description,
            "target_length": self.target_length
        }


@dataclass
class ResearchPlan:
    """Research plan with subtopics"""
    main_topic: str
    objectives: List[str]
    subtopics: List[SubTopic]

    def to_dict(self) -> dict:
        return {
            "main_topic": self.main_topic,
            "objectives": self.objectives,
            "subtopics": [st.to_dict() for st in self.subtopics]
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ResearchPlan":
        subtopics = [SubTopic(**st) for st in data["subtopics"]]
        return cls(
            main_topic=data["main_topic"],
            objectives=data["objectives"],
            subtopics=subtopics
        )


@dataclass
class ResearchContext:
    """Research context for managing state"""
    main_topic: str = ""
    plan: ResearchPlan = None
    completed_sections: List[Dict[str, str]] = field(default_factory=list)

    def add_section(self, subtopic: str, content: str):
        """Add a completed section"""
        self.completed_sections.append({
            "subtopic": subtopic,
            "content": content,
            "word_count": len(content.split())
        })

    def get_completed_count(self) -> int:
        return len(self.completed_sections)

    def get_total_count(self) -> int:
        return len(self.plan.subtopics) if self.plan else 0

    def get_remaining_subtopics(self) -> List[SubTopic]:
        """Get subtopics that haven't been researched yet"""
        completed_titles = {s["subtopic"] for s in self.completed_sections}
        return [st for st in self.plan.subtopics if st.title not in completed_titles]

    def format_completed_summary(self) -> str:
        """Format completed sections as summary for context"""
        if not self.completed_sections:
            return "None yet."

        summaries = []
        for i, section in enumerate(self.completed_sections, 1):
            summaries.append(
                f"{i}. {section['subtopic']} ({section['word_count']} words)"
            )
        return "\n".join(summaries)

    def format_remaining_subtopics(self) -> str:
        """Format remaining subtopics"""
        remaining = self.get_remaining_subtopics()
        if not remaining:
            return "All subtopics completed!"

        formatted = []
        for i, st in enumerate(remaining, 1):
            formatted.append(f"{i}. {st.title}: {st.description}")
        return "\n".join(formatted)


class DeepSearchTool(AsyncTool):
    """Tool that wraps DeepSearchV2Agent for single subtopic research"""

    name: str = "deep_search_v2"
    description: str = "Research a specific subtopic in depth and write a comprehensive section"
    parameters: dict = {
        "type": "object",
        "properties": {
            "subtopic": {
                "type": "string",
                "description": "The specific subtopic to research (must match one from the research plan)"
            },
            "context_note": {
                "type": "string",
                "description": "Brief note about what's already been covered (optional, 1-2 sentences)"
            }
        },
        "required": ["subtopic"]
    }

    def __init__(self, deep_search_agent: BaseAgent, research_context: ResearchContext):
        super().__init__()
        self._agent = deep_search_agent
        self._context = research_context

    async def forward(self, subtopic: str, context_note: str = "") -> ToolResult:
        """Execute deep search for a subtopic"""
        try:
            # Build enhanced prompt with context
            prompt = f"Research Topic: {subtopic}\n\n"

            if context_note:
                prompt += f"Context: {context_note}\n\n"

            # Find subtopic details from plan
            subtopic_obj = None
            for st in self._context.plan.subtopics:
                if st.title == subtopic:
                    subtopic_obj = st
                    break

            if subtopic_obj:
                prompt += f"Research Focus: {subtopic_obj.description}\n"

            # Call DeepSearchV2Agent
            section_content = await self._agent.run(prompt)

            # Store in context
            self._context.add_section(subtopic, section_content)

            # Return summary
            word_count = len(section_content.split())
            result = f"✓ Completed research on '{subtopic}'\n"
            result += f"Generated section: {word_count} words\n"
            result += f"Progress: {self._context.get_completed_count()}/{self._context.get_total_count()} sections"

            return ToolResult(output=result, success=True)

        except Exception as e:
            return ToolResult(
                output=f"Error researching '{subtopic}': {str(e)}",
                success=False
            )


class IntegrationTool(AsyncTool):
    """Tool to integrate all sections into final report"""

    name: str = "integrate_sections"
    description: str = "Integrate all completed research sections into a final report"
    parameters: dict = {
        "type": "object",
        "properties": {},
        "required": []
    }

    def __init__(self, research_context: ResearchContext):
        super().__init__()
        self._context = research_context

    async def forward(self) -> ToolResult:
        """Integrate all sections by simple concatenation"""
        try:
            if not self._context.completed_sections:
                return ToolResult(
                    output="Error: No sections to integrate",
                    success=False
                )

            # Build final report
            report_parts = []

            # Title
            report_parts.append(f"# {self._context.main_topic}\n")

            # Table of contents
            report_parts.append("## Table of Contents\n")
            for i, section in enumerate(self._context.completed_sections, 1):
                report_parts.append(f"{i}. {section['subtopic']}")
            report_parts.append("\n---\n")

            # All sections
            for section in self._context.completed_sections:
                report_parts.append(f"\n## {section['subtopic']}\n")
                report_parts.append(section['content'])
                report_parts.append("\n")

            final_report = "\n".join(report_parts)

            # Calculate stats
            total_words = sum(s['word_count'] for s in self._context.completed_sections)

            result = f"✓ Successfully integrated {len(self._context.completed_sections)} sections\n"
            result += f"Total length: {total_words} words\n"
            result += f"\nFinal report ready!"

            # Store the final report in context for retrieval
            self._context.final_report = final_report

            return ToolResult(output=result, success=True)

        except Exception as e:
            return ToolResult(
                output=f"Error integrating sections: {str(e)}",
                success=False
            )


@AGENT.register_module(name="deep_research_v3")
class DeepResearchV3Agent(BaseAgent):
    """
    Deep Research V3 Agent - Planning + ReAct coordination.

    Workflow:
    1. Planning: Break main topic into subtopics
    2. ReAct Loop: Coordinate research of each subtopic
    3. Integration: Combine all sections into final report

    Example:
        agent = DeepResearchV3Agent(
            model=OpenAIModel(...),
            deep_search_agent=DeepSearchV2Agent(...)
        )
        report = await agent.run("Impact of quantum computing")
    """

    def __init__(
        self,
        model: BaseModelInterface,
        deep_search_agent: BaseAgent,
        prompt_path: Path = None,
        max_research_rounds: int = 10,
        verbose: bool = True
    ):
        """
        Initialize Deep Research V3 Agent.

        Args:
            model: LLM model for planning and coordination
            deep_search_agent: DeepSearchV2Agent instance for subtopic research
            prompt_path: Path to prompts YAML
            max_research_rounds: Maximum research rounds
            verbose: Whether to print logs
        """
        # Load prompts
        if prompt_path is None:
            prompt_path = Path(__file__).parent / "prompts.yaml"

        with open(prompt_path, "r", encoding="utf-8") as f:
            self.prompts = yaml.safe_load(f)

        self.planning_model = model
        self.deep_search_agent = deep_search_agent
        self.context = ResearchContext()

        # Will be initialized in run()
        self._tools_initialized = False

        # Initialize as ReAct agent (tools will be added in run())
        super().__init__(
            mode="react",
            tools=[],  # Tools added dynamically
            model=model,
            system_prompt="",  # Set dynamically
            task_prompt="",
            max_steps=max_research_rounds,
            name="deep_research_v3",
            verbose=verbose
        )

    async def _create_research_plan(self, main_topic: str) -> ResearchPlan:
        """Phase 1: Create research plan"""
        from light_agent.core.message import ChatMessage

        if self.verbose:
            print(f"\n{'='*80}")
            print("Phase 1: Creating Research Plan")
            print(f"{'='*80}\n")

        prompt = self.prompts["planning"]["system_prompt"].format(
            main_topic=main_topic
        )

        messages = [ChatMessage(role="user", content=prompt)]
        response = await self.planning_model.generate(messages, tools=None)

        # Parse JSON response
        content = response.content or "{}"

        # Extract JSON from markdown code blocks if present
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        plan_data = json.loads(content)
        plan = ResearchPlan.from_dict(plan_data)

        if self.verbose:
            print(f"📋 Research Plan Created:")
            print(f"   Main Topic: {plan.main_topic}")
            print(f"   Objectives: {len(plan.objectives)}")
            print(f"   Subtopics: {len(plan.subtopics)}")
            for i, st in enumerate(plan.subtopics, 1):
                print(f"      {i}. {st.title}")
            print()

        return plan

    def _initialize_tools(self):
        """Initialize tools with current context"""
        if self._tools_initialized:
            return

        # Create tools
        deep_search_tool = DeepSearchTool(self.deep_search_agent, self.context)
        integration_tool = IntegrationTool(self.context)

        # Import FinalAnswerTool
        from light_agent.tools.final_answer import FinalAnswerTool
        final_answer_tool = FinalAnswerTool()

        # Register tools
        self.callables = {}
        for tool in [deep_search_tool, integration_tool, final_answer_tool]:
            self._register_callable(tool)

        self._tools_initialized = True

    def _build_coordinator_prompt(self) -> str:
        """Build the system prompt for research coordinator"""
        plan_text = json.dumps(self.context.plan.to_dict(), indent=2)

        prompt = self.prompts["research_coordinator"]["system_prompt"].format(
            main_topic=self.context.main_topic,
            research_plan=plan_text,
            completed_count=self.context.get_completed_count(),
            total_count=self.context.get_total_count(),
            completed_sections_summary=self.context.format_completed_summary(),
            remaining_subtopics=self.context.format_remaining_subtopics()
        )

        return prompt

    async def run(self, main_topic: str) -> str:
        """
        Execute the full research workflow.

        Args:
            main_topic: The main research topic

        Returns:
            Final integrated research report
        """
        # Initialize context
        self.context = ResearchContext()
        self.context.main_topic = main_topic

        # Phase 1: Create research plan
        self.context.plan = await self._create_research_plan(main_topic)

        # Initialize tools with context
        self._initialize_tools()

        # Phase 2: ReAct coordination loop
        if self.verbose:
            print(f"\n{'='*80}")
            print("Phase 2: Research Coordination (ReAct Loop)")
            print(f"{'='*80}\n")

        # Update prompts for ReAct loop
        self.system_prompt = self._build_coordinator_prompt()
        self.task_prompt = self.prompts["research_coordinator"]["task_prompt"]

        # Run ReAct loop
        result = await self._run_react(self.task_prompt)

        # Return the final report
        if hasattr(self.context, 'final_report'):
            return self.context.final_report
        else:
            # Fallback: return the result from ReAct
            return result
