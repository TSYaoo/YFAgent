from datetime import datetime
from pathlib import Path
import json

class TaskWorkspace:
    def __init__(self, root: Path, session_id: str | None = None):
        self.root = root
        self.task_id = session_id or datetime.now().strftime("%Y%m%d-%H%M%S")
        self.task_dir = root / "outputs" / self.task_id
        self.task_dir.mkdir(parents=True, exist_ok=True)
    def write_text(self, name: str, value: str) -> str:
        path = self.task_dir / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(value, encoding="utf-8"); return str(path)
    def write_json(self, name: str, value) -> str:
        return self.write_text(name, json.dumps(value, ensure_ascii=False, indent=2))
