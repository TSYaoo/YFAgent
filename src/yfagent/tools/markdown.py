from langchain_core.tools import tool

@tool
def write_markdown(path: str, content: str) -> str:
    """将 Markdown 内容写入指定路径。"""
    try:
        with open(path, "w", encoding="utf-8") as file:
            file.write(content)
        return path
    except Exception as exc:
        return f"写入失败：{exc}"
