from concurrent.futures import ThreadPoolExecutor, as_completed
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from ..config import load_config
from ..config.models import invoke_with_fallback
from ..tools.registry import get_tools
from .factory import create_subagent

def run_one(root, question, progress=None):
    config, prompt, tools = create_subagent(root)
    messages = [SystemMessage(content=prompt), HumanMessage(content=question)]
    tool_map = {tool.name: tool for tool in tools}
    disabled = set()
    for _ in range(8):
        response = invoke_with_fallback(config, "subagent", messages, [t for t in tools if t.name not in disabled])
        messages.append(response)
        calls = getattr(response, "tool_calls", None) or []
        if progress:
            progress.llm_state("subagent", "after_llm", {"current_step": "tool_call" if calls else "final_answer", "tool_calls": [c.get("name", "") for c in calls], "content": str(response.content), "record_content": True})
        if not calls:
            return {"question": question, "findings": str(response.content)}
        for call in calls:
            name, args = call.get("name", ""), call.get("args", {})
            tool = tool_map.get(name)
            try:
                result = str(tool.invoke(args)) if tool and name not in disabled else "工具当前不可用"
            except Exception as exc:
                disabled.add(name); result = f"工具调用失败：{exc}"
            if progress: progress.tool_call("subagent", name, args, result)
            messages.append(ToolMessage(content=result, tool_call_id=call.get("id", "")))
    return {"question": question, "findings": "SubAgent 超过最大工具调用轮次。"}

def run_subagents(root, questions, max_workers=3, progress=None):
    with ThreadPoolExecutor(max_workers=min(max_workers, max(1, len(questions)))) as pool:
        jobs = [pool.submit(run_one, root, q, progress) for q in questions]
        return [x.result() for x in as_completed(jobs)]
