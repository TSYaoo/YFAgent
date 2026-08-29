from langchain_core.tools import tool

@tool
def create_todo(items: list[str]) -> str:
    """创建任务清单。"""
    return "\n".join(f"- [ ] {item}" for item in items)
