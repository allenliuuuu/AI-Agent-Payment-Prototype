"""
ToolRegistry — the agent always calls tools through here.
Tools are registered by name; the agent never imports tool classes directly.
"""
from agent.errors import ToolExecutionError, AgentError
from .base import BaseTool


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def execute(self, name: str, input_data: dict) -> dict:
        tool = self._tools.get(name)
        if tool is None:
            raise ToolExecutionError(name, f"Tool '{name}' is not registered.")
        try:
            return tool.execute(input_data)
        except AgentError:
            raise  # all structured agent errors pass through unchanged
        except Exception as exc:
            raise ToolExecutionError(name, str(exc)) from exc

    def list_tools(self) -> list[dict]:
        return [
            {"name": t.name, "description": t.description}
            for t in self._tools.values()
        ]
