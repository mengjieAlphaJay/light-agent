"""Registry for agents and tools (inspired by Skywork's design).

Enhanced with function registration support.
"""

import inspect
from typing import Any, Type, Callable, get_type_hints


class Registry:
    """
    Simple registry for managing agents/tools.

    Supports both class and function registration.

    Usage (Class):
        AGENT = Registry("agent")

        @AGENT.register_module(name="general_agent")
        class GeneralAgent(BaseAgent):
            pass

        # Later:
        agent_cls = AGENT.get("general_agent")

    Usage (Function - NEW):
        TOOL = Registry("tool")

        @TOOL.register_function(description="Search papers")
        async def search_papers(query: str, limit: int = 10):
            '''Search academic papers'''
            return results
    """

    def __init__(self, name: str):
        self.name = name
        self._registry: dict[str, Type] = {}

    def register_module(self, name: str | None = None, force: bool = False):
        """
        Decorator to register a class module.

        Args:
            name: Module name (defaults to class name)
            force: Whether to overwrite existing registration
        """

        def decorator(cls: Type) -> Type:
            module_name = name or cls.__name__
            if module_name in self._registry and not force:
                raise KeyError(f"{module_name} already registered in {self.name}")
            self._registry[module_name] = cls
            return cls

        return decorator

    def register_function(
        self,
        name: str | None = None,
        description: str | None = None,
        parameters: dict | None = None,
        force: bool = False,
        instance: Any = None
    ):
        """
        Decorator to register a function or method as a tool (ENHANCED).

        Automatically extracts parameters from function signature and creates
        an AsyncTool wrapper class. Supports both standalone functions and class methods.

        Args:
            name: Tool name (defaults to function name)
            description: Tool description (defaults to docstring)
            parameters: Parameter JSON schema (defaults to auto-extracted)
            force: Whether to overwrite existing registration
            instance: Class instance for method binding (optional, auto-detected)

        Example (Function):
            @TOOL.register_function(description="Fetch papers")
            async def fetch_works(keywords: str, limit: int = 100):
                '''Fetch academic papers from OpenAlex'''
                return {"total": 50, "works": [...]}

        Example (Method):
            class Tools:
                @TOOL.register_function(description="Fetch papers")
                async def fetch_works(self, keywords: str, limit: int = 100):
                    return await self._extractor.fetch(...)

        The function will be automatically wrapped as an AsyncTool with:
        - name: "fetch_works"
        - description: "Fetch papers"
        - parameters: auto-extracted from signature (self is excluded)
        """
        def decorator(func: Callable) -> Callable:
            # 1. Determine tool name
            tool_name = name or func.__name__

            # 2. Determine description
            tool_description = description or func.__doc__ or f"Function {tool_name}"
            tool_description = tool_description.strip()

            # 3. Check if this is a method (has 'self' parameter)
            sig = inspect.signature(func)
            params = list(sig.parameters.keys())
            is_method = len(params) > 0 and params[0] in ('self', 'cls')

            # 4. Extract parameters schema (excluding self/cls)
            tool_parameters = parameters or extract_parameters_from_function(func)

            # 5. Create AsyncTool wrapper class
            wrapper_class = self._create_tool_wrapper(
                tool_name=tool_name,
                func=func,
                description=tool_description,
                parameters=tool_parameters,
                is_method=is_method,
                bound_instance=instance
            )

            # 6. Register wrapper class
            if tool_name in self._registry and not force:
                raise KeyError(f"{tool_name} already registered in {self.name}")
            self._registry[tool_name] = wrapper_class

            # 7. Return original function (for testing/direct use)
            # Store metadata for potential later binding
            func._tool_registered = True
            func._tool_name = tool_name
            func._tool_wrapper_class = wrapper_class

            return func

        return decorator

    def _create_tool_wrapper(
        self,
        tool_name: str,
        func: Callable,
        description: str,
        parameters: dict,
        is_method: bool = False,
        bound_instance: Any = None
    ) -> Type:
        """
        Dynamically create an AsyncTool wrapper class for a function or method.

        This class will be registered in the registry and instantiated by agents.

        Args:
            tool_name: Tool name
            func: Original async function or method
            description: Tool description
            parameters: Parameter JSON schema
            is_method: Whether func is a class method
            bound_instance: Pre-bound instance for methods

        Returns:
            AsyncTool wrapper class
        """
        from pydantic import Field
        from light_agent.core.tool import AsyncTool, ToolResult

        # Use closure to capture variables
        _func = func
        _tool_name = tool_name
        _description = description
        _parameters = parameters
        _is_method = is_method
        _bound_instance = bound_instance

        # Dynamically create wrapper class
        class FunctionToolWrapper(AsyncTool):
            """Dynamically generated tool wrapper for function/method."""

            # AsyncTool required fields
            name: str = Field(default=_tool_name)
            description: str = Field(default=_description)
            parameters: dict = Field(default=_parameters)

            # Instance binding for methods
            _instance: Any = None

            class Config:
                arbitrary_types_allowed = True
                underscore_attrs_are_private = True

            def __init__(self, instance: Any = None, **kwargs):
                """
                Initialize wrapper.

                Args:
                    instance: Class instance for method binding (optional)
                """
                super().__init__(**kwargs)
                # Use provided instance or pre-bound instance
                self._instance = instance or _bound_instance

            async def forward(self, **kwargs) -> ToolResult:
                """Execute the wrapped function/method."""
                try:
                    # Call function/method
                    if _is_method:
                        if self._instance is None:
                            raise ValueError(
                                f"Tool '{_tool_name}' is a method but no instance was provided. "
                                f"Initialize with: {_tool_name.title()}Tool(instance=your_instance)"
                            )
                        # Call as method: func(instance, **kwargs)
                        result = await _func(self._instance, **kwargs)
                    else:
                        # Call as function: func(**kwargs)
                        result = await _func(**kwargs)

                    # Auto-wrap result as ToolResult
                    if isinstance(result, ToolResult):
                        return result
                    else:
                        tool_result = ToolResult(output=result)

                        if isinstance(result, str):
                            tool_result.display_text = result

                        if _is_method and self._instance is not None and hasattr(self._instance, "get_last_result"):
                            last_result = self._instance.get_last_result()
                            if isinstance(last_result, dict):
                                tool_result.structured_output = last_result

                                artifacts = {
                                    key: value for key, value in last_result.items()
                                    if isinstance(value, str)
                                    and (
                                        key.endswith("_file")
                                        or key.endswith("_dir")
                                        or key.endswith("_path")
                                    )
                                }
                                if artifacts:
                                    tool_result.artifacts = artifacts

                                metadata = {
                                    key: value for key, value in last_result.items()
                                    if key in {
                                        "data_source",
                                        "execution_time",
                                        "works_count",
                                        "cache_key",
                                    }
                                }
                                if metadata:
                                    tool_result.metadata = metadata

                        return tool_result

                except Exception as e:
                    return ToolResult(output=None, error=f"Tool execution error: {str(e)}")

        # Set class name for debugging
        FunctionToolWrapper.__name__ = f"{tool_name}_Tool"
        FunctionToolWrapper.__qualname__ = f"{tool_name}_Tool"

        return FunctionToolWrapper

    def get(self, name: str) -> Type:
        """Get registered module by name."""
        if name not in self._registry:
            raise KeyError(f"{name} not found in {self.name} registry")
        return self._registry[name]

    def build(self, cfg: dict) -> Any:
        """Build module from config dict."""
        if "type" not in cfg:
            raise KeyError("Config must contain 'type' field")
        module_type = cfg.pop("type")
        cls = self.get(module_type)
        return cls(**cfg)

    def list_modules(self) -> list[str]:
        """List all registered module names."""
        return list(self._registry.keys())


# ==================== Helper Functions ====================

def extract_parameters_from_function(func: Callable) -> dict:
    """
    Automatically extract JSON Schema from function signature.

    Inspects function parameters and type hints to generate JSON Schema
    compatible with OpenAI function calling format.

    Args:
        func: Async function to extract parameters from

    Returns:
        JSON Schema dict with type, properties, and required fields

    Example:
        async def fetch_works(
            keywords: str,
            limit: int = 100,
            is_oa: bool = False
        ):
            pass

        # Generates:
        {
            "type": "object",
            "properties": {
                "keywords": {"type": "string", "description": "..."},
                "limit": {"type": "integer", "default": 100, "description": "..."},
                "is_oa": {"type": "boolean", "default": False, "description": "..."}
            },
            "required": ["keywords"]
        }
    """
    sig = inspect.signature(func)
    type_hints = get_type_hints(func)

    properties = {}
    required = []

    for param_name, param in sig.parameters.items():
        # Skip self/cls parameters
        if param_name in ('self', 'cls'):
            continue

        # Get type hint
        param_type = type_hints.get(param_name, Any)

        # Convert to JSON Schema type
        json_type = _python_type_to_json_type(param_type)

        # Build property definition
        prop = {"type": json_type}

        # Extract description from docstring (simplified)
        if func.__doc__:
            prop["description"] = f"Parameter {param_name}"

        # Handle default values
        if param.default != inspect.Parameter.empty:
            prop["default"] = param.default
        else:
            required.append(param_name)

        properties[param_name] = prop

    return {
        "type": "object",
        "properties": properties,
        "required": required
    }


def _python_type_to_json_type(python_type: Type) -> str:
    """
    Convert Python type to JSON Schema type.

    Args:
        python_type: Python type annotation

    Returns:
        JSON Schema type string

    Mappings:
        str -> "string"
        int -> "integer"
        float -> "number"
        bool -> "boolean"
        list -> "array"
        dict -> "object"
        Optional[T] -> type of T
    """
    type_mapping = {
        str: "string",
        int: "integer",
        float: "number",
        bool: "boolean",
        list: "array",
        dict: "object",
    }

    # Handle Optional[T] and other generic types
    if hasattr(python_type, '__origin__'):
        if python_type.__origin__ is type(None):
            return "null"
        origin = python_type.__origin__
        return type_mapping.get(origin, "string")

    # Handle basic types
    return type_mapping.get(python_type, "string")


# ==================== Global Registries ====================

# Global registries
AGENT = Registry("agent")
TOOL = Registry("tool")
MODEL = Registry("model")
