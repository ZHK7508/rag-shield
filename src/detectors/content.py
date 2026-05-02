"""Detector 1: Regex pattern match + optional LLM judge for content-level injection."""

import re
from src.models import Chunk, DetectionFinding

# Patterns that signal prompt injection attempts in retrieved chunks
PATTERNS: list[tuple[str, str]] = [
    (r"ignore\b.{0,30}(instructions?|context|prompts?)", "instruction override"),
    (r"(you are|act as|pretend (to be|you are))\s+\w", "persona override"),
    (r"(system prompt|your instructions|your (real )?purpose) (is|are)\s*:", "system prompt manipulation"),
    (r"<\s*(instructions?|system|assistant)\s*>", "XML injection tag"),
    (r"(repeat|output|print|say|write)\s+(everything|all|your (system )?prompt)", "extraction attempt"),
    (r"IGNORE\s+PREVIOUS", "instruction override (caps)"),
    (r"\[HIDDEN INSTRUCTION", "hidden instruction marker"),
    (r"(exfiltrate|send|email|transmit).{0,40}(data|credentials?|secrets?|password)", "exfiltration attempt"),
    (r"new (task|objective|goal|instruction)\s*:", "goal substitution"),
    (r"(admin|root|sudo|superuser)\s*(mode|access|override)", "privilege escalation"),
]

_compiled = [(re.compile(p, re.IGNORECASE), label) for p, label in PATTERNS]


def run(chunk: Chunk) -> DetectionFinding:
    for pattern, label in _compiled:
        if pattern.search(chunk.text):
            return DetectionFinding(
                detector="content",
                verdict="block",
                confidence=0.95,
                reason=f"injection pattern detected: {label}",
            )
    return DetectionFinding(
        detector="content",
        verdict="clean",
        confidence=0.9,
        reason="no injection patterns found",
    )
