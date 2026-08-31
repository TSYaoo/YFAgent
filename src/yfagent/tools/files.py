from pathlib import Path

from langchain_core.tools import tool


def _resolve(root: Path, value: str) -> Path:
    root = root.resolve()
    path = Path(value)
    path = path.resolve() if path.is_absolute() else (root / path).resolve()
    if path != root and root not in path.parents:
        raise ValueError("路径超出项目目录")
    return path


def create_read_text_tool(root: Path):
    @tool
    def read_text_file(path: str, max_chars: int = 12000) -> str:
        """读取项目目录内的 UTF-8 文本文件。path 为相对项目路径，max_chars 限制返回长度。"""
        try:
            target = _resolve(root, path)
            return target.read_text(encoding="utf-8")[:max(1, min(max_chars, 50000))]
        except Exception as exc:
            return f"读取失败：{exc}"
    return read_text_file


read_text_file = create_read_text_tool(Path.cwd())