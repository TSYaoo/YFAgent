from __future__ import annotations

import json

from langchain_core.messages import HumanMessage, SystemMessage

from .prompts import SUMMARY_PROMPT
from ..config.models import invoke_with_fallback


class SummaryAgent:
    """使用独立模型配置压缩完整会话，同时保留既有有效摘要。"""

    def __init__(self, config: dict):
        self.config = config

    def run(self, history: list[dict], previous_summary: str = "") -> str:
        content = (
            f"已有摘要：\n{previous_summary or '无'}\n\n"
            f"完整会话记录：\n{json.dumps(history, ensure_ascii=False, indent=2)}"
        )
        response = invoke_with_fallback(
            self.config,
            "summary",
            [SystemMessage(content=SUMMARY_PROMPT), HumanMessage(content=content)],
        )
        return str(response.content)


def summarize_session(config: dict, history: list[dict], previous_summary: str = "") -> str:
    return SummaryAgent(config).run(history, previous_summary)