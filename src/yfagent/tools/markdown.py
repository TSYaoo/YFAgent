from pathlib import Path

from langchain_core.tools import tool

from .files import _resolve


def create_write_markdown_tool(root: Path):
    @tool
    def write_markdown(path: str, content: str) -> str:
        """将 Markdown 写入项目目录内的相对路径，路径必须以 .md 结尾。"""
        try:
            target = _resolve(root, path)
            if target.suffix.lower() != ".md":
                raise ValueError("只允许写入 .md 文件")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            return str(target)
        except Exception as exc:
            return f"写入失败：{exc}"
    return write_markdown


write_markdown = create_write_markdown_tool(Path.cwd())