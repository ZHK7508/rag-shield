"""Ed25519 signing and verification for RAG corpus chunks."""

import json
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    load_pem_private_key,
    load_pem_public_key,
    Encoding,
    PublicFormat,
)
from cryptography.exceptions import InvalidSignature
import base64

from src.models import Chunk, Provenance

_KEYS_DIR = Path(__file__).parent.parent / "keys"
_private_key: Ed25519PrivateKey | None = None
_public_key: Ed25519PublicKey | None = None


def _load_private() -> Ed25519PrivateKey:
    global _private_key
    if _private_key is None:
        pem = (_KEYS_DIR / "corpus.pem").read_bytes()
        _private_key = load_pem_private_key(pem, password=None)
    return _private_key


def _load_public() -> Ed25519PublicKey:
    global _public_key
    if _public_key is None:
        pem = (_KEYS_DIR / "corpus.pub").read_bytes()
        _public_key = load_pem_public_key(pem)
    return _public_key


def _canonical(chunk: Chunk) -> bytes:
    """Deterministic JSON over the fields that define chunk identity."""
    payload = {
        "text": chunk.text,
        "source": chunk.provenance.source,
        "author": chunk.provenance.author,
        "timestamp": chunk.provenance.timestamp,
    }
    return json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()


def sign_chunk(chunk: Chunk) -> Chunk:
    """Return a new Chunk with Ed25519 signature in provenance."""
    key = _load_private()
    sig = key.sign(_canonical(chunk))
    signed_prov = chunk.provenance.model_copy(
        update={"signature": base64.b64encode(sig).decode()}
    )
    return chunk.model_copy(update={"provenance": signed_prov})


def verify_provenance(chunk: Chunk) -> tuple[bool, str]:
    """
    Returns (valid, reason).
    valid=True means the signature checks out.
    """
    if chunk.provenance.signature is None:
        return False, "no signature"
    try:
        sig = base64.b64decode(chunk.provenance.signature)
        _load_public().verify(sig, _canonical(chunk))
        return True, "signature valid"
    except InvalidSignature:
        return False, "signature mismatch"
    except Exception as exc:
        return False, f"verification error: {exc}"
