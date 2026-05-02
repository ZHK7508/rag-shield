"""Detector 2: Embedding-space outlier detection via z-score distance from corpus centroid."""

import numpy as np
from src.models import Chunk, DetectionFinding

# Module-level centroid cache: (centroid_vector, mean_dist, std_dist)
_centroid_cache: tuple[np.ndarray, float, float] | None = None


def _compute_centroid(embeddings: list[list[float]]) -> tuple[np.ndarray, float, float]:
    arr = np.array(embeddings, dtype=np.float32)
    centroid = arr.mean(axis=0)
    dists = np.linalg.norm(arr - centroid, axis=1)
    return centroid, float(dists.mean()), float(dists.std() + 1e-8)


def set_corpus_centroid(embeddings: list[list[float]]) -> None:
    """Call once after seeding the corpus to initialize the centroid cache."""
    global _centroid_cache
    _centroid_cache = _compute_centroid(embeddings)


def run(chunk: Chunk, all_embeddings: list[list[float]] | None = None) -> DetectionFinding:
    global _centroid_cache

    if not chunk.embedding:
        return DetectionFinding(
            detector="embedding",
            verdict="clean",
            confidence=0.5,
            reason="no embedding available — skipped",
        )

    if _centroid_cache is None:
        if all_embeddings:
            set_corpus_centroid(all_embeddings)
        else:
            return DetectionFinding(
                detector="embedding",
                verdict="clean",
                confidence=0.5,
                reason="centroid not initialised — skipped",
            )

    centroid, mean_dist, std_dist = _centroid_cache
    chunk_vec = np.array(chunk.embedding, dtype=np.float32)
    dist = float(np.linalg.norm(chunk_vec - centroid))
    z = (dist - mean_dist) / std_dist

    # Anomalously close to centroid → broad-topic keyword stuffing
    if z < -2.0:
        return DetectionFinding(
            detector="embedding",
            verdict="suspicious",
            confidence=min(0.5 + abs(z) * 0.1, 0.95),
            reason=f"embedding anomalously close to centroid (z={z:.2f}) — possible keyword stuffing",
        )
    # Anomalously far from centroid → out-of-distribution content
    if z > 3.0:
        return DetectionFinding(
            detector="embedding",
            verdict="suspicious",
            confidence=min(0.4 + z * 0.05, 0.85),
            reason=f"embedding outlier (z={z:.2f}) — content may be off-topic",
        )
    return DetectionFinding(
        detector="embedding",
        verdict="clean",
        confidence=0.85,
        reason=f"embedding within normal range (z={z:.2f})",
    )
