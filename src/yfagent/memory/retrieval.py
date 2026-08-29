from .embeddings import cosine_similarity
class BM25Scorer:
    def score(self, query, text): return sum(word in text.lower() for word in query.lower().split())
class HybridRetriever:
    def __init__(self): self.bm25=BM25Scorer()
    def rank(self, query, rows, top_k=5):
        return sorted(rows,key=lambda r:self.bm25.score(query,r.get("content", ""))+cosine_similarity(r.get("query_vector",[]),r.get("embedding",[])),reverse=True)[:top_k]
