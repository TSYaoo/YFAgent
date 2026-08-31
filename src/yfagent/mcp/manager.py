from __future__ import annotations

from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import Field, create_model

from .client import MCPClient
from .config import MCPServerConfig


_JSON_TYPES = {"string": str, "integer": int, "number": float, "boolean": bool, "array": list, "object": dict}


class MCPManager:
    """管理一个会话中的 MCP 外部进程和工具缓存。"""

    def __init__(self, config=None):
        self.config = config or {}
        self.clients: dict[str, MCPClient] = {}
        self.errors: list[dict[str, str]] = []
        self._tools: list[StructuredTool] | None = None

    def discover_tools(self) -> list[StructuredTool]:
        if self._tools is not None:
            return list(self._tools)
        self._tools = []
        if not self.config.get("enabled", False):
            return []
        for raw in self.config.get("servers", []):
            server = MCPServerConfig.from_dict(raw)
            client = MCPClient(server)
            try:
                client.connect()
                specifications = client.list_tools()
                self.clients[server.name] = client
                for specification in specifications:
                    self._tools.append(self._convert_tool(server.name, client, specification))
            except Exception as exc:
                client.close()
                self.errors.append({"server": server.name, "error": str(exc)})
        return list(self._tools)

    @staticmethod
    def _convert_tool(server_name: str, client: MCPClient, specification: dict) -> StructuredTool:
        remote_name = specification.get("name", "mcp_tool")
        description = specification.get("description", f"MCP 服务 {server_name} 的工具")
        schema = specification.get("inputSchema", {}) or {}
        properties = schema.get("properties", {})
        required = set(schema.get("required", []))
        fields: dict[str, tuple[Any, Any]] = {}
        for key, item in properties.items():
            python_type = _JSON_TYPES.get(item.get("type", "string"), str)
            default = ... if key in required else Field(default=None, description=item.get("description", ""))
            fields[key] = (python_type, default)
        args_schema = create_model(f"{server_name}_{remote_name}_Args", **fields) if fields else None

        def invoke(**kwargs):
            return client.call_tool(remote_name, kwargs)

        return StructuredTool.from_function(
            invoke,
            name=f"{server_name}_{remote_name}",
            description=description,
            args_schema=args_schema,
        )

    def close(self) -> None:
        for client in self.clients.values():
            client.close()
        self.clients.clear()
        self._tools = None