from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from yfagent.tasks.runner import TaskRunner


def main() -> None:
    print("YFAgent 多 Agent 助手，输入 exit 退出。")
    sessions = TaskRunner.list_sessions(ROOT)
    if sessions:
        value = input("输入要恢复的会话 ID，直接回车创建新会话：").strip()
        runner = TaskRunner.resume(ROOT, value) if value in sessions else TaskRunner(ROOT)
    else:
        runner = TaskRunner(ROOT)
    try:
        while True:
            query = input("\n请输入任务：").strip()
            if query.lower() == "exit":
                return
            if not query:
                continue
            try:
                result = runner.handle(query)
                print(result.output_path or result.content)
            except Exception as exc:
                print(f"任务失败：{exc}")
    finally:
        runner.close()


if __name__ == "__main__":
    main()