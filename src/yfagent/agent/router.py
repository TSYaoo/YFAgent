import json
from ..config import load_config
from ..config.models import invoke_with_fallback
from .prompts import ROUTER_PROMPT

def route_task(root, query, state_callback=None, conversation_context=""):
    config = load_config(root)
    try:
        messages = [("system", ROUTER_PROMPT), ("human", f"历史：{conversation_context}\n当前请求：{query}")]
        if state_callback: state_callback("before_llm", {"message_count": 2, "current_step": "routing"})
        response = invoke_with_fallback(config, "router", messages)
        if state_callback: state_callback("after_llm", {"message_count": 3, "current_step": "routing", "content": str(response.content), "record_content": True})
        data = json.loads(str(response.content)[str(response.content).find("{"):str(response.content).rfind("}")+1])
        if data.get("agent") in {"chat", "research", "markdown", "review"}: return data
    except Exception as exc:
        if state_callback:
            state_callback("routing_fallback", {"current_step": "keyword_routing", "error": str(exc)})
    if any(x in query.lower() for x in ["markdown", "md", "文档", "报告"]): agent="markdown"
    elif any(x in query for x in ["研究", "调研", "搜索", "查询", "分析"]): agent="research"
    elif any(x in query for x in ["审核", "检查", "审查"]): agent="review"
    else: agent="chat"
    return {"agent": agent, "output_mode": "file" if agent == "markdown" else "text"}
