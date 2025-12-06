"""
Simplified Deep Research Test

Tests the core components with a simpler topic.
"""

import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv

from light_agent.agents.deep_research import EnhancedBaseAgent
from light_agent.models.openai import OpenAIModel
from light_agent.tools.tavily_search import TavilySearchTool
from light_agent.tools.final_answer import FinalAnswerTool


# Load environment variables
load_dotenv()

# Get API configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_API_BASE_URL = os.getenv("OPENAI_API_BASE_URL", "https://api.openai.com/v1")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")


async def test_basic_research():
    """Test basic research with a simple topic."""

    print("=" * 80)
    print("Testing Enhanced Base Agent with Planning Interval")
    print("=" * 80)
    print()

    # Check API keys
    if not OPENAI_API_KEY or not TAVILY_API_KEY:
        print("❌ Error: Missing API keys in .env file")
        return

    print(f"🔗 API Endpoint: {OPENAI_API_BASE_URL}")
    print()

    # Create tools
    print("🔧 Creating tools...")
    tools = [
        TavilySearchTool(api_key=TAVILY_API_KEY),
        FinalAnswerTool()
    ]

    # Test with DeepSeek
    print("\n" + "=" * 80)
    print("Test 1: DeepSeek Model")
    print("=" * 80)

    deepseek_model = OpenAIModel(
        model_id="deepseek-chat",
        api_key=OPENAI_API_KEY,
        base_url=OPENAI_API_BASE_URL,
        temperature=0.7
    )

    system_prompt = """
You are a research assistant. Your task is to search for information and provide well-sourced answers.

Available tools: {{ tool_descriptions }}

When you find information, cite the sources. When you have enough information, use final_answer tool.
"""

    task_prompt = "{{ task }}"

    agent_deepseek = EnhancedBaseAgent(
        tools=tools,
        model=deepseek_model,
        system_prompt=system_prompt,
        task_prompt=task_prompt,
        planning_interval=3,  # Re-plan every 3 steps
        enable_reflection=True,
        max_steps=10,
        name="deepseek_agent",
        verbose=True
    )

    try:
        print("\n📝 Task: Research what is attention mechanism in transformers")
        print()
        result = await agent_deepseek.run_with_planning(
            task="What is the attention mechanism in transformer models? Provide a concise explanation with sources."
        )

        print("\n" + "=" * 80)
        print("✅ DeepSeek Result:")
        print("=" * 80)
        print(result[:500] if len(result) > 500 else result)
        print()

    except Exception as e:
        print(f"\n❌ DeepSeek test failed: {str(e)}")
        import traceback
        traceback.print_exc()

    # Test with GPT-4o-mini
    print("\n" + "=" * 80)
    print("Test 2: GPT-4o-mini Model")
    print("=" * 80)

    gpt_model = OpenAIModel(
        model_id="gpt-4o-mini",
        api_key=OPENAI_API_KEY,
        base_url=OPENAI_API_BASE_URL,
        temperature=0.7
    )

    agent_gpt = EnhancedBaseAgent(
        tools=tools,
        model=gpt_model,
        system_prompt=system_prompt,
        task_prompt=task_prompt,
        planning_interval=3,
        enable_reflection=True,
        max_steps=10,
        name="gpt_agent",
        verbose=True
    )

    try:
        print("\n📝 Task: Research transformer model applications")
        print()
        result = await agent_gpt.run_with_planning(
            task="What are the main applications of transformer models? Provide examples with sources."
        )

        print("\n" + "=" * 80)
        print("✅ GPT-4o-mini Result:")
        print("=" * 80)
        print(result[:500] if len(result) > 500 else result)
        print()

    except Exception as e:
        print(f"\n❌ GPT test failed: {str(e)}")
        import traceback
        traceback.print_exc()

    print("=" * 80)
    print("✨ Testing completed!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(test_basic_research())