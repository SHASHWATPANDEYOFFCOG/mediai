"""Vector store behind one interface.

- InMemoryVectorStore (default): exact cosine search. Fine for a small corpus; zero-ops, testable.
- QdrantVectorStore: the production store from docker-compose (filters, persistence, scale). Lazy
  qdrant-client import; selected via MEDIAI_RAG_STORE=qdrant.
"""

from __future__ import annotations

import math
from typing import Protocol, runtime_checkable


@runtime_checkable
class VectorStore(Protocol):
    def upsert(self, ids: list[str], vectors: list[list[float]]) -> None: ...
    def search(self, vector: list[float], top_k: int) -> list[tuple[str, float]]: ...


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class InMemoryVectorStore:
    name = "memory"

    def __init__(self) -> None:
        self._ids: list[str] = []
        self._vecs: list[list[float]] = []

    def upsert(self, ids: list[str], vectors: list[list[float]]) -> None:
        self._ids.extend(ids)
        self._vecs.extend(vectors)

    def search(self, vector: list[float], top_k: int) -> list[tuple[str, float]]:
        scored = [(self._ids[i], _cosine(vector, v)) for i, v in enumerate(self._vecs)]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]


class QdrantVectorStore:  # pragma: no cover - requires a running Qdrant
    name = "qdrant"

    def __init__(self, url: str, dim: int, collection: str = "mediai_knowledge") -> None:
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, VectorParams

        self.collection = collection
        self.client = QdrantClient(url=url)
        self.client.recreate_collection(
            collection_name=collection,
            vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
        )
        self._counter = 0
        self._id_map: dict[int, str] = {}

    def upsert(self, ids: list[str], vectors: list[list[float]]) -> None:
        from qdrant_client.models import PointStruct

        points = []
        for chunk_id, vec in zip(ids, vectors, strict=False):
            pid = self._counter
            self._counter += 1
            self._id_map[pid] = chunk_id
            points.append(PointStruct(id=pid, vector=vec, payload={"chunk_id": chunk_id}))
        self.client.upsert(collection_name=self.collection, points=points)

    def search(self, vector: list[float], top_k: int) -> list[tuple[str, float]]:
        hits = self.client.search(collection_name=self.collection, query_vector=vector, limit=top_k)
        return [(h.payload["chunk_id"], float(h.score)) for h in hits]
