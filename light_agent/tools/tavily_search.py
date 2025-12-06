"""Tavily Search Tool - Web search powered by Tavily API."""

from typing import Optional
from pydantic import Field
from tavily import AsyncTavilyClient

from light_agent.core.tool import AsyncTool, ToolResult
from light_agent.core.registry import TOOL


@TOOL.register_module(name="tavily_search")
class TavilySearchTool(AsyncTool):
    """
    Tavily search tool for web search.

    Features:
    - AI-optimized search results
    - Raw content extraction
    - Advanced search depth
    """

    name: str = "tavily_search"
    description: str = "Search the web for information using Tavily. Returns relevant web pages with titles, URLs, and content snippets. Use this when you need current information from the internet."
    parameters: dict = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query",
            },
            "max_results": {
                "type": "integer",
                "description": "Maximum number of results to return (default: 5)",
                "default": 5,
            },
        },
        "required": ["query"],
    }

    api_key: str = Field(description="Tavily API key")
    _client: Optional[AsyncTavilyClient] = None

    class Config:
        arbitrary_types_allowed = True
        underscore_attrs_are_private = True

    def __init__(self, api_key: str, **kwargs):
        """Initialize Tavily search tool."""
        super().__init__(api_key=api_key, **kwargs)
        self._client = AsyncTavilyClient(api_key=api_key)

    async def forward(self, query: str, max_results: int = 5) -> ToolResult:
        """
        Execute Tavily search.

        Args:
            query: Search query
            max_results: Max results to return

        Returns:
            ToolResult with search results
        """
        try:
            # Call Tavily API
            response = await self._client.search(
                query=query,
                max_results=max_results,
                include_raw_content=True,
                search_depth="advanced",
            )

            # Format results
            results = []
            for result in response.get("results", []):
                results.append(
                    {
                        "title": result.get("title", ""),
                        "url": result.get("url", ""),
                        "content": result.get("content", ""),
                        "raw_content": result.get("raw_content", "")[:500],  # Limit length
                    }
                )

            # Format output
            output_lines = [f"Found {len(results)} results for '{query}':\n"]
            for i, r in enumerate(results, 1):
                output_lines.append(f"{i}. {r['title']}")
                output_lines.append(f"   URL: {r['url']}")
                output_lines.append(f"   Content: {r['content'][:200]}...")
                output_lines.append("")

            output = "\n".join(output_lines)

            return ToolResult(output=output)

        except Exception as e:
            return ToolResult(output=None, error=f"Tavily search failed: {str(e)}")
