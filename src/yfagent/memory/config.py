from dataclasses import dataclass
@dataclass
class RetrievalConfig:
    top_k: int = 5
    keyword_weight: float = .5
    vector_weight: float = .5
@dataclass
class SummarizationConfig:
    max_chars: int = 500
