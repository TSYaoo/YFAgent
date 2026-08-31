from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path


class TaskWorkspace:
    """隔离一个会话的状态、日志、记忆和产物。"""

    def __init__(self, root: Path, session_id: str | None = None):
        self.root = root.resolve()
        self.task_id = session_id or datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        self.task_dir = (self.root / "outputs" / self.task_id).resolve()
        output_root = (self.root / "outputs").resolve()
        if output_root not in self.task_dir.parents:
            raise ValueError("非法会话编号")
        self.task_dir.mkdir(parents=True, exist_ok=True)

    def resolve(self, name: str) -> Path:
        path = (self.task_dir / name).resolve()
        if path != self.task_dir and self.task_dir not in path.parents:
            raise ValueError(f"文件路径超出会话目录：{name}")
        return path

    def write_text(self, name: str, value: str) -> str:
        path = self.resolve(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(value, encoding="utf-8")
        os.replace(temporary, path)
        return str(path)

    def write_json(self, name: str, value: object) -> str:
        return self.write_text(name, json.dumps(value, ensure_ascii=False, indent=2))

    def read_json(self, name: str, default):
        path = self.resolve(name)
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return default

    def read_text(self, name: str, default: str = "") -> str:
        path = self.resolve(name)
        try:
            return path.read_text(encoding="utf-8") if path.exists() else default
        except OSError:
            return default