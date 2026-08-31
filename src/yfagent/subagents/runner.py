from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from ..config.models import invoke_with_fallback
from ..tools.registry import ToolRegistry
from .factory import create_subagent

_FAILURE_MARKERS = ("搜索失败", "调用失败", "读取失败", "写入失败", "工具当前不可用")


def run_one_subagent(root, question: str, progress=None, registry: ToolRegistry | None = None) -> dict:
    config, prompt, all_tools = create_subagent(root, registry)
    messages = [SystemMessage(content=prompt), HumanMessage(content=f"子问题：{question}")]
    tool_map = {tool.name: tool for tool in all_tools}
    disabled: set[str] = set()
    used_tools: list[str] = []
    max_turns = int(config.get("agent", {}).get("subagent_max_turns", 8))

    for _ in range(max_turns):
        active_tools = [tool for tool in all_tools if tool.name not in disabled]
        if progress:
            progress.llm_state("subagent", "before_llm", {"message_count": len(messages), "current_step": question})
        response = invoke_with_fallback(config, "subagent", messages, active_tools)
        messages.append(response)
        calls = getattr(response, "tool_calls", None) or []
        if progress:
            progress.llm_state("subagent", "after_llm", {
                "message_count": len(messages),
                "current_step": "tool_call" if calls else "final_answer",
                "tool_calls": [call.get("name", "") for call in calls],
                "content": str(response.content),
                "record_content": True,
            })
        if not calls:
            return {"question": question, "findings": str(response.content), "tools": used_tools}

        for call in calls:
            name, arguments = call.get("name", ""), call.get("args", {})
            tool = tool_map.get(name)
            if not tool or name in disabled:
                result = "工具当前不可用"
            else:
                try:
                    result = str(tool.invoke(arguments))
                    used_tools.append(name)
                except Exception as exc:
                    result = f"工具调用失败：{exc}"
                if any(marker in result for marker in _FAILURE_MARKERS):
                    disabled.add(name)
            if progress:
                progress.tool_call("subagent", name, arguments, result)
            messages.append(ToolMessage(content=result, tool_call_id=call.get("id", "")))

    return {"question": question, "findings": "SubAgent 超过最大工具调用轮次。", "tools": used_tools}


def run_subagents(root, questions: list[str], max_workers=3, progress=None, registry=None) -> list[dict]:
    if not questions:
        return []
    workers = max(1, min(int(max_workers), len(questions)))
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="yfagent-subagent") as pool:
        futures = [pool.submit(run_one_subagent, root, question, progress, registry) for question in questions]
        return [future.result() for future in as_completed(futures)]


run_one = run_one_subagent