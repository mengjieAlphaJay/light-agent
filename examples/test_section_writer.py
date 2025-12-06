"""
Test Section Writer Agent - Workflow-based writing agent.

This example demonstrates the SectionWriterAgent which:
1. Takes research findings as input
2. Generates structured outline
3. Writes full section based on outline
"""

import asyncio
import os
from dotenv import load_dotenv

from light_agent.agents.section_writer import SectionWriterAgent
from light_agent.models.openai import OpenAIModel

# Load environment variables
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_API_BASE_URL = os.getenv("OPENAI_API_BASE_URL", "https://api.openai.com/v1")


async def main():
    """Test Section Writer Agent."""

    print("=" * 80)
    print("Section Writer Agent Test - Workflow Mode")
    print("=" * 80)
    print()

    # Check API keys
    if not OPENAI_API_KEY:
        print("❌ Error: Missing OPENAI_API_KEY in .env file")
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

    # Create Section Writer Agent
    print("🤖 Creating Section Writer Agent...")
    agent = SectionWriterAgent(model=model, verbose=True)

    # Sample research findings
    research_findings = """
## Research Findings on Quantum Computing

### Key Points:
1. **Quantum Supremacy**: In 2019, Google claimed to achieve quantum supremacy,
   demonstrating that their quantum computer could solve a problem in 200 seconds
   that would take classical supercomputers 10,000 years.

2. **Current Applications**:
   - Drug discovery and molecular modeling
   - Optimization problems in logistics
   - Cryptography and security
   - Financial modeling

3. **Challenges**:
   - Quantum decoherence (maintaining quantum states)
   - Error rates in quantum gates
   - Scalability issues
   - High cost and cooling requirements

4. **Recent Developments**:
   - IBM's 433-qubit Osprey processor (2022)
   - Increased investment from tech giants (Google, Microsoft, Amazon)
   - Development of quantum algorithms for practical problems

5. **Future Outlook**:
   - Experts predict practical quantum computing within 5-10 years
   - Potential to revolutionize AI and machine learning
   - Need for quantum-resistant cryptography
"""

    print()
    print("📝 Research Findings:")
    print("-" * 80)
    print(research_findings)
    print("-" * 80)
    print()
    print("🚀 Starting section writing workflow...")
    print("=" * 80)
    print()

    try:
        # Run the agent
        result = await agent.run(research_findings)

        print()
        print("=" * 80)
        print("✅ Section Writing Completed!")
        print("=" * 80)
        print()
        print("📄 Generated Section:")
        print("-" * 80)
        print(result)
        print("-" * 80)
        print()

        # Save to file
        output_file = "section_writer_output.md"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("# Quantum Computing: Current State and Future Prospects\n\n")
            f.write(result)

        print(f"💾 Section saved to: {output_file}")

    except Exception as e:
        print()
        print("=" * 80)
        print(f"❌ Error: {str(e)}")
        print("=" * 80)
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
