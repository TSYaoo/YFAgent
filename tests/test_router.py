from yfagent.agent.router import _extract_json, _fallback_route


def test_extract_router_json():
    result = _extract_json('前缀 {"agent":"research","output_mode":"text"} 后缀')
    assert result["agent"] == "research"


def test_fallback_routes_document_to_markdown():
    assert _fallback_route("生成 Markdown 项目文档")["agent"] == "markdown"


def test_fallback_routes_chat():
    assert _fallback_route("解释一下什么是向量")["agent"] == "chat"