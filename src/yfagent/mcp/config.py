from dataclasses import dataclass, field
@dataclass
class MCPServerConfig:
    name: str
    command: str = ""
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    cwd: str | None = None
    timeout_seconds: int = 30

    @classmethod
    def from_dict(cls, value: dict):
        return cls(name=value.get("name", "mcp"), command=value.get("command", ""), args=value.get("args") or [], env=value.get("env") or {}, cwd=value.get("cwd"), timeout_seconds=int(value.get("timeout_seconds", 30)))
