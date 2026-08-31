from __future__ import annotations

import json
import re

from ..config import load_config
from ..config.models import invoke_with_fallback
from .prompts import ROUTER_PROMPT

VALID_AGENTS = {"chat", "research", "markdown", "review"}


def _extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("路由模型没有返回 JSON 对象")
    value = json.loads(match.group(0))
    if value.get("agent") not in VALID_AGENTS:
        raise ValueError(f"未知 Agent：{value.get('agent')}")
    value.setdefault("output_mode", "file" if value["agent"] == "markdown" else "text")
    value.setdefault("reason", "模型路由")
    return value


def _fallback_route(query: str) -> dict:
    lowered = query.lower()
    if any(word in lowered for word in ("markdown", ".md", "文档", "报告", "教程", "导出文件")):
        agent = "markdown"
    elif any(word in query for word in ("审核", "检查文档", "审查", "纠错", "评估文档")):
        agent = "review"
    elif any(word in query for word in ("研究", "调研", "搜索", "查询", "最新", "对比", "资料")):
        agent = "research"
    else:
        agent = "chat"
    return {"agent": agent, "output_mode": "file" if agent == "markdown" else "text", "reason": "关键词保底路由"}


def route_task(root, query: str, state_callback=None, conversation_context: str = "") -> dict:
    config = load_config(root)
    messages = [
        ("system", ROUTER_PROMPT),
        ("human", f"历史会话：\n{conversation_context}\n\n当前用户请求：\n{query}"),
    ]
    try:
        if state_callback:
            state_callback("before_llm", {"message_count": len(messages), "current_step": "routing"})
        response = invoke_with_fallback(config, "router", messages)
        if state_callback:
            state_callback("after_llm", {"message_count": len(messages) + 1, "current_step": "routing", "content": str(response.content), "record_content": True})
        return _extract_json(str(response.content))
    except Exception as exc:
        if state_callback:
            state_callback("routing_fallback", {"message_count": len(messages), "current_step": "keyword_routing", "error": str(exc)})
        return _fallback_route(query)