from yfagent.tasks.runner import TaskRunner


class FakeSummaryAgent:
    def run(self, history, previous_summary):
        return f"总结了 {len(history)} 轮"


def test_summary_starts_at_turn_13(tmp_path, monkeypatch):
    runner = TaskRunner(tmp_path)
    runner.history.extend({"turn": index, "user": str(index), "agent": "chat", "content": "ok"} for index in range(1, 14))
    runner.turn = 13
    monkeypatch.setattr("yfagent.tasks.runner.create_summary_agent", lambda root: (FakeSummaryAgent(), {}))
    runner._maybe_summarize()
    assert runner.last_summary == 13
    assert runner.workspace.read_text("session_summary.md") == "总结了 13 轮"
    runner.close()