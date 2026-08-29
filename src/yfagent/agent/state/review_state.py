from typing import TypedDict
class ReviewState(TypedDict, total=False):
    target: str
    issues: list[str]
    suggestions: list[str]
