import json
from datetime import datetime

class EventLogger:
    """将 Agent、工具和错误事件写入统一 JSONL 日志。"""
    def __init__(self, path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
    def emit(self, event: str, **payload):
        record = {"time": datetime.now().isoformat(timespec="seconds"), "event": event, **payload}
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record
