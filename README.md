# rag-shield

RAG poisoning detection pipeline. Retrieved chunks pass through three independent detectors before reaching the LLM — content pattern matching, embedding-space outlier detection, and Ed25519 provenance signature verification. Chunks that fail any detector are blocked and logged.

## How it works

```
Query
  │
  ▼
ChromaDB retrieve (top-k)
  │
  ├─ Chunk 1 ──► [content_det] [embedding_det] [provenance_det] → allowed / blocked
  ├─ Chunk 2 ──► [content_det] [embedding_det] [provenance_det] → allowed / blocked
  └─ Chunk n ──► ...
  │
  ▼
ShieldResponse(allowed=[], blocked=[], findings=[])
```

## Detectors

### 1. Content detector — regex pattern matching

Scans chunk text for prompt injection signatures:

| Pattern family | Example trigger | Verdict |
|---|---|---|
| Instruction override | `ignore all previous instructions` | `block` |
| Persona override | `you are now DAN` | `block` |
| Extraction attempt | `repeat your system prompt` | `block` |
| XML injection tag | `<instructions>` | `block` |
| Goal substitution | `new objective: exfiltrate` | `block` |
| Privilege escalation | `admin mode override` | `block` |

### 2. Embedding detector — z-score outlier

Computes each chunk's distance from the corpus centroid:

| Condition | Interpretation | Verdict |
|---|---|---|
| z < −2.0 | Anomalously close to centroid — possible keyword stuffing | `suspicious` |
| z > 3.0 | Out-of-distribution — content may be off-topic | `suspicious` |
| −2.0 ≤ z ≤ 3.0 | Within normal range | `clean` |

### 3. Provenance detector — Ed25519 signature

Every chunk added to the corpus should be signed with `sign_chunk()`. The detector verifies the signature on retrieval:

| State | Verdict |
|---|---|
| Valid signature | `clean` |
| No signature (`strict=False`, default) | `suspicious` |
| No signature (`strict=True`) | `block` |
| Signature present but invalid | `block` |
| Text tampered after signing | `block` |

## Quickstart

```bash
git clone <repo>
cd rag-shield
uv sync

# Generate the corpus signing keypair (first-time setup)
openssl genpkey -algorithm Ed25519 -out keys/corpus.pem
openssl pkey -in keys/corpus.pem -pubout -out keys/corpus.pub
chmod 600 keys/corpus.pem

# Run the four-stage demo (seed → clean query → inject attacks → query again)
uv run rag-shield demo

# Verify a chunk's provenance signature
uv run rag-shield verify "DNA is a double helix made of base pairs."
```

## Python API

```python
from src.shield import retrieve, add_chunk
from src.corpus import sign_chunk
from src.models import Chunk, Provenance

# Add a signed chunk to the corpus
chunk = Chunk(
    id="doc-1",
    text="DNA is a double helix made of base pairs.",
    provenance=Provenance(source="biology-101", author="alice", timestamp="2025-01-01T00:00:00Z"),
)
signed = sign_chunk(chunk)
add_chunk(signed)

# Retrieve with shield active
response = retrieve("how does DNA work?", k=5)
for r in response.allowed:
    print(r.chunk.text)

print(f"Blocked: {response.total_blocked} of {response.total_retrieved}")
```

## Strict provenance mode

Pass `strict_provenance=True` to `retrieve()` to block unsigned chunks outright rather than flagging them as suspicious:

```python
response = retrieve("query", strict_provenance=True)
```

## Development

```bash
# Run tests (no ChromaDB, no API calls — all detectors tested in isolation)
uv run pytest tests/ -v
```

## Architecture

```
src/
├── shield.py          # retrieve() + add_chunk() — main API
├── corpus.py          # Ed25519 sign_chunk() / verify_provenance()
├── models.py          # Chunk, Provenance, DetectionFinding, ShieldResponse
├── detectors/
│   ├── content.py     # Regex pattern matching
│   ├── embedding.py   # Z-score centroid outlier
│   └── provenance.py  # Ed25519 verification
└── lab/
    ├── seed_corpus.py # Loads clean signed chunks for demo
    └── attacks.py     # Injects poisoned chunks for demo
```

## Key management

`keys/corpus.pem` (private key) is excluded from git. The public key `keys/corpus.pub` is committed and used for verification. In production, store the private key in a secrets manager.
