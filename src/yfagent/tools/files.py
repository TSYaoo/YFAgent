from langchain_core.tools import tool

@tool
def read_text_file(path: str) -> str:
    """读取项目内文本文件。"""
    try:
        return open(path, encoding="utf-8").read()
    except Exception as exc:
        return f"读取失败：{exc}"
