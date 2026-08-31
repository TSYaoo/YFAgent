from __future__ import annotations

from ..config.models import create_embedding_model
from ..memory.embeddings import text_embedding


class EmbeddingAgent:
    """使用配置指定的 Embedding 实现，失败时回退到本地特征哈希。"""

    def __init__(self, config: dict):
        self.config = config
        self.client = None
        self.last_error = ""
        try:
            self.client = create_embedding_model(config, "embedding")
        except Exception as exc:
            self.last_error = str(exc)

    def embed(self, text: str) -> list[float]:
        if self.client is not None:
            try:
                return list(self.client.embed_query(text))
            except Exception as exc:
                self.last_error = str(exc)
                self.client = None
        return text_embedding(text)