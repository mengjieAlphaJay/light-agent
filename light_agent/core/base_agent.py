"""
Base Agent implementation - The core of Light Agent Framework.

Design Philosophy (inspired by Skywork):
1. Configuration-driven: Prompt templates define agent behavior
2. Tool injection: Tools passed as parameters, not hardcoded
3. Async-native: Full async/await implementation
4. Minimal subclass code: Most agents just need prompts + tools
5. Unified Callable: Agent/Workflow/Tool all implement __call__

Key Concepts:
- Agent = Prompts + Tools + Model + ReAct/Workflow
- Two modes: "react" (dynamic) or "workflow" (structured)
- Everything is callable: Tool/Agent/Workflow can be nested
"""

import asyncio
from typing import Any, Optional, List
from jinja2 import Template

from light_agent.core.message import ChatMessage, ToolCall
from light_agent.core.tool import AsyncTool, ToolResult
from light_agent.models.base import BaseModel as BaseModelInterface


class BaseAgent:
    """
    Base Agent implementing ReAct and Workflow modes.

    Two Modes:
    1. ReAct mode: Dynamic reasoning and acting loop
    2. Workflow mode: Structured execution of predefined nodes

    Design:
    - Prompts are templates (Jinja2) loaded from config
    - Tools/Agents/Workflows can all be used as callables
    - Implements __call__ to be used as a callable itself

    Example (ReAct):
        agent = BaseAgent(
            mode="react",
            tools=[SearchTool(), CalculatorTool()],
            model=OpenAIModel(...),
            system_prompt="You are a helpful assistant...",
        )
        result = await agent.run("What is 2+2?")

    Example (Workflow):
        agent = BaseAgent(
            mode="workflow",
            workflow=Workflow([tool1, agent2, tool3]),
        )
        result = await agent.run(task)
    """

    def __init__(
        self,
        tools: Optional[List[Any]] = None,
        model: Optional[BaseModelInterface] = None,
        system_prompt: str = "",
        task_prompt: Optional[str] = None,
        max_steps: int = 10,
        name: str = "base_agent",
        verbose: bool = True,
        mode: str = "react",
        workflow: Optional["Workflow"] = None,
        reasoning_logger: Optional[Any] = None,
    ):
        """
        Initialize agent.

        Args:
            tools: List of available callables (Tool/Agent/Workflow)
            model: LLM model (required for react mode)
            system_prompt: System prompt template
            task_prompt: Task-specific prompt template
            max_steps: Maximum ReAct steps
            name: Agent name
            verbose: Whether to print logs
            mode: Execution mode - "react" or "workflow"
            workflow: Workflow definition (for workflow mode)
            reasoning_logger: Optional ReasoningLogger for structured logging
        """
        self.mode = mode
        self.workflow = workflow
        self.model = model
        self.system_prompt_template = system_prompt
        self.task_prompt_template = task_prompt or "{{task}}"
        self.max_steps = max_steps
        self.name = name
        self.verbose = verbose
        self.reasoning_logger = reasoning_logger

        # Register callables (tools, agents, workflows)
        self.callables = {}
        if tools:
            for item in tools:
                self._register_callable(item)

        # Runtime state
        self.messages: list[ChatMessage] = []
        self.step_count = 0

    @classmethod
    def from_config(
        cls,
        model_id: str = "gpt-4o-mini",
        temperature: float = 0.7,
        max_steps: int = 10,
        verbose: bool = True,
        **kwargs
    ):
        """
        Create agent from environment variables (simplified initialization).

        This method automatically loads API keys from .env file and creates
        an OpenAI-compatible model. Subclasses can override this method to
        add custom configuration logic.

        Args:
            model_id: Model name (e.g., "gpt-4o-mini", "gpt-4")
            temperature: Model temperature (0.0-1.0)
            max_steps: Maximum ReAct steps
            verbose: Whether to print logs
            **kwargs: Additional arguments passed to __init__

        Returns:
            Agent instance with model configured from environment

        Raises:
            ValueError: If OPENAI_API_KEY not found in environment

        Example:
            # Simple usage - just specify model name
            agent = MyAgent.from_config(model_id="gpt-4o-mini")

            # With custom temperature
            agent = MyAgent.from_config(
                model_id="gpt-4",
                temperature=0.3,
                max_steps=20
            )

        Environment Variables:
            OPENAI_API_KEY: Required - API key for OpenAI-compatible service
            OPENAI_API_BASE_URL: Optional - API base URL (alternative)
            OPENAI_BASE_URL: Optional - API base URL (fallback)
        """
        from light_agent.llm import LLMConfig, create_openai_model

        config = LLMConfig.from_env(
            default_model=model_id,
            model_id=model_id,
            model_env_vars=(),
        )
        model = create_openai_model(config, temperature=temperature)

        # Create agent instance
        return cls(
            model=model,
            max_steps=max_steps,
            verbose=verbose,
            **kwargs
        )

    def _register_callable(self, item: Any):
        """Register a callable (Tool/Agent/Workflow)."""
        if hasattr(item, 'name'):
            name = item.name
        elif isinstance(item, BaseAgent):
            name = f"agent_{item.name}"
        else:
            name = f"callable_{id(item)}"

        self.callables[name] = item

    @property
    def tools(self):
        """Backward compatibility: tools property."""
        return self.callables

    def _log(self, message: str, level: str = "INFO"):
        """Log message if verbose."""
        if self.verbose:
            print(f"[{self.name}] {level}: {message}")

    def _render_system_prompt(self) -> str:
        """Render system prompt with tools."""
        template = Template(self.system_prompt_template)
        return template.render(
            tools=self.tools,
            tool_descriptions=self._format_tool_descriptions(),
        )

    def _render_task_prompt(self, task: str) -> str:
        """Render task prompt."""
        template = Template(self.task_prompt_template)
        return template.render(task=task)

    def _format_tool_descriptions(self) -> str:
        """Format tool descriptions for prompt."""
        lines = []
        for tool in self.tools.values():
            lines.append(f"- {tool.name}: {tool.description}")
            lines.append(f"  Parameters: {tool.parameters}")
        return "\n".join(lines)

    async def __call__(self, task: str | dict) -> str:
        """
        Make agent callable. Can be used by other agents/workflows.

        Args:
            task: Task description (str) or context (dict)

        Returns:
            Result string
        """
        if isinstance(task, dict):
            task = task.get("task", str(task))
        return await self.run(task)

    async def run(self, task: str) -> str:
        """
        Run agent based on mode.

        Args:
            task: Task description

        Returns:
            Final answer
        """
        self._log(f"Starting task: {task}")

        if self.mode == "react":
            return await self._run_react(task)
        elif self.mode == "workflow":
            return await self._run_workflow(task)
        else:
            raise ValueError(f"Unknown mode: {self.mode}")

    async def _run_react(self, task: str) -> str:
        """Run agent in ReAct mode."""
        # Initialize messages
        self.messages = [
            ChatMessage(role="system", content=self._render_system_prompt()),
            ChatMessage(role="user", content=self._render_task_prompt(task)),
        ]
        self.step_count = 0

        # ReAct loop
        while self.step_count < self.max_steps:
            self.step_count += 1
            self._log(f"Step {self.step_count}/{self.max_steps}")

            # Think: Get LLM response
            response = await self._think()

            # Check if final answer
            if response.tool_calls is None or len(response.tool_calls) == 0:
                # No tool calls = final answer
                final_answer = response.content or "No answer provided"
                self._log(f"Final answer: {final_answer}")
                return final_answer

            # Act: Execute tool calls
            tool_results = await self._act(response.tool_calls)

            # Check if final_answer was called
            for i, tool_call in enumerate(response.tool_calls):
                if tool_call.name == "final_answer" and tool_results[i].success:
                    # Final answer tool executed successfully
                    final_answer = tool_results[i].output
                    self._log(f"Final answer: {final_answer}")
                    return str(final_answer)

            # Observe: Add results to messages
            await self._observe(response, tool_results)

        # Max steps reached
        self._log("Max steps reached without final answer")
        return "Agent stopped due to max steps limit."

    async def _think(self) -> ChatMessage:
        """
        Think step: Get LLM response.

        Returns:
            ChatMessage with content or tool calls
        """
        self._log("Thinking...")

        # Call LLM
        response = await self.model.generate(
            messages=self.messages,
            tools=list(self.tools.values()),
        )

        # Log reasoning to file (structured)
        if self.reasoning_logger and response.content:
            await self.reasoning_logger.log_reasoning_step(
                step_num=self.step_count,
                thought=response.content[:500]  # 限制长度
            )

        # Log response to stdout (verbose)
        if response.tool_calls:
            self._log(f"Planning to call {len(response.tool_calls)} tools")
            for tc in response.tool_calls:
                self._log(f"  - {tc.name}({tc.arguments})")
        else:
            self._log(f"Response: {response.content[:100]}...")

        return response

    async def _act(self, tool_calls: list[ToolCall]) -> list[ToolResult]:
        """
        Act step: Execute tool calls (concurrently).

        Args:
            tool_calls: List of tool calls to execute

        Returns:
            List of tool results
        """
        self._log(f"Executing {len(tool_calls)} tools...")

        # Execute tools concurrently
        tasks = [self._execute_tool(tc) for tc in tool_calls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Handle exceptions
        tool_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                tool_results.append(
                    ToolResult(
                        output=None,
                        error=f"Tool execution failed: {str(result)}",
                    )
                )
                self._log(f"Tool {tool_calls[i].name} failed: {result}", level="ERROR")

                # Log to file
                if self.reasoning_logger:
                    await self.reasoning_logger.log_tool_call(
                        tool_name=tool_calls[i].name,
                        args=tool_calls[i].arguments,
                        result_summary=f"ERROR: {str(result)[:200]}"
                    )
            else:
                tool_results.append(result)
                status = "✓" if result.success else "✗"
                self._log(f"{status} {tool_calls[i].name}: {str(result.output)[:100]}...")

                # Log to file (简化结果摘要)
                if self.reasoning_logger:
                    result_summary = str(result.output)[:300] if result.success else f"ERROR: {result.error[:200]}"
                    await self.reasoning_logger.log_tool_call(
                        tool_name=tool_calls[i].name,
                        args=tool_calls[i].arguments,
                        result_summary=result_summary
                    )

        return tool_results

    async def _execute_tool(self, tool_call: ToolCall) -> ToolResult:
        """Execute a single tool call."""
        tool_name = tool_call.name

        # Check if tool exists
        if tool_name not in self.tools:
            return ToolResult(
                output=None,
                error=f"Tool '{tool_name}' not found. Available tools: {list(self.tools.keys())}",
            )

        # Get tool
        tool = self.tools[tool_name]

        # Execute tool
        try:
            result = await tool.forward(**tool_call.arguments)
            return result
        except Exception as e:
            return ToolResult(output=None, error=f"Tool execution error: {str(e)}")

    async def _observe(
        self, assistant_message: ChatMessage, tool_results: list[ToolResult]
    ):
        """
        Observe step: Add assistant message and tool results to conversation.

        Args:
            assistant_message: Assistant's message with tool calls
            tool_results: Results from tool executions
        """
        # Add assistant message
        self.messages.append(assistant_message)

        # Add tool results
        if assistant_message.tool_calls:
            for tool_call, result in zip(assistant_message.tool_calls, tool_results):
                # Format tool result as string
                if result.success:
                    if result.structured_output:
                        structured_lines = [f"Tool '{tool_call.name}' structured result:"]

                        for key, value in result.structured_output.items():
                            if key == "preview_works" and isinstance(value, list):
                                structured_lines.append(f"- preview_works_count: {len(value)}")
                                continue
                            structured_lines.append(f"- {key}: {value}")

                        if result.display_text:
                            structured_lines.append("")
                            structured_lines.append("Display text:")
                            structured_lines.append(result.display_text)

                        content = "\n".join(structured_lines)
                    elif result.display_text:
                        content = result.display_text
                    else:
                        content = str(result.output)
                else:
                    content = f"Error: {result.error}"

                self.messages.append(
                    ChatMessage(
                        role="tool",
                        content=content,
                        tool_call_id=tool_call.id,
                        name=tool_call.name,
                    )
                )

        self._log(f"Observation added. Total messages: {len(self.messages)}")

    async def _run_workflow(self, task: str) -> str:
        """Run agent in Workflow mode."""
        if not self.workflow:
            raise ValueError("Workflow mode requires a workflow definition")

        self._log("Running in workflow mode")
        result = await self.workflow(task)
        return str(result)


class Workflow:
    """
    Workflow definition for structured execution.

    Simple workflow that executes nodes in sequence or parallel.
    Nodes can be Tools, Agents, or other Workflows.
    """

    def __init__(
        self,
        nodes: List[Any],
        flow: str = "sequential",
        name: str = "workflow"
    ):
        """
        Initialize workflow.

        Args:
            nodes: List of callable nodes (Tool/Agent/Workflow)
            flow: Execution flow - "sequential" or "parallel"
            name: Workflow name
        """
        self.nodes = nodes
        self.flow = flow
        self.name = name

    async def __call__(self, input_data: str | dict) -> str:
        """Execute workflow."""
        if self.flow == "sequential":
            return await self._run_sequential(input_data)
        elif self.flow == "parallel":
            return await self._run_parallel(input_data)
        else:
            raise ValueError(f"Unknown flow type: {self.flow}")

    async def _run_sequential(self, input_data: str | dict) -> str:
        """Run nodes sequentially."""
        result = input_data
        for i, node in enumerate(self.nodes):
            print(f"[{self.name}] Executing node {i+1}/{len(self.nodes)}")

            # Call the node
            if isinstance(result, dict):
                result = await node(result)
            else:
                result = await node(result)

        return str(result)

    async def _run_parallel(self, input_data: str | dict) -> str:
        """Run nodes in parallel."""
        print(f"[{self.name}] Executing {len(self.nodes)} nodes in parallel")

        tasks = [node(input_data) for node in self.nodes]
        results = await asyncio.gather(*tasks)

        # Merge results (simple concatenation for now)
        merged = "\n\n---\n\n".join(str(r) for r in results)
        return merged
