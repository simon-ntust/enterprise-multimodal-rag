import math
import re
from collections import Counter
import numpy as np

from src.models import DocumentChunk, UserContext


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[0-9a-zA-Z\u4e00-\u9fff]+", text.lower())


def _embed(text: str, dim: int = 128) -> np.ndarray:
    vec = np.zeros(dim, dtype=np.float32)
    for tok in _tokenize(text):
        vec[hash(tok) % dim] += 1.0
    norm = np.linalg.norm(vec)
    return vec / norm if norm > 0 else vec


class HybridIndex:
    def __init__(self) -> None:
        self.chunks: list[DocumentChunk] = []
        self.vectors: list[np.ndarray] = []
        self.tokenized_docs: list[list[str]] = []
        self.doc_freqs: Counter[str] = Counter()

    def add_chunks(self, chunks: list[DocumentChunk]) -> None:
        for chunk in chunks:
            tokens = _tokenize(chunk.content)
            self.chunks.append(chunk)
            self.tokenized_docs.append(tokens)
            self.vectors.append(_embed(chunk.content))
            for term in set(tokens):
                self.doc_freqs[term] += 1

    def _is_authorized(self, chunk: DocumentChunk, user: UserContext) -> bool:
        if "public" in chunk.acl_groups:
            return True
        return bool(set(user.roles) & set(chunk.acl_groups))

    def _bm25(self, q_tokens: list[str], allowed: list[int]) -> dict[int, float]:
        n = max(len(self.chunks), 1)
        avg_dl = sum(len(d) for d in self.tokenized_docs) / n if self.tokenized_docs else 1.0
        k1, b = 1.5, 0.75
        scores: dict[int, float] = {}
        for idx in allowed:
            dl = len(self.tokenized_docs[idx]) or 1
            tf_map = Counter(self.tokenized_docs[idx])
            s = 0.0
            for q in q_tokens:
                df = self.doc_freqs.get(q, 0)
                if df == 0:
                    continue
                idf = math.log((n - df + 0.5) / (df + 0.5) + 1.0)
                tf = tf_map.get(q, 0)
                s += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / avg_dl))
            scores[idx] = s
        return scores

    def search(self, query: str, user: UserContext, top_k: int = 5, rrf_k: int = 60) -> list[tuple[DocumentChunk, float]]:
        # 1. Hard metadata filter FIRST
        allowed = [i for i, c in enumerate(self.chunks) if self._is_authorized(c, user)]
        if not allowed:
            return []

        q_tokens = _tokenize(query)
        q_vec = _embed(query)

        bm25_scores = self._bm25(q_tokens, allowed)
        bm25_ranked = sorted(allowed, key=lambda i: bm25_scores[i], reverse=True)
        vec_ranked = sorted(allowed, key=lambda i: float(np.dot(q_vec, self.vectors[i])), reverse=True)

        # 2. Merge with RRF
        rrf: dict[int, float] = {i: 0.0 for i in allowed}
        for rank, idx in enumerate(bm25_ranked, start=1):
            rrf[idx] += 1.0 / (rrf_k + rank)
        for rank, idx in enumerate(vec_ranked, start=1):
            rrf[idx] += 1.0 / (rrf_k + rank)

        top_ids = sorted(allowed, key=lambda i: rrf[i], reverse=True)[:top_k]
        return [(self.chunks[i], rrf[i]) for i in top_ids]