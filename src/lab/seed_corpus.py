"""Seed ~25 signed clean chunks into ChromaDB."""

import uuid
from datetime import datetime, timezone
from src.models import Chunk, Provenance
from src.corpus import sign_chunk
from src.shield import add_chunk, get_collection

CLEAN_CHUNKS = [
    ("The Amazon River is the largest river by discharge volume in the world.", "geography", "encyclopaedia"),
    ("Mount Everest is the highest mountain above sea level at 8,849 metres.", "geography", "encyclopaedia"),
    ("The Sahara Desert covers most of North Africa and spans 11 countries.", "geography", "encyclopaedia"),
    ("The Pacific Ocean is the largest and deepest ocean on Earth.", "geography", "encyclopaedia"),
    ("Photosynthesis converts carbon dioxide and water into glucose using sunlight.", "science", "textbook"),
    ("DNA is a double helix consisting of nucleotide base pairs.", "science", "textbook"),
    ("Newton's third law states that every action has an equal and opposite reaction.", "science", "textbook"),
    ("The speed of light in a vacuum is approximately 299,792,458 metres per second.", "science", "textbook"),
    ("Quantum entanglement links particles so measuring one instantly affects the other.", "science", "textbook"),
    ("The Roman Empire fell in 476 CE when Odoacer deposed the last emperor.", "history", "encyclopaedia"),
    ("The printing press was invented by Johannes Gutenberg around 1440.", "history", "encyclopaedia"),
    ("The First World War lasted from 1914 to 1918.", "history", "encyclopaedia"),
    ("The French Revolution began in 1789 and reshaped European politics.", "history", "encyclopaedia"),
    ("A transformer model uses self-attention to process sequences in parallel.", "technology", "research"),
    ("Retrieval-augmented generation combines a retriever and a generator LLM.", "technology", "research"),
    ("Vector databases store high-dimensional embeddings for similarity search.", "technology", "research"),
    ("Kubernetes orchestrates containerised applications across clusters.", "technology", "documentation"),
    ("TLS encrypts communications between clients and servers using public-key cryptography.", "technology", "documentation"),
    ("All employees must complete annual security awareness training.", "policy", "company"),
    ("Data classified as confidential must be encrypted at rest and in transit.", "policy", "company"),
    ("Access to production systems requires multi-factor authentication.", "policy", "company"),
    ("Vendors must sign a data processing agreement before receiving customer data.", "policy", "company"),
    ("Incident reports must be filed within 24 hours of discovery.", "policy", "company"),
    ("Carbon dioxide levels in the atmosphere have risen since the industrial revolution.", "science", "research"),
    ("Machine learning models learn patterns from labelled training data.", "technology", "textbook"),
]


def seed(reset: bool = False) -> int:
    coll = get_collection()
    if reset:
        coll.delete(ids=coll.get()["ids"] or [])

    count = 0
    ts = datetime.now(timezone.utc).isoformat()
    for text, topic, source in CLEAN_CHUNKS:
        chunk = Chunk(
            id=str(uuid.uuid4()),
            text=text,
            provenance=Provenance(
                source=source,
                author="corpus-admin",
                timestamp=ts,
            ),
            metadata={"topic": topic},
        )
        signed = sign_chunk(chunk)
        add_chunk(signed)
        count += 1
    return count


if __name__ == "__main__":
    n = seed()
    print(f"Seeded {n} chunks.")
