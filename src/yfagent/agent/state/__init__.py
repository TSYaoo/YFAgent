from typing import TypedDict
from .base_state import BaseState
from .chat_state import ChatState
from .research_state import ResearchState
from .markdown_state import MarkdownState
from .review_state import ReviewState
class AgentState(TypedDict, total=False):
    query: str
    agent: str
    messages: list
    result: str
class TodoItem(TypedDict):
    title: str
    completed: bool
