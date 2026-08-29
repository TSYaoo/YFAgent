import hashlib, math

def text_embedding(text: str, dimensions: int = 256) -> list[float]:
    vector = [0.0] * dimensions
    for token in text.lower().split():
        vector[int(hashlib.sha256(token.encode()).hexdigest(), 16) % dimensions] += 1
    norm = math.sqrt(sum(x*x for x in vector)) or 1
    return [x / norm for x in vector]

def cosine_similarity(left, right):
    return sum(a*b for a,b in zip(left, right)) if left and right else 0.0
