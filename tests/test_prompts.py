from yfagent.agent.prompts import (
    CHAT_PROMPT,
    COMMON_PROMPT,
    MARKDOWN_PROMPT,
    MCP_PROMPT,
    MEMORY_PROMPT,
    PLANNER_PROMPT,
    RESEARCH_PROMPT,
    REVIEW_PROMPT,
    ROUTER_PROMPT,
    SUBAGENT_PROMPT,
    SUMMARY_PROMPT,
    TOOL_POLICY_PROMPT,
    VISION_PROMPT,
)


def test_all_prompts_are_detailed_utf8_chinese():
    prompts = [
        CHAT_PROMPT, COMMON_PROMPT, MARKDOWN_PROMPT, MCP_PROMPT, MEMORY_PROMPT,
        PLANNER_PROMPT, RESEARCH_PROMPT, REVIEW_PROMPT, ROUTER_PROMPT,
        SUBAGENT_PROMPT, SUMMARY_PROMPT, TOOL_POLICY_PROMPT, VISION_PROMPT,
    ]
    assert all(len(prompt) >= 150 for prompt in prompts)
    assert all("??" not in prompt for prompt in prompts)
    assert "只能输出一个合法 JSON 对象" in ROUTER_PROMPT
    assert "不得伪造" in COMMON_PROMPT
    assert "审核" in MARKDOWN_PROMPT