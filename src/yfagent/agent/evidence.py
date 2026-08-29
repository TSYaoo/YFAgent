from dataclasses import dataclass
@dataclass
class Evidence:
    claim: str
    source: str
    excerpt: str = ""
