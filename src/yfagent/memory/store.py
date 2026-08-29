import json
from pathlib import Path
from .types import MemoryEntry
from .summarizer import summarize_text
from .embeddings import text_embedding, cosine_similarity

class MemoryStore:
    def __init__(self, task_dir: Path, root: Path | None = None, embedder=None):
        self.directory = task_dir / "memory"; self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "working.jsonl"; self.markdown = self.directory / "working.md"
        self.long_term = (root or task_dir.parent.parent) / "memory" / "long_term.jsonl"; self.long_term.parent.mkdir(parents=True, exist_ok=True)
        self.embedder = embedder
    def add(self, entry: MemoryEntry, long_term=True):
        entry.summary = entry.summary or summarize_text(entry.content)
        text = entry.title + "\n" + entry.content
        vector = self.embedder.embed(text) if self.embedder else text_embedding(text)
        record = {**entry.to_dict(), "embedding": vector}
        with self.path.open("a", encoding="utf-8") as f: f.write(json.dumps(record, ensure_ascii=False) + "\n")
        with self.markdown.open("a", encoding="utf-8") as f: f.write(f"## {entry.title}\n\n{entry.summary}\n\n来源：{entry.source}\n\n")
        if long_term and entry.importance >= .7:
            with self.long_term.open("a", encoding="utf-8") as f: f.write(json.dumps(record, ensure_ascii=False) + "\n")
    def search(self, query: str, top_k=5):
        qv = self.embedder.embed(query) if self.embedder else text_embedding(query); rows=[]
        for path in (self.path, self.long_term):
            if path.exists():
                for line in path.read_text(encoding="utf-8").splitlines():
                    try: rows.append(json.loads(line))
                    except json.JSONDecodeError: pass
        ranked=sorted(rows, key=lambda x: sum(w in (x.get("content","")+x.get("title","")).lower() for w in query.lower().split()) + cosine_similarity(qv,x.get("embedding",[])), reverse=True)
        return "\n\n".join(f"## {x.get('title','')}\n{x.get('summary') or x.get('content','')}\n来源：{x.get('source','')}" for x in ranked[:top_k])
