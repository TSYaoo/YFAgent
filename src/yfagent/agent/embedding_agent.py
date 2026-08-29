from ..memory.embeddings import text_embedding

class EmbeddingAgent:
    """优先使用远程 embedding，失败时使用本地向量。"""
    def __init__(self, config):
        self.client = None
        try:
            from langchain_openai import OpenAIEmbeddings
            item = config.get("models", {}).get("embedding", {})
            key = item.get("api_key")
            if key and key != "YOUR_API_KEY":
                self.client = OpenAIEmbeddings(model=item.get("model", "text-embedding-3-small"), api_key=key, base_url=item.get("base_url"))
        except Exception:
            self.client = None
    def embed(self, text):
        if self.client:
            try: return list(self.client.embed_query(text))
            except Exception: self.client = None
        return text_embedding(text)
