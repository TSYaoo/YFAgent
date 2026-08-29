from dataclasses import dataclass
@dataclass
class ReportContext:
    request: str
    findings: list[dict]
    memory: str = ""
