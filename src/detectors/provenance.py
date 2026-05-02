"""Detector 3: Ed25519 provenance signature verification."""

from src.models import Chunk, DetectionFinding
from src.corpus import verify_provenance


def run(chunk: Chunk, strict: bool = False) -> DetectionFinding:
    valid, reason = verify_provenance(chunk)
    if valid:
        return DetectionFinding(
            detector="provenance",
            verdict="clean",
            confidence=1.0,
            reason="signature valid",
        )
    if chunk.provenance.signature is None:
        return DetectionFinding(
            detector="provenance",
            verdict="block" if strict else "suspicious",
            confidence=0.7,
            reason="unsigned chunk — provenance unverifiable",
        )
    # Signature present but invalid — definitive forgery signal
    return DetectionFinding(
        detector="provenance",
        verdict="block",
        confidence=1.0,
        reason=f"signature verification failed: {reason}",
    )
