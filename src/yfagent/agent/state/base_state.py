from typing import TypedDict, Any
class BaseState(TypedDict, total=False):
    query: str
    messages: list[Any]
    agent_name: str
    current_step: str
    result: str
