from dataclasses import dataclass
@dataclass
class TaskResult:
    content: str
    agent_name: str
    output_mode: str = "text"
    output_path: str | None = None
