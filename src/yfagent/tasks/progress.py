from __future__ import annotations

import json
import threading
from datetime import datetime


class TaskProgress:
    """线程安全地记录整个会话的步骤、模型状态和工具调用。"""

    def __init__(self, task_dir):
        self.task_dir = task_dir
        self.path = task_dir / "logs" / "session.log"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.round = 0
        self._lock = threading.RLock()

    def _write(self, event, payload):
        record = {"time": datetime.now().isoformat(timespec="seconds"), "event": event, **payload}
        with self._lock, self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def update(self, name, status, detail=""):
        self._write("step", {"name": name, "status": status, "detail": detail})

    def llm_state(self, agent, phase, state):
        with self._lock:
            self.round += 1
            round_number = self.round
        snapshot = {"round": round_number, "agent": agent, "phase": phase, **state}
        self._write("llm_state", snapshot)
        (self.task_dir / "state.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[LLM {round_number}] agent={agent} phase={phase} tools={state.get('tool_calls', [])}", flush=True)
        if state.get("record_content"):
            print(f"[LLM OUTPUT] {state.get('content', '')}", flush=True)

    def tool_call(self, agent, name, args, result):
        self._write("tool_call", {"agent": agent, "tool": name, "arguments": args, "result_preview": str(result)[:2000]})
        print(f"[TOOL] {agent} -> {name}", flush=True)

    def error(self, agent, error):
        payload = error.to_dict() if hasattr(error, "to_dict") else {"error": str(error)}
        self._write("error", {"agent": agent, **payload})