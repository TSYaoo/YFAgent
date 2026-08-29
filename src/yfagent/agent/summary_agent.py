import json
from langchain_core.messages import HumanMessage, SystemMessage
from ..config.models import invoke_with_fallback

SUMMARY_PROMPT = """你是会话总结 Agent。压缩完整会话，保留用户目标、已完成工作、关键事实、来源、工具调用、生成文件、当前 Agent、未解决问题和下一步建议。不要编造内容，输出中文 Markdown。"""

class SummaryAgent:
    def __init__(self, config): self.config = config
    def run(self, history, previous_summary=""):
        content = f"已有摘要：\n{previous_summary}\n\n完整历史：\n{json.dumps(history, ensure_ascii=False, indent=2)}"
        response = invoke_with_fallback(self.config, "summary", [SystemMessage(content=SUMMARY_PROMPT), HumanMessage(content=content)])
        return str(response.content)

def summarize_session(config, history, previous_summary=""):
    return SummaryAgent(config).run(history, previous_summary)
