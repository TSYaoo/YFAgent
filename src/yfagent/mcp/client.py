from __future__ import annotations
import json
import os
import subprocess
from .config import MCPServerConfig

class MCPClient:
    """通过 JSON Lines stdio 协议连接外部程序的 MCP 客户端。"""
    def __init__(self, server: MCPServerConfig):
        self.server = server
        self.process: subprocess.Popen | None = None
        self.connected = False

    def connect(self):
        if self.connected: return self
        if not self.server.command: raise ValueError(f"MCP 服务 {self.server.name} 未配置 command")
        env = os.environ.copy(); env.update(self.server.env); env.setdefault("PYTHONIOENCODING", "utf-8")
        self.process = subprocess.Popen([self.server.command, *self.server.args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", cwd=self.server.cwd, env=env, bufsize=1)
        self.connected = True
        return self

    def _request(self, method: str, params: dict | None = None):
        if not self.process or self.process.poll() is not None: self.connect()
        request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
        self.process.stdin.write(json.dumps(request, ensure_ascii=False) + "\n"); self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line: raise RuntimeError(f"MCP 服务 {self.server.name} 未返回结果")
        response = json.loads(line)
        if response.get("error"): raise RuntimeError(str(response["error"]))
        return response.get("result", response)

    def list_tools(self):
        result = self._request("tools/list")
        return result.get("tools", result if isinstance(result, list) else [])

    def call_tool(self, name: str, arguments: dict):
        result = self._request("tools/call", {"name": name, "arguments": arguments})
        if isinstance(result, dict) and "content" in result:
            return "\n".join(str(item.get("text", item)) for item in result["content"])
        return result

    def close(self):
        if self.process and self.process.poll() is None: self.process.terminate()
        self.connected = False
