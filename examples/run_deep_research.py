"""
Deep Research Agent Example

This example demonstrates how to use the Deep Research Agent to conduct
comprehensive research on a topic and generate a detailed report.
"""

import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv

from light_agent.agents.deep_research import (
    EnhancedBaseAgent,
    DeepResearchOrchestrator
)
from light_agent.models.openai import OpenAIModel
from light_agent.tools import TavilySearchTool, FinalAnswerTool


# Load environment variables
load_dotenv()

# Get API keys and base URL (using relay API)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_API_BASE_URL = os.getenv("OPENAI_API_BASE_URL", "https://api.openai.com/v1")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")


def load_prompt(prompt_path: Path) -> dict:
    """Load YAML prompt file."""
    import yaml
    with open(prompt_path) as f:
        return yaml.safe_load(f)


async def create_sub_agents(tools: list, model_config: dict):
    """Create all sub-agents needed for deep research."""

    # Base path for prompts
    prompts_dir = Path(__file__).parent.parent / "prompts" / "deep_research"

    # Load all prompts
    planner_prompts = load_prompt(prompts_dir / "planner.yaml")
    researcher_prompts = load_prompt(prompts_dir / "researcher.yaml")
    writer_prompts = load_prompt(prompts_dir / "writer.yaml")
    refiner_prompts = load_prompt(prompts_dir / "refiner.yaml")

    # Create models (using relay API with OpenAI format)
    # Use DeepSeek for planning and refinement (better reasoning)
    deepseek_model = OpenAIModel(
        model_id="deepseek-chat",
        api_key=OPENAI_API_KEY,
        base_url=OPENAI_API_BASE_URL,
        temperature=0.7
    )

    # Use GPT-4o-mini for research and writing (faster, good balance)
    gpt_model = OpenAIModel(
        model_id="gpt-4o-mini",
        api_key=OPENAI_API_KEY,
        base_url=OPENAI_API_BASE_URL,
        temperature=0.7
    )

    # Create Planner Agent (uses DeepSeek for strategic thinking)
    planner = EnhancedBaseAgent(
        tools=tools,
        model=deepseek_model,
        system_prompt=planner_prompts["system_prompt"],
        task_prompt=planner_prompts["task_prompt"],
        planning_interval=0,  # Planner doesn't need re-planning
        max_steps=5,
        name="planner",
        verbose=True
    )

    # Create Researcher Agent (uses GPT-4o-mini with planning interval)
    researcher = EnhancedBaseAgent(
        tools=tools,
        model=gpt_model,
        system_prompt=researcher_prompts["system_prompt"],
        task_prompt=researcher_prompts["task_prompt"],
        planning_interval=4,  # Re-plan every 4 steps
        enable_reflection=True,  # Enable reflection
        max_steps=15,  # Allow more steps for deep research
        name="researcher",
        verbose=True
    )

    # Create Writer Agent (uses GPT-4o-mini)
    writer = EnhancedBaseAgent(
        tools=tools,
        model=gpt_model,
        system_prompt=writer_prompts["system_prompt"],
        task_prompt=writer_prompts["task_prompt"],
        planning_interval=0,
        max_steps=8,
        name="writer",
        verbose=True
    )

    # Create Refiner Agent (uses DeepSeek for final polish)
    refiner = EnhancedBaseAgent(
        tools=tools,
        model=deepseek_model,
        system_prompt=refiner_prompts["system_prompt"],
        task_prompt=refiner_prompts["task_prompt"],
        planning_interval=0,
        max_steps=8,
        name="refiner",
        verbose=True
    )

    return planner, researcher, writer, refiner


async def main():
    """Main function to run deep research."""

    print("=" * 80)
    print("Deep Research Agent - Comprehensive Research System")
    print("=" * 80)
    print()

    # Check API keys
    if not TAVILY_API_KEY:
        print("❌ Error: TAVILY_API_KEY not found in environment")
        return

    if not OPENAI_API_KEY:
        print("❌ Error: OPENAI_API_KEY not found in environment")
        return

    print(f"🔗 Using API endpoint: {OPENAI_API_BASE_URL}")
    print()

    # Create tools
    print("🔧 Initializing tools...")
    tools = [
        TavilySearchTool(api_key=TAVILY_API_KEY),
        FinalAnswerTool()
    ]

    # Create sub-agents
    print("🤖 Creating specialized agents...")
    print("   - Planner Agent (DeepSeek-chat)")
    print("   - Researcher Agent (GPT-4o-mini with Planning Interval)")
    print("   - Writer Agent (GPT-4o-mini)")
    print("   - Refiner Agent (DeepSeek-chat)")
    print()

    planner, researcher, writer, refiner = await create_sub_agents(
        tools=tools,
        model_config={}
    )

    # Use GPT for the orchestrator's model parameter (though it won't directly use it)
    orchestrator_model = OpenAIModel(
        model_id="gpt-4o-mini",
        api_key=OPENAI_API_KEY,
        base_url=OPENAI_API_BASE_URL,
        temperature=0.7
    )

    # Create orchestrator
    print("🎭 Creating research orchestrator...")
    orchestrator = DeepResearchOrchestrator(
        planner_agent=planner,
        researcher_agent=researcher,
        writer_agent=writer,
        refiner_agent=refiner,
        tools=tools,
        model=orchestrator_model,
        max_research_iterations=5,
        enable_parallel_research=False,  # Start with sequential for debugging
        save_intermediate_results=True,
        output_dir=Path("./research_outputs"),
        verbose=True
    )

    # Define research topic
    research_topic = "Attention Mechanism in Transformer Models"

    print()
    print("📚 Research Topic:")
    print(f"   {research_topic}")
    print()
    print("🚀 Starting deep research process...")
    print("=" * 80)
    print()

    try:
        # Execute research
        report = await orchestrator.research(
            topic=research_topic,
            custom_requirements="""
            Focus on:
            1. The evolution of attention mechanisms
            2. Key innovations (self-attention, multi-head, etc.)
            3. Practical applications and impact
            4. Current limitations and future directions

            Ensure all claims are well-cited with sources.
            """
        )

        print()
        print("=" * 80)
        print("✅ Research Completed Successfully!")
        print("=" * 80)
        print()

        # Display report summary
        print("📊 Report Summary:")
        print(f"   Title: {report.title}")
        print(f"   Sections: {len(report.sections)}")
        print(f"   Citations: {len(report.metadata.get('citation_count', 0))}")
        print()

        if report.quality_scores:
            print("📈 Quality Scores:")
            for metric, score in report.quality_scores.items():
                print(f"   {metric}: {score}/10")
            print()

        print("💾 Output files saved to: ./research_outputs/")
        print(f"   - report_{research_topic.replace(' ', '_')}.md")
        print(f"   - metadata_{research_topic.replace(' ', '_')}.json")
        print()

        # Display executive summary
        print("📝 Executive Summary:")
        print("-" * 80)
        print(report.executive_summary)
        print("-" * 80)
        print()

        # Display first 500 characters of first section
        if report.sections:
            first_section = report.sections[0]
            if isinstance(first_section, dict):
                title = first_section.get('title', 'Section 1')
                content = first_section.get('content', '')
                print(f"📖 Preview of '{title}':")
                print("-" * 80)
                print(content[:500] + "..." if len(content) > 500 else content)
                print("-" * 80)

        print()
        print("✨ Research process completed! Check the output directory for full report.")

    except Exception as e:
        print()
        print("=" * 80)
        print(f"❌ Error during research: {str(e)}")
        print("=" * 80)
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())