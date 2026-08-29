from .search import web_search
from .files import read_text_file
from .todo import create_todo
from .markdown import write_markdown
from .image import inspect_image
from ..config import load_config
from ..mcp import MCPManager

def get_tools(agent_name, root, disabled=None):
    disabled = disabled or set()
    tools = [x for x in [web_search, read_text_file, create_todo, write_markdown, inspect_image] if x.name not in disabled]
    try:
        tools.extend(x for x in MCPManager(load_config(root).get("mcp", {})).discover_tools() if x.name not in disabled)
    except Exception as exc:
        # MCP 服务不可用时保留内置工具，避免整个任务中断。
        _ = exc
    return tools
