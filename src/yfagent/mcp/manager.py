from langchain_core.tools import StructuredTool
from pydantic import Field, create_model
from .client import MCPClient
from .config import MCPServerConfig

class MCPManager:
    def __init__(self, config=None): self.config=config or {}; self.clients={}
    def discover_tools(self):
        result=[]
        if not self.config.get("enabled", False): return result
        for raw in self.config.get("servers", []):
            try:
                server=MCPServerConfig.from_dict(raw); client=MCPClient(server).connect(); self.clients[server.name]=client
                for spec in client.list_tools():
                    name=spec.get("name", "mcp_tool"); description=spec.get("description", f"MCP 服务 {server.name} 的工具")
                    schema_spec=spec.get("inputSchema", {}) or {}; properties=schema_spec.get("properties", {}); required=set(schema_spec.get("required", []))
                    fields={key: (str, ... if key in required else Field(default="")) for key in properties}
                    args_schema=create_model(f"{server.name}_{name}_Args", **fields) if fields else None
                    def invoke(name=name, client=client, **kwargs): return client.call_tool(name, kwargs)
                    result.append(StructuredTool.from_function(invoke, name=f"{server.name}_{name}", description=description, args_schema=args_schema))
            except Exception:
                continue
        return result
    def close(self):
        for client in self.clients.values(): client.close()
