import json
from datetime import datetime

class TaskProgress:
    def __init__(self, task_dir):
        self.path=task_dir/"logs"/"session.log"; self.path.parent.mkdir(parents=True, exist_ok=True); self.round=0
    def _write(self,event,payload):
        with self.path.open("a",encoding="utf-8") as f: f.write(json.dumps({"time":datetime.now().isoformat(),"event":event,**payload},ensure_ascii=False)+"\n")
    def update(self,name,status,detail=""): self._write("step",{"name":name,"status":status,"detail":detail})
    def llm_state(self,agent,phase,state):
        self.round+=1; data={"round":self.round,"agent":agent,"phase":phase,**state}; self._write("llm_state",data); print(f"[LLM {self.round}] agent={agent} phase={phase}",flush=True)
        if state.get("record_content"): print(f"[LLM OUTPUT] {state.get('content','')}",flush=True)
    def tool_call(self,agent,name,args,result): self._write("tool_call",{"agent":agent,"tool":name,"arguments":args,"result_preview":result[:1000]})
