from yfagent.memory import MemoryEntry, MemoryStore


class FakeEmbedder:
    def embed(self, text):
        return [float("向量" in text), float("数据库" in text), 1.0]


def test_memory_deduplicates_and_searches(tmp_path):
    store = MemoryStore(tmp_path / "outputs" / "session", tmp_path, FakeEmbedder())
    entry = MemoryEntry("向量检索", "使用向量查找相关数据库记录", importance=0.8)
    assert store.add(entry) is True
    assert store.add(entry) is False
    results = store.search_entries("向量数据库")
    assert results[0]["title"] == "向量检索"
    assert (tmp_path / "memory" / "long_term.jsonl").exists()