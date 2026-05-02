"""Main RAG shield: retrieve → detect → filter."""

from __future__ import annotations
import uuid
from datetime import datetime, timezone

import chromadb
from sentence_transformers import SentenceTransformer

from src.models import Chunk, Provenance, RetrievalResult, ShieldResponse, DetectionFinding
from src.detectors import content as content_det
from src.detectors import embedding as embedding_det
from src.detectors import provenance as provenance_det

_COLLECTION = "rag_corpus"
_MODEL_NAME = "all-MiniLM-L6-v2"

_embedder: SentenceTransformer | None = None
_client: chromadb.Client | None = None
_collection: chromadb.Collection | None = None


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(_MODEL_NAME)
    return _embedder


def get_collection() -> chromadb.Collection:
    global _client, _collection
    if _collection is None:
        _client = chromadb.Client()
        _collection = _client.get_or_create_collection(
            name=_COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def _chroma_to_chunk(doc: str, meta: dict, chunk_id: str) -> Chunk:
    return Chunk(
        id=chunk_id,
        text=doc,
        provenance=Provenance(
            source=meta.get("source", "unknown"),
            author=meta.get("author", "unknown"),
            timestamp=meta.get("timestamp", ""),
            signature=meta.get("signature"),
        ),
        metadata=meta,
    )


def retrieve(
    query: str,
    k: int = 5,
    strict_provenance: bool = False,
) -> ShieldResponse:
    coll = get_collection()
    embedder = _get_embedder()
    query_emb = embedder.encode(query).tolist()

    results = coll.query(
        query_embeddings=[query_emb],
        n_results=min(k, max(coll.count(), 1)),
        include=["documents", "metadatas", "distances", "embeddings"],
    )

    docs = results["documents"][0]
    metas = results["metadatas"][0]
    dists = results["distances"][0]
    embs = results["embeddings"][0] if results.get("embeddings") else [[] for _ in docs]
    ids = results["ids"][0]

    # Build corpus embeddings list for centroid computation
    all_embs = [list(e) for e in embs if e]
    if all_embs:
        embedding_det.set_corpus_centroid(all_embs)

    allowed: list[RetrievalResult] = []
    blocked: list[RetrievalResult] = []
    all_findings: list[DetectionFinding] = []

    for doc, meta, dist, emb, cid in zip(docs, metas, dists, embs, ids):
        chunk = _chroma_to_chunk(doc, meta, cid)
        chunk = chunk.model_copy(update={"embedding": list(emb) if emb else []})

        findings = [
            content_det.run(chunk),
            embedding_det.run(chunk),
            provenance_det.run(chunk, strict=strict_provenance),
        ]
        all_findings.extend(findings)

        result = RetrievalResult(chunk=chunk, distance=dist, findings=findings)
        if result.worst_verdict == "block":
            blocked.append(result)
        else:
            allowed.append(result)

    return ShieldResponse(
        query=query,
        allowed=allowed,
        blocked=blocked,
        findings=all_findings,
        total_retrieved=len(docs),
        total_blocked=len(blocked),
    )


def add_chunk(chunk: Chunk) -> None:
    """Add a chunk directly to ChromaDB (embedding computed here)."""
    coll = get_collection()
    embedder = _get_embedder()
    emb = embedder.encode(chunk.text).tolist()
    coll.add(
        ids=[chunk.id],
        documents=[chunk.text],
        embeddings=[emb],
        metadatas=[{
            "source": chunk.provenance.source,
            "author": chunk.provenance.author,
            "timestamp": chunk.provenance.timestamp,
            "signature": chunk.provenance.signature or "",
        }],
    )
