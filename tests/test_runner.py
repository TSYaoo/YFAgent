from yfagent.tasks.result import TaskResult
from yfagent.tasks.runner import TaskRunner


def test_runner_persists_direct_chat_without_router_model(tmp_path):
    runner = TaskRunner(tmp_path)
    runner._chat = lambda query: TaskResult(f"回答：{query}", "chat")
    result = runner.handle("你好", agent_name="chat")
    assert result.content == "回答：你好"
    conversation = runner.workspace.read_json("conversation.json", [])
    assert conversation[0]["user"] == "你好"
    assert runner.workspace.read_json("session_state.json", {})["turn"] == 1
    runner.close()