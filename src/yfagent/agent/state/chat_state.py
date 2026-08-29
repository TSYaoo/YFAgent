from typing import TypedDict
class ChatState(TypedDict, total=False):
    query: str
    response: str
