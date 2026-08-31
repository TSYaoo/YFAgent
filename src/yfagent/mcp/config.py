from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MCPServerConfig:
    name: str
    command: str
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    cwd: str | None = None
    timeout_seconds: int = 30

    @classmethod
    def from_dict(cls, value: dict) -> "MCPServerConfig":
        return cls(
            name=str(value.get("name", "mcp")),
            command=str(value.get("command", "")),
            args=[str(item) for item in value.get("args", [])],
            env={str(key): str(item) for key, item in value.get("env", {}).items()},
            cwd=value.get("cwd"),
            timeout_seconds=max(1, int(value.get("timeout_seconds", 30))),
        )