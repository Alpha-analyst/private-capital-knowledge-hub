"""Optional answer step with Claude: answers only from retrieved passages, with citations.

Needs `pip install anthropic`, ANTHROPIC_API_KEY and HUB_CLAUDE_MODEL (a current Claude
model id). Without them the hub uses its extractive answer, which needs no API."""
from __future__ import annotations

import os

SYSTEM = (
    "You answer questions for consultants from a private capital research library. "
    "Use ONLY the passages provided. Cite every figure as [id, where]. "
    "If the passages do not contain the answer, reply exactly: I don't know - the library does not cover this."
)


def available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY") and os.environ.get("HUB_CLAUDE_MODEL"))


def answer(question: str, hits: list[dict]) -> str:
    import anthropic

    passages = "\n".join(f"[{h['doc']}, {h['where']}] ({h['publisher']}, {h['published']}): {h['text']}" for h in hits)
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=os.environ["HUB_CLAUDE_MODEL"], max_tokens=400, system=SYSTEM,
        messages=[{"role": "user", "content": f"Passages:\n{passages}\n\nQuestion: {question}"}],
    )
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
