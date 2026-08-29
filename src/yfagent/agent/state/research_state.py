from typing import TypedDict
class ResearchState(TypedDict, total=False):
    query: str
    questions: list[str]
    findings: list[dict]
    sources: list[str]
