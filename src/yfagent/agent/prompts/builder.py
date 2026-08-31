from .common_prompt import COMMON_PROMPT
from .context import PromptContext
from .mcp_prompt import MCP_PROMPT
from .memory_prompt import MEMORY_PROMPT
from .static import SYSTEM_GUARDRAILS
from .tool_policy_prompt import TOOL_POLICY_PROMPT


def build_system_prompt(context: PromptContext) -> str:
    """根据 Agent 能力组合公共规则，业务角色规则由对应 Prompt 追加。"""
    capabilities = [
        f"当前 Agent 名称：{context.agent_name}",
        f"最大工具调用轮次：{context.max_turns}",
        f"允许 SubAgent：{'是' if context.subagent_enabled else '否'}",
        f"启用 Memory：{'是' if context.memory_enabled else '否'}",
        f"启用 MCP：{'是' if context.mcp_enabled else '否'}",
    ]
    sections = ["<运行环境>\n" + "\n".join(capabilities) + "\n</运行环境>", COMMON_PROMPT, TOOL_POLICY_PROMPT]
    if context.memory_enabled:
        sections.append(MEMORY_PROMPT)
    if context.mcp_enabled:
        sections.append(MCP_PROMPT)
    if context.subagent_enabled:
        sections.append("<SubAgent 规则>只有互相独立、能够并行调查的问题才交给 SubAgent；最终整合和交付由主 Agent 负责。</SubAgent 规则>")
    sections.append(SYSTEM_GUARDRAILS)
    return "\n\n".join(sections)