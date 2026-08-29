from typing import TypedDict
class SubAgentState(TypedDict, total=False):
    question: str
    messages: list
    findings: str
    tool_calls: list
