from __future__ import annotations

import atexit
from pathlib import Path

from ..config import load_config
from ..mcp import MCPManager
from .files import create_read_text_tool
from .image import create_inspect_image_tool
from .markdown import create_write_markdown_tool
from .search import web_search
from .todo import create_todo


class ToolRegistry:
    """在一个会话中复用内置工具和 MCP 外部进程。"""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.config = load_config(root)
        self.mcp_manager = MCPManager(self.config.get("mcp", {}))
        self._builtins = [web_search, create_read_text_tool(self.root), create_todo, create_write_markdown_tool(self.root), create_inspect_image_tool(self.root)]
        self._mcp_tools = self.mcp_manager.discover_tools()

    @property
    def mcp_errors(self) -> list[dict[str, str]]:
        return list(self.mcp_manager.errors)

    def get_tools(self, agent_name: str, disabled=None):
        disabled = disabled or set()
        return [tool for tool in [*self._builtins, *self._mcp_tools] if tool.name not in disabled]

    def close(self) -> None:
        self.mcp_manager.close()


_REGISTRIES: dict[str, ToolRegistry] = {}


def get_registry(root: Path) -> ToolRegistry:
    key = str(root.resolve())
    if key not in _REGISTRIES:
        _REGISTRIES[key] = ToolRegistry(root)
    return _REGISTRIES[key]


def get_tools(agent_name, root, disabled=None):
    return get_registry(Path(root)).get_tools(agent_name, disabled)


def close_registries() -> None:
    for registry in _REGISTRIES.values(): registry.close()
    _REGISTRIES.clear()


atexit.register(close_registries)