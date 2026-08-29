from typing import TypedDict
class MarkdownState(TypedDict, total=False):
    query: str
    outline: list[str]
    content: str
    output_path: str
