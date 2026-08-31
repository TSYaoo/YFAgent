from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from .router import route_task
from .state import AgentState


def create_graph(runner):
    """创建真正参与主流程的 LangGraph 状态图。"""

    def route_node(state: AgentState) -> dict:
        requested = state.get("requested_agent")
        decision = (
            {"agent": requested, "output_mode": "text", "reason": "调用方指定"}
            if requested
            else route_task(
                runner.root,
                state["query"],
                state_callback=lambda phase, snapshot: runner.progress.llm_state("router", phase, snapshot),
                conversation_context=runner.context(),
            )
        )
        return {"agent": decision.get("agent", "chat"), "decision": decision}

    def execute(agent_name: str):
        def node(state: AgentState) -> dict:
            handlers = {"chat": runner._chat, "research": runner._research, "markdown": runner._markdown, "review": runner._review}
            return {"task_result": handlers[agent_name](state["query"])}
        return node

    builder = StateGraph(AgentState)
    builder.add_node("route", route_node)
    for agent_name in ("chat", "research", "markdown", "review"):
        builder.add_node(agent_name, execute(agent_name))
    builder.add_edge(START, "route")
    builder.add_conditional_edges("route", lambda state: state.get("agent", "chat"), {name: name for name in ("chat", "research", "markdown", "review")})
    for agent_name in ("chat", "research", "markdown", "review"):
        builder.add_edge(agent_name, END)
    return builder.compile()