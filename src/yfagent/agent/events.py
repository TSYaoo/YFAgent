from dataclasses import dataclass
@dataclass
class AgentEvent:
    agent: str
    phase: str
    payload: dict
