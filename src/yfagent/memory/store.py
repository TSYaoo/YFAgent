from __future__ import annotations

import json
import threading
from pathlib import Path

from .embeddings import text_embedding
from .retrieval import HybridRetriever
from .summarizer import summarize_text
from .types import MemoryEntry


class MemoryStore:
    """保存任务记忆和长期记忆，并进行去重与混合检索。"""

    def __init__(self, task_dir: Path, root: Path | None = None, embedder=None):
        self.directory = task_dir / "memory"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "working.jsonl"
        self.markdown = self.directory / "working.md"
        self.long_term = (root or task_dir.parent.parent) / "memory" / "long_term.jsonl"
        self.long_term.parent.mkdir(parents=True, exist_ok=True)
        self.embedder = embedder
        self.retriever = HybridRetriever()
        self._lock = threading.RLock()

    def _embed(self, text: str) -> list[float]:
        return self.embedder.embed(text) if self.embedder else text_embedding(text)

    @staticmethod
    def _read_jsonl(path: Path) -> list[dict]:
        if not path.exists():
            return []
        rows = []
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return rows

    def add(self, entry: MemoryEntry, long_term: bool = True) -> bool:
        entry.summary = entry.summary or summarize_text(entry.content)
        with self._lock:
            existing_ids = {row.get("id") for row in self._read_jsonl(self.path)}
            if entry.id in existing_ids:
                return False
            vector = self._embed(f"{entry.title}\n{entry.content}")
            record = {**entry.to_dict(), "embedding": vector}
            with self.path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
            with self.markdown.open("a", encoding="utf-8") as file:
                file.write(f"## {entry.title}\n\n{entry.summary}\n\n来源：{entry.source}\n\n")
            if long_term and entry.importance >= 0.7:
                long_ids = {row.get("id") for row in self._read_jsonl(self.long_term)}
                if entry.id not in long_ids:
                    with self.long_term.open("a", encoding="utf-8") as file:
                        file.write(json.dumps(record, ensure_ascii=False) + "\n")
        return True

    def search_entries(self, query: str, top_k: int = 5) -> list[dict]:
        rows = self._read_jsonl(self.path) + self._read_jsonl(self.long_term)
        unique = {row.get("id") or f"{row.get('title')}:{row.get('content')}": row for row in rows}
        return self.retriever.rank(query, self._embed(query), list(unique.values()), top_k)

    def search(self, query: str, top_k: int = 5) -> str:
        return "\n\n".join(
            f"## {row.get('title', '')}\n{row.get('summary') or row.get('content', '')}\n来源：{row.get('source', '')}"
            for row in self.search_entries(query, top_k)
        )