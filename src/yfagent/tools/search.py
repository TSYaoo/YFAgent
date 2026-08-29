from langchain_core.tools import tool

@tool
def web_search(query: str) -> str:
    """搜索公开网页并返回摘要。"""
    try:
        from ddgs import DDGS
        return "\n".join(f"{x.get('title','')}: {x.get('href','')}\n{x.get('body','')}" for x in DDGS().text(query, max_results=5))
    except Exception as exc:
        return f"搜索失败：{exc}"
