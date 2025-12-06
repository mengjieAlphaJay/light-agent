"""
Test Deep Research V3 Agent - Planning + ReAct coordination.

This example demonstrates:
1. Automatic research planning (break topic into subtopics)
2. Coordinated multi-round research using DeepSearchV2Agent
3. Integration of all sections into final report
"""

import asyncio
import os
from dotenv import load_dotenv

from light_agent.agents.deep_research_v3 import DeepResearchV3Agent
from light_agent.agents.deep_search_v2 import DeepSearchV2Agent
from light_agent.models.openai import OpenAIModel
from light_agent.tools.tavily_search import TavilySearchTool

# Load environment variables
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_API_BASE_URL = os.getenv("OPENAI_API_BASE_URL", "https://api.openai.com/v1")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")


async def main():
    """Test Deep Research V3 Agent."""

    print("=" * 80)
    print("Deep Research V3 Agent Test - Planning + ReAct Coordination")
    print("=" * 80)
    print()

    # Check API keys
    if not OPENAI_API_KEY or not TAVILY_API_KEY:
        print("❌ Error: Missing API keys in .env file")
        return

    print(f"🔗 API Endpoint: {OPENAI_API_BASE_URL}")
    print()

    # Create model
    model = OpenAIModel(
        model_id="gpt-4o-mini",
        api_key=OPENAI_API_KEY,
        base_url=OPENAI_API_BASE_URL,
        temperature=0.7
    )

    # Create search tool
    search_tool = TavilySearchTool(api_key=TAVILY_API_KEY)

    # Create DeepSearchV2Agent (will be called by coordinator)
    print("🤖 Creating DeepSearchV2Agent (for subtopic research)...")
    deep_search_agent = DeepSearchV2Agent(
        model=model,
        search_tool=search_tool,
        max_research_steps=10,
        verbose=False  # Reduce noise in nested agent
    )

    # Create DeepResearchV3Agent (coordinator)
    print("🤖 Creating DeepResearchV3Agent (coordinator)...")
    research_agent = DeepResearchV3Agent(
        model=model,
        deep_search_agent=deep_search_agent,
        max_research_rounds=10,
        verbose=True
    )

    # Test topic
    topic = "The future of renewable energy: opportunities and challenges"

    print()
    print(f"📝 Research Topic: {topic}")
    print()
    print("🚀 Starting comprehensive research workflow...")
    print("=" * 80)
    print()

    try:
        # Run the coordinated research
        final_report = await research_agent.run(topic)

        print()
        print("=" * 80)
        print("✅ Research Completed!")
        print("=" * 80)
        print()
        print("📄 Final Report Preview (first 1000 chars):")
        print("-" * 80)
        print(final_report[:1000])
        print("...")
        print("-" * 80)
        print()

        # Save to file
        output_file = "deep_research_v3_report.md"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(final_report)

        print(f"💾 Full report saved to: {output_file}")

        # Print stats
        word_count = len(final_report.split())
        section_count = final_report.count("\n## ")
        print()
        print("📊 Report Statistics:")
        print(f"   Total length: {word_count} words")
        print(f"   Sections: {section_count}")

    except Exception as e:
        print()
        print("=" * 80)
        print(f"❌ Error: {str(e)}")
        print("=" * 80)
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
