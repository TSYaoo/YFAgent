import json
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from ..workspace import TaskWorkspace
from ..config import load_config
from ..config.models import invoke_with_fallback
from ..agent.router import route_task
from ..agent.factory import create_chat_agent, create_research_agent, create_markdown_agent, create_review_agent, create_summary_agent, create_embedding_agent
from ..agent.prompts import CHAT_PROMPT, RESEARCH_PROMPT, MARKDOWN_PROMPT, REVIEW_PROMPT
from ..memory import MemoryStore, MemoryEntry
from ..tools.registry import get_tools
from ..subagents.runner import run_subagents
from .progress import TaskProgress
from .result import TaskResult

class TaskRunner:
    SUMMARY_INTERVAL_TURNS=12
    def __init__(self,root,session_id=None):
        self.root=root; self.workspace=TaskWorkspace(root,session_id); self.progress=TaskProgress(self.workspace.task_dir)
        self.memory=MemoryStore(self.workspace.task_dir,root,create_embedding_agent(root)); self.history=self._load("conversation.json",[]); self.conversation_history=self.history; self.session_history=self._load("route.json",{}).get("history",[]); self.summary=self._text("session_summary.md"); self.session_summary=self.summary; self.last_summary=self._load("session_state.json",{}).get("last_summary_turn",0); self.last_summary_turn=self.last_summary; self.turn=max([x.get("turn",0) for x in self.history],default=0); self.current_agent=None; self.disabled=set(); self.disabled_tools=self.disabled; self.progress.update("session","started",self.workspace.task_id)
    def _load(self,name,default):
        try: return json.loads((self.workspace.task_dir/name).read_text(encoding="utf-8")) if (self.workspace.task_dir/name).exists() else default
        except Exception: return default
    def _text(self,name):
        try: return (self.workspace.task_dir/name).read_text(encoding="utf-8") if (self.workspace.task_dir/name).exists() else ""
        except Exception: return ""
    @classmethod
    def resume(cls,root,session_id): return cls(root,session_id)
    @staticmethod
    def list_sessions(root):
        p=root/"outputs"; return sorted([x.name for x in p.iterdir() if x.is_dir()],reverse=True) if p.exists() else []
    def handle(self,query,agent_name=None):
        self.turn+=1; decision={"agent":agent_name} if agent_name else route_task(self.root,query,state_callback=lambda p,s:self.progress.llm_state("router",p,s),conversation_context=self.context()); agent=decision.get("agent","chat")
        self.workspace.write_json("route.json", {"turn": self.turn, "decision": decision})
        if agent=="research": result=self._research(query)
        elif agent=="markdown": result=self._markdown(query)
        elif agent=="review": result=self._review(query)
        else: result=self._chat(query)
        self.current_agent=agent; self.history.append({"turn":self.turn,"user":query,"agent":result.agent_name,"content":result.content if result.output_mode=="text" else f"文件已生成：{result.output_path}"}); self.workspace.write_json("conversation.json",self.history); self._summarize(); self.last_summary_turn=self.last_summary; self.session_summary=self.summary; self.workspace.write_json("session_state.json",{"turn":self.turn,"last_summary_turn":self.last_summary,"current_agent":self.current_agent}); return result
    def context(self):
        blocks=[f"会话总结：\n{self.summary}"] if self.summary else []
        blocks += [f"第 {x['turn']} 轮\n用户：{x['user']}\nAgent：{x['content']}" for x in self.history[-12:]]
        return "\n\n".join(blocks) or "无历史会话。"
    def _call(self,config,agent,prompt,text,tools=None):
        messages=[SystemMessage(content=prompt),HumanMessage(content=text)]
        tool_map={x.name:x for x in (tools or [])}
        for _ in range(12):
            self.progress.llm_state(agent,"before_llm",{"message_count":len(messages),"current_step":"reasoning"})
            response=invoke_with_fallback(config,agent,messages,tools)
            messages.append(response); calls=getattr(response,"tool_calls",None) or []
            self.progress.llm_state(agent,"after_llm",{"message_count":len(messages),"current_step":"tool_call" if calls else "final_answer","tool_calls":[c.get("name","") for c in calls],"content":str(response.content),"record_content":not (agent=="markdown" and not calls)})
            if not calls: return str(response.content)
            for call in calls:
                name=call.get("name",""); tool=tool_map.get(name); args=call.get("args",{})
                if not tool or name in self.disabled: result="工具当前不可用"
                else:
                    try: result=str(tool.invoke(args))
                    except Exception as exc: self.disabled.add(name); result=f"工具调用失败，已停用该工具：{exc}"
                self.progress.tool_call(agent,name,args,result); messages.append(ToolMessage(content=result,tool_call_id=call.get("id","")))
        return "模型超过最大工具调用轮次，未能完成任务。"
    def _chat(self,q):
        _,tools,_,c=create_chat_agent(self.root); return TaskResult(self._call(c,"chat",CHAT_PROMPT,f"历史：{self.context()}\n问题：{q}",tools),"chat")
    def _research(self,q):
        _,tools,_,c=create_research_agent(self.root); questions=[q]; findings=run_subagents(self.root,questions,3,self.progress); 
        self.workspace.write_json("research.json", {"questions": questions, "findings": findings})
        for f in findings:
            self.progress.llm_state("embedding", "before_embedding", {"current_step": "create_vector", "content": f["question"], "record_content": True})
            self.memory.add(MemoryEntry(f["question"],f["findings"],importance=.8))
            self.progress.llm_state("embedding", "after_embedding", {"current_step": "memory_saved", "content": f"已保存记忆：{f['question']}", "record_content": True})
        return TaskResult(self._call(c,"research",RESEARCH_PROMPT,f"历史：{self.context()}\n问题：{q}\n结果：{findings}\n记忆：{self.memory.search(q)}",tools),"research")
    def _markdown(self,q):
        _,tools,_,c=create_markdown_agent(self.root); content=self._call(c,"markdown",MARKDOWN_PROMPT,f"历史：{self.context()}\n要求：{q}",tools); path=self.workspace.write_text("report.md",content); return TaskResult("Markdown 文档已生成。","markdown","file",path)
    def _review(self,q):
        _,tools,_,c=create_review_agent(self.root); return TaskResult(self._call(c,"review",REVIEW_PROMPT,f"历史：{self.context()}\n审核：{q}",tools),"review")
    def _summarize(self):
        if self.turn<=12 or self.turn-self.last_summary<12:return
        agent,_=create_summary_agent(self.root); self.progress.llm_state("summary","before_llm",{"message_count":len(self.history),"current_step":"session_summary"})
        try:self.summary=agent.run(self.history,self.summary)
        except Exception as exc:self.progress.update("summary","failed",str(exc)); return
        self.progress.llm_state("summary","after_llm",{"current_step":"session_summary","content":self.summary,"record_content":True}); self.workspace.write_text("session_summary.md",self.summary); self.last_summary=self.turn
