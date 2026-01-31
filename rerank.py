# rerank.py
from models import reranker

def rerank(query, candidates):
    if not candidates:
        return []  # 空列表直接返回
    pairs = [(query, c[3]) for c in candidates]
    scores = reranker.predict(pairs)

    out = []
    for base, s in zip(candidates, scores):
        out.append((s, *base))

    out.sort(key=lambda x: x[0], reverse=True)
    return out
