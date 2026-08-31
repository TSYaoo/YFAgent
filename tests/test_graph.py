from yfagent.agent.graph import create_graph
from yfagent.tasks.result import TaskResult


class FakeRunner:
    def _chat(self, query): return TaskResult(f"chat:{query}", "chat")
    def _research(self, query): return TaskResult(f"research:{query}", "research")
    def _markdown(self, query): return TaskResult("done", "markdown", "file", "report.md")
    def _review(self, query): return TaskResult(f"review:{query}", "review")


def test_graph_routes_requested_agent_without_llm():
    graph = create_graph(FakeRunner())
    state = graph.invoke({"query": "hello", "requested_agent": "chat"})
    assert state["agent"] == "chat"
    assert state["task_result"].content == "chat:hello"