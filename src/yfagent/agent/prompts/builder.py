from .context import PromptContext
from .common_prompt import COMMON_PROMPT
def build_system_prompt(context: PromptContext) -> str:
    return f"你是 {context.agent_name} Agent。最大工具轮次：{context.max_turns}。\n{COMMON_PROMPT}"
