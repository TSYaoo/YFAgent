from dataclasses import dataclass, asdict

@dataclass
class MemoryEntry:
    title: str
    content: str
    source: str = ""
    summary: str = ""
    importance: float = 0.5
    def to_dict(self): return asdict(self)
