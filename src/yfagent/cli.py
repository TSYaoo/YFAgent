from pathlib import Path
from .tasks.runner import TaskRunner
def main():
    root=Path.cwd(); runner=TaskRunner(root)
    while True:
        q=input("请输入任务：").strip()
        if q.lower() in {"exit","quit"}: return
        print(runner.handle(q).content)
