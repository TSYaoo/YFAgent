from __future__ import annotations

import math
import re
from collections import Counter

from .embeddings import cosine_similarity


def tokenize(text: str) -> list[str]:
    lowered = text.lower()
    latin = re.findall(r"[a-z0-9_]+", lowered)
    chinese = re.findall(r"[\u4e00-\u9fff]", lowered)
    bigrams = ["".join(chinese[index:index + 2]) for index in range(max(0, len(chinese) - 1))]
    return latin + chinese + bigrams


class BM25Scorer:
    def score_all(self, query: str, documents: list[str]) -> list[float]:
        query_terms = set(tokenize(query))
        tokenized = [tokenize(document) for document in documents]
        average_length = sum(map(len, tokenized)) / max(1, len(tokenized))
        scores = []
        for tokens in tokenized:
            counts = Counter(tokens)
            score = 0.0
            for term in query_terms:
                document_frequency = sum(term in document for document in tokenized)
                inverse_frequency = math.log(1 + (len(tokenized) - document_frequency + 0.5) / (document_frequency + 0.5))
                frequency = counts[term]
                denominator = frequency + 1.5 * (1 - 0.75 + 0.75 * len(tokens) / max(1, average_length))
                score += inverse_frequency * (frequency * 2.5 / denominator) if frequency else 0.0
            scores.append(score)
        return scores


class HybridRetriever:
    """使用 BM25 与向量排序的 Reciprocal Rank Fusion。"""

    def __init__(self, rrf_constant: int = 60):
        self.bm25 = BM25Scorer()
        self.rrf_constant = rrf_constant

    def rank(self, query: str, query_vector: list[float], rows: list[dict], top_k: int = 5) -> list[dict]:
        if not rows:
            return []
        documents = [f"{row.get('title', '')}\n{row.get('content', '')}" for row in rows]
        keyword_scores = self.bm25.score_all(query, documents)
        vector_scores = [cosine_similarity(query_vector, row.get("embedding", [])) for row in rows]
        keyword_order = sorted(range(len(rows)), key=lambda index: keyword_scores[index], reverse=True)
        vector_order = sorted(range(len(rows)), key=lambda index: vector_scores[index], reverse=True)
        fused = Counter()
        for rank, index in enumerate(keyword_order, 1): fused[index] += 1 / (self.rrf_constant + rank)
        for rank, index in enumerate(vector_order, 1): fused[index] += 1 / (self.rrf_constant + rank)
        order = sorted(range(len(rows)), key=lambda index: fused[index], reverse=True)
        return [rows[index] for index in order[:top_k]]