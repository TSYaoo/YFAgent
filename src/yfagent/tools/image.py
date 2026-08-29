from langchain_core.tools import tool

@tool
def inspect_image(path: str) -> str:
    """读取图片路径并返回待分析提示。"""
    return f"图片已准备分析：{path}"
