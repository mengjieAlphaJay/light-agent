"""
Test Deep Search V2 Agent - Workflow-based research and writing.

This example demonstrates the new workflow-based agent that combines:
1. Multi-round deep research (ReAct mode)
2. Outline generation
3. Section writing
"""

import asyncio
import os
from dotenv import load_dotenv

from light_agent.agents.deep_search_v2 import DeepSearchV2Agent
from light_agent.models.openai import OpenAIModel
from light_agent.tools.tavily_search import TavilySearchTool

# Load environment variables
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_API_BASE_URL = os.getenv("OPENAI_API_BASE_URL", "https://api.openai.com/v1")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")


async def main():
    """Test Deep Search V2 Agent."""

    print("=" * 80)
    print("Deep Search V2 Agent Test - Workflow Mode")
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

    # Create Deep Search V2 Agent
    print("🤖 Creating Deep Search V2 Agent...")
    agent = DeepSearchV2Agent(
        model=model,
        search_tool=search_tool,
        max_research_steps=15,
        verbose=True
    )

    # Test topic
    topic = "The impact of large language models on software development"

    print(f"\n📝 Topic: {topic}")
    print()
    print("🚀 Starting deep search and writing workflow...")
    print("=" * 80)
    print()

    try:
        # Run the agent
        result = await agent.run(topic)

        print()
        print("=" * 80)
        print("✅ Deep Search Completed!")
        print("=" * 80)
        print()
        print("📄 Generated Report:")
        print("-" * 80)
        print(result)
        print("-" * 80)
        print()

        # Save to file
        output_file = "deep_search_v2_report.md"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(f"# {topic}\n\n")
            f.write(result)

        print(f"💾 Report saved to: {output_file}")

    except Exception as e:
        print()
        print("=" * 80)
        print(f"❌ Error: {str(e)}")
        print("=" * 80)
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
