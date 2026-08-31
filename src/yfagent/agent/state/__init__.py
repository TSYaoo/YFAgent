from typing import Any, TypedDict

from .base_state import BaseState
from .chat_state import ChatState
from .markdown_state import MarkdownState
from .research_state import ResearchState
from .review_state import ReviewState


class AgentState(TypedDict, total=False):
    query: str
    requested_agent: str | None
    agent: str
    decision: dict[str, Any]
    task_result: Any


class TodoItem(TypedDict):
    title: str
    completed: bool


__all__ = [
    "AgentState", "TodoItem", "BaseState", "ChatState", "ResearchState",
    "MarkdownState", "ReviewState",
]