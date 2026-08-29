from dataclasses import dataclass
@dataclass
class PromptContext:
    agent_name: str
    max_turns: int = 12
    subagent_enabled: bool = True
    memory_enabled: bool = True
    mcp_enabled: bool = False
