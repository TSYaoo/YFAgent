def progress_node(state, progress):
    progress.update(state.get("agent_name", "agent"), "running", state.get("current_step", ""))
    return state
