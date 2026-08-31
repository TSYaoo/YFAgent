from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import datetime


@dataclass
class MemoryEntry:
    title: str
    content: str
    source: str = ""
    summary: str = ""
    importance: float = 0.5
    metadata: dict = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    id: str = ""

    def __post_init__(self):
        self.importance = max(0.0, min(1.0, float(self.importance)))
        if not self.id:
            value = f"{self.title}\n{self.content}\n{self.source}"
            self.id = hashlib.sha256(value.encode("utf-8")).hexdigest()[:20]

    def to_dict(self) -> dict:
        return asdict(self)