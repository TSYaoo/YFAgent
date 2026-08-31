from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
from collections import deque

from ..errors import MCPError
from .config import MCPServerConfig


class MCPClient:
    """通过 JSON Lines stdio 与外部工具程序通信。"""

    def __init__(self, server: MCPServerConfig):
        self.server = server
        self.process: subprocess.Popen | None = None
        self.connected = False
        self._request_id = 0
        self._lock = threading.Lock()
        self._responses: queue.Queue[dict] = queue.Queue()
        self._stderr_tail = deque(maxlen=20)

    def connect(self) -> "MCPClient":
        if self.connected and self.process and self.process.poll() is None:
            return self
        if not self.server.command:
            raise MCPError(f"MCP 服务 {self.server.name} 未配置 command", code="MCP_CONFIG_ERROR")
        env = os.environ.copy()
        env.update(self.server.env)
        env.setdefault("PYTHONIOENCODING", "utf-8")
        try:
            self.process = subprocess.Popen(
                [self.server.command, *self.server.args],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=self.server.cwd,
                env=env,
                bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError as exc:
            raise MCPError(f"MCP 服务 {self.server.name} 启动失败：{exc}", code="MCP_START_FAILED") from exc
        self.connected = True
        threading.Thread(target=self._read_stdout, daemon=True).start()
        threading.Thread(target=self._read_stderr, daemon=True).start()
        return self

    def _read_stdout(self) -> None:
        assert self.process and self.process.stdout
        for line in self.process.stdout:
            try:
                self._responses.put(json.loads(line))
            except json.JSONDecodeError:
                self._stderr_tail.append(f"无法解析响应：{line.rstrip()}")

    def _read_stderr(self) -> None:
        assert self.process and self.process.stderr
        for line in self.process.stderr:
            self._stderr_tail.append(line.rstrip())

    def _request(self, method: str, params: dict | None = None):
        with self._lock:
            self.connect()
            assert self.process and self.process.stdin
            self._request_id += 1
            request_id = self._request_id
            request = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}}
            try:
                self.process.stdin.write(json.dumps(request, ensure_ascii=False) + "\n")
                self.process.stdin.flush()
                while True:
                    response = self._responses.get(timeout=self.server.timeout_seconds)
                    if response.get("id") == request_id:
                        break
            except queue.Empty as exc:
                detail = "; ".join(self._stderr_tail)
                raise MCPError(f"MCP 服务 {self.server.name} 请求超时。{detail}", code="MCP_TIMEOUT") from exc
            except (OSError, BrokenPipeError) as exc:
                raise MCPError(f"MCP 服务 {self.server.name} 通信失败：{exc}", code="MCP_IO_ERROR") from exc
            if response.get("error"):
                raise MCPError(str(response["error"]), code="MCP_TOOL_ERROR")
            return response.get("result", response)

    def list_tools(self) -> list[dict]:
        result = self._request("tools/list")
        return result.get("tools", result if isinstance(result, list) else [])

    def call_tool(self, name: str, arguments: dict):
        result = self._request("tools/call", {"name": name, "arguments": arguments})
        if isinstance(result, dict) and "content" in result:
            return "\n".join(str(item.get("text", item)) for item in result["content"])
        return result

    def close(self) -> None:
        process = self.process
        self.connected = False
        if not process or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()