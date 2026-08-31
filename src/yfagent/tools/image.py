from __future__ import annotations

import base64
import mimetypes
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool

from ..agent.prompts import VISION_PROMPT
from ..config import load_config
from ..config.models import invoke_with_fallback
from .files import _resolve


def create_inspect_image_tool(root: Path):
    @tool
    def inspect_image(path: str, question: str = "请总结图片中的关键信息") -> str:
        """使用视觉模型分析项目目录内的图片。path 为图片路径，question 为分析要求。"""
        try:
            target = _resolve(root, path)
            if not target.is_file():
                raise FileNotFoundError(target)
            if target.stat().st_size > 20 * 1024 * 1024:
                raise ValueError("图片超过 20MB 限制")
            mime = mimetypes.guess_type(target.name)[0] or "image/png"
            if not mime.startswith("image/"):
                raise ValueError("文件不是受支持的图片")
            encoded = base64.b64encode(target.read_bytes()).decode("ascii")
            message = HumanMessage(content=[
                {"type": "text", "text": question},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}"}},
            ])
            response = invoke_with_fallback(
                load_config(root),
                "vision",
                [SystemMessage(content=VISION_PROMPT), message],
            )
            return str(response.content)
        except Exception as exc:
            return f"图片分析失败：{exc}"
    return inspect_image


inspect_image = create_inspect_image_tool(Path.cwd())