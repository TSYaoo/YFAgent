from pathlib import Path

from .tasks.runner import TaskRunner


def main():
    root = Path.cwd()
    runner = TaskRunner(root)
    try:
        while True:
            query = input("请输入任务：").strip()
            if query.lower() in {"exit", "quit"}: return
            if not query: continue
            result = runner.handle(query)
            print(result.output_path or result.content)
    finally:
        runner.close()