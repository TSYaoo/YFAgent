from __future__ import annotations

import json
import re
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from ..agent.factory import (
    create_chat_agent,
    create_embedding_agent,
    create_markdown_agent,
    create_research_agent,
    create_review_agent,
    create_summary_agent,
)
from ..agent.graph import create_graph
from ..agent.prompts import CHAT_PROMPT, MARKDOWN_PROMPT, PLANNER_PROMPT, RESEARCH_PROMPT, REVIEW_PROMPT
from ..config import load_config
from ..config.models import invoke_with_fallback
from ..memory import MemoryEntry, MemoryStore
from ..subagents.runner import run_subagents
from ..tools.registry import ToolRegistry
from ..validation import validate_markdown
from ..workspace import TaskWorkspace
from .progress import TaskProgress
from .result import TaskResult

_FAILURE_MARKERS = ("搜索失败", "调用失败", "读取失败", "写入失败", "工具当前不可用")


class TaskRunner:
    """管理一个可恢复会话，并通过 LangGraph 调度业务 Agent。"""

    SUMMARY_INTERVAL_TURNS = 12

    def __init__(self, root: Path, session_id: str | None = None):
        self.root = Path(root).resolve()
        self.config = load_config(self.root)
        self.workspace = TaskWorkspace(self.root, session_id)
        self.progress = TaskProgress(self.workspace.task_dir)
        self.tool_registry = ToolRegistry(self.root)
        self.memory = MemoryStore(self.workspace.task_dir, self.root, create_embedding_agent(self.root))
        self.history: list[dict] = self.workspace.read_json("conversation.json", [])
        self.conversation_history = self.history
        route_state = self.workspace.read_json("route.json", {})
        self.session_history: list[dict] = route_state.get("history", []) if isinstance(route_state, dict) else []
        state = self.workspace.read_json("session_state.json", {})
        self.summary = self.workspace.read_text("session_summary.md")
        self.session_summary = self.summary
        self.last_summary = int(state.get("last_summary_turn", 0))
        self.last_summary_turn = self.last_summary
        self.turn = max((int(item.get("turn", 0)) for item in self.history), default=int(state.get("turn", 0)))
        self.current_agent = state.get("current_agent")
        self.disabled_tools: set[str] = set(state.get("disabled_tools", []))
        self.graph = create_graph(self)
        self.progress.update("session", "resumed" if session_id else "started", self.workspace.task_id)
        for error in self.tool_registry.mcp_errors:
            self.progress.update("mcp", "unavailable", json.dumps(error, ensure_ascii=False))

    @classmethod
    def resume(cls, root: Path, session_id: str) -> "TaskRunner":
        return cls(root, session_id)

    @staticmethod
    def list_sessions(root: Path) -> list[str]:
        output = Path(root) / "outputs"
        return sorted((item.name for item in output.iterdir() if item.is_dir()), reverse=True) if output.exists() else []

    def handle(self, query: str, agent_name: str | None = None) -> TaskResult:
        query = query.strip()
        if not query:
            raise ValueError("任务内容不能为空")
        self.turn += 1
        try:
            state = self.graph.invoke({"query": query, "requested_agent": agent_name})
            result: TaskResult = state["task_result"]
            decision = state.get("decision", {"agent": result.agent_name})
            self.current_agent = state.get("agent", result.agent_name)
        except Exception as exc:
            self.progress.error(agent_name or "router", exc)
            self._save_state()
            raise

        self.session_history.extend([
            {"turn": self.turn, "user": query, "decision": decision},
            {"turn": self.turn, "result_agent": result.agent_name, "output_mode": result.output_mode},
        ])
        self.workspace.write_json("route.json", {"history": self.session_history, "last_decision": decision})
        self.history.append({
            "turn": self.turn,
            "user": query,
            "agent": result.agent_name,
            "content": result.content if result.output_mode == "text" else f"文件已生成：{result.output_path}",
        })
        self.workspace.write_json("conversation.json", self.history)
        self._maybe_summarize()
        self._save_state()
        return result

    def context(self) -> str:
        blocks = [f"会话总结：\n{self.summary}"] if self.summary else []
        for item in self.history[-self.SUMMARY_INTERVAL_TURNS:]:
            blocks.append(
                f"第 {item.get('turn')} 轮\n用户：{item.get('user', '')}\n"
                f"Agent({item.get('agent', '')})：{item.get('content', '')}"
            )
        return "\n\n".join(blocks) or "无历史会话。"

    @staticmethod
    def _system_prompt(common: str, role: str) -> str:
        return f"{common}\n\n{role}"

    def _call(self, config: dict, agent_name: str, prompt: str, text: str, tools=None) -> str:
        all_tools = tools or []
        tool_map = {tool.name: tool for tool in all_tools}
        messages = [SystemMessage(content=prompt), HumanMessage(content=text)]
        max_turns = int(config.get("agent", {}).get("max_tool_turns", 12))
        max_result_chars = int(config.get("agent", {}).get("max_tool_result_chars", 12000))

        for _ in range(max_turns):
            active_tools = [tool for tool in all_tools if tool.name not in self.disabled_tools]
            self.progress.llm_state(agent_name, "before_llm", {"message_count": len(messages), "current_step": "reasoning"})
            response = invoke_with_fallback(config, agent_name, messages, active_tools)
            messages.append(response)
            calls = getattr(response, "tool_calls", None) or []
            self.progress.llm_state(agent_name, "after_llm", {
                "message_count": len(messages),
                "current_step": "tool_call" if calls else "final_answer",
                "tool_calls": [call.get("name", "") for call in calls],
                "content": str(response.content),
                "record_content": not (agent_name == "markdown" and not calls),
            })
            if not calls:
                return str(response.content)

            for call in calls:
                name, arguments = call.get("name", ""), call.get("args", {})
                tool = tool_map.get(name)
                if not tool or name in self.disabled_tools:
                    result = "工具当前不可用"
                else:
                    try:
                        result = str(tool.invoke(arguments))
                    except Exception as exc:
                        result = f"工具调用失败，已停用该工具：{exc}"
                    if any(marker in result for marker in _FAILURE_MARKERS):
                        self.disabled_tools.add(name)
                result = result[:max_result_chars]
                self.progress.tool_call(agent_name, name, arguments, result)
                messages.append(ToolMessage(content=result, tool_call_id=call.get("id", "")))
        return "模型超过最大工具调用轮次，未能完成任务。"

    def _invoke_once(self, config: dict, agent_name: str, prompt: str, text: str) -> str:
        messages = [SystemMessage(content=prompt), HumanMessage(content=text)]
        self.progress.llm_state(agent_name, "before_llm", {"message_count": 2, "current_step": "planning"})
        response = invoke_with_fallback(config, agent_name, messages)
        self.progress.llm_state(agent_name, "after_llm", {"message_count": 3, "current_step": "planning", "content": str(response.content), "record_content": True})
        return str(response.content)

    @staticmethod
    def _parse_questions(text: str, fallback: str) -> list[str]:
        match = re.search(r"\[.*\]", text, re.DOTALL)
        if match:
            try:
                values = json.loads(match.group(0))
                questions = [str(value).strip() for value in values if str(value).strip()]
                if questions:
                    return questions[:4]
            except json.JSONDecodeError:
                pass
        return [fallback]

    def _plan_questions(self, config: dict, agent_name: str, query: str, purpose: str) -> list[str]:
        try:
            result = self._invoke_once(config, agent_name, PLANNER_PROMPT, f"任务目的：{purpose}\n用户请求：{query}")
            return self._parse_questions(result, query)
        except Exception as exc:
            self.progress.update("planning", "fallback", str(exc))
            return [query]

    def _chat(self, query: str) -> TaskResult:
        _, tools, common, config = create_chat_agent(self.root, self.tool_registry)
        memory = self.memory.search(query)
        content = self._call(config, "chat", self._system_prompt(common, CHAT_PROMPT), f"历史会话：\n{self.context()}\n\n相关记忆：\n{memory}\n\n当前问题：\n{query}", tools)
        return TaskResult(content, "chat")

    def _research(self, query: str) -> TaskResult:
        _, tools, common, config = create_research_agent(self.root, self.tool_registry)
        questions = self._plan_questions(config, "research", query, "形成多来源、可验证的研究结论")
        workers = int(config.get("agent", {}).get("subagent_workers", 3))
        findings = run_subagents(self.root, questions, workers, self.progress, self.tool_registry)
        self.workspace.write_json("research.json", {"questions": questions, "findings": findings})
        for item in findings:
            self.progress.llm_state("embedding", "before_embedding", {"current_step": "create_vector", "content": item["question"], "record_content": True})
            self.memory.add(MemoryEntry(title=item["question"], content=item["findings"], source=", ".join(item.get("tools", [])), importance=0.8))
            self.progress.llm_state("embedding", "after_embedding", {"current_step": "memory_saved", "content": f"已保存记忆：{item['question']}", "record_content": True})
        content = self._call(
            config,
            "research",
            self._system_prompt(common, RESEARCH_PROMPT),
            f"历史会话：\n{self.context()}\n\n用户问题：\n{query}\n\n并行调查结果：\n{json.dumps(findings, ensure_ascii=False, indent=2)}\n\n相关记忆：\n{self.memory.search(query)}",
            tools,
        )
        return TaskResult(content, "research")

    def _markdown(self, query: str) -> TaskResult:
        _, markdown_tools, markdown_common, config = create_markdown_agent(self.root, self.tool_registry)
        questions = self._plan_questions(config, "markdown", query, "收集生成可靠 Markdown 文档需要的事实、代码和来源")
        workers = int(config.get("agent", {}).get("subagent_workers", 3))
        findings = run_subagents(self.root, questions, workers, self.progress, self.tool_registry)
        self.workspace.write_json("markdown_research.json", {"questions": questions, "findings": findings})
        draft = self._call(
            config,
            "markdown",
            self._system_prompt(markdown_common, MARKDOWN_PROMPT),
            f"历史会话：\n{self.context()}\n\n用户要求：\n{query}\n\n调查结果：\n{json.dumps(findings, ensure_ascii=False, indent=2)}\n\n相关记忆：\n{self.memory.search(query)}\n\n请生成 Markdown 草稿。",
            markdown_tools,
        )
        self.workspace.write_text("report_draft.md", draft)

        _, review_tools, review_common, review_config = create_review_agent(self.root, self.tool_registry)
        review = self._call(review_config, "review", self._system_prompt(review_common, REVIEW_PROMPT), f"用户要求：\n{query}\n\n待审核草稿：\n{draft}", review_tools)
        self.workspace.write_text("report_review.md", review)

        final_content = self._call(
            config,
            "markdown",
            self._system_prompt(markdown_common, MARKDOWN_PROMPT),
            f"用户要求：\n{query}\n\n原始草稿：\n{draft}\n\n审核意见：\n{review}\n\n请修订并只返回最终 Markdown。",
            markdown_tools,
        )
        validation = validate_markdown(final_content)
        self.workspace.write_json("report_validation.json", validation)
        path = self.workspace.write_text("report.md", final_content)
        return TaskResult("Markdown 文档已完成研究、审核和修订。", "markdown", "file", path)

    def _review(self, query: str) -> TaskResult:
        _, tools, common, config = create_review_agent(self.root, self.tool_registry)
        report = self.workspace.read_text("report.md")
        target = f"\n\n当前 report.md：\n{report}" if report else ""
        content = self._call(config, "review", self._system_prompt(common, REVIEW_PROMPT), f"历史会话：\n{self.context()}\n\n审核请求：\n{query}{target}", tools)
        return TaskResult(content, "review")

    def _maybe_summarize(self) -> None:
        if self.turn <= self.SUMMARY_INTERVAL_TURNS or self.turn - self.last_summary < self.SUMMARY_INTERVAL_TURNS:
            return
        summary_agent, _ = create_summary_agent(self.root)
        self.progress.llm_state("summary", "before_llm", {"message_count": len(self.history), "current_step": "session_summary"})
        try:
            self.summary = summary_agent.run(self.history, self.summary)
        except Exception as exc:
            self.progress.update("summary", "local_fallback", str(exc))
            recent = self.history[-self.SUMMARY_INTERVAL_TURNS:]
            self.summary = "# 会话摘要\n\n" + "\n".join(
                f"- 第 {item.get('turn')} 轮，用户：{item.get('user', '')}；Agent：{item.get('agent', '')}；结果：{str(item.get('content', ''))[:300]}"
                for item in recent
            )
        self.progress.llm_state("summary", "after_llm", {"message_count": len(self.history), "current_step": "session_summary", "content": self.summary, "record_content": True})
        self.workspace.write_text("session_summary.md", self.summary)
        self.last_summary = self.turn
        self.last_summary_turn = self.turn
        self.session_summary = self.summary

    def _save_state(self) -> None:
        self.workspace.write_json("session_state.json", {"session_id": self.workspace.task_id, "turn": self.turn, "last_summary_turn": self.last_summary, "current_agent": self.current_agent, "disabled_tools": sorted(self.disabled_tools)})

    def close(self) -> None:
        self.tool_registry.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()