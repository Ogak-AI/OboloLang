# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Answer a question from archive passages only."""

from __future__ import annotations

import logging

from .config import Settings
from .llm import generate
from .store import SearchHit, Store
from .vectors import VectorIndex

log = logging.getLogger("obololang.answer")

_EMPTY = (
    "Nothing in the local archive matches that yet. A recording is searchable "
    "only after it has a transcript, the speaker agreed to local search, and "
    "no restricted Traditional Knowledge label keeps it out of general search."
)


def search_archive(store: Store, vectors: VectorIndex, query: str, limit: int = 5) -> list[SearchHit]:
    query = query.strip()
    if not query:
        return []
    if len(query) > 500:
        query = query[:500]
    lexical = store.search_fts(query, limit=max(limit * 3, limit))
    semantic: list[SearchHit] = []
    try:
        semantic = vectors.search(query, limit=max(limit * 3, limit))
    except Exception:
        log.exception("Vector search failed")
    if semantic:
        semantic = store._hydrate(semantic)
    if not semantic:
        return lexical[:limit]
    if not lexical:
        return semantic[:limit]
    return _merge(lexical, semantic, limit)


def answer_question(settings: Settings, hits: list[SearchHit], question: str) -> tuple[str, str]:
    if not hits:
        return _EMPTY, "retrieval"
    generated = None
    if settings.llm_mode != "none":
        generated = generate(settings, _prompt(question, hits))
    if generated is not None:
        return generated[0], generated[1]
    text = retrieval_answer(hits)
    if settings.llm_mode != "none":
        text += (
            "\n\nA local language model was configured but could not be reached, "
            "so the archive passages are quoted directly."
        )
    return text, "retrieval"


def retrieval_answer(hits: list[SearchHit]) -> str:
    lines = [
        "These community recordings in the local archive are the closest matches. "
        "No language model rewrote them.",
        "",
    ]
    for index, hit in enumerate(hits, start=1):
        speaker = hit.speaker_name
        if hit.speaker_community:
            speaker = f"{speaker}, {hit.speaker_community}"
        lines.append(f"{index}. {hit.title} — {speaker}")
        lines.append(hit.text.strip())
        lines.append("")
    return "\n".join(lines).strip()


def hits_public(hits: list[SearchHit]) -> list[dict]:
    payload = []
    for hit in hits:
        payload.append(
            {
                "recording_id": hit.recording_id,
                "chunk_id": hit.chunk_id,
                "title": hit.title,
                "speaker_name": hit.speaker_name,
                "speaker_community": hit.speaker_community,
                "excerpt": hit.text,
                "score": round(float(hit.score), 4),
                "tk_labels": list(hit.tk_labels),
            }
        )
    return payload


def _prompt(question: str, hits: list[SearchHit]) -> str:
    blocks = []
    for index, hit in enumerate(hits, start=1):
        blocks.append(
            f"[{index}] Title: {hit.title}\n"
            f"Speaker: {hit.speaker_name}\n"
            f"Community: {hit.speaker_community or 'not recorded'}\n"
            f"Excerpt: {hit.text}"
        )
    sources = "\n\n".join(blocks)
    return f"""You are the local archive assistant for OboloLang, a community-controlled archive of the Obolo language (ISO 639-3: ann).

Rules:
- Use only the archive excerpts below.
- Do not add outside knowledge about Obolo words, grammar, stories, or customs.
- If the excerpts do not answer the question, say that the archive does not contain an answer yet.
- Never invent a translation, a spelling, or a tradition.
- Speak plainly. Name the recording title when you use it.
- The recordings belong to the speakers and the Obolo community. Do not suggest uploading them anywhere.

Archive excerpts:
{sources}

Question: {question}

Answer:"""


def _merge(lexical: list[SearchHit], semantic: list[SearchHit], limit: int) -> list[SearchHit]:
    combined: dict[str, SearchHit] = {}

    def add(hits: list[SearchHit], weight: float) -> None:
        for rank, hit in enumerate(hits):
            bonus = weight / (60 + rank + 1)
            current = combined.get(hit.chunk_id)
            if current is None:
                hit.score = bonus
                combined[hit.chunk_id] = hit
            else:
                current.score += bonus
                if not current.speaker_community and hit.speaker_community:
                    current.speaker_community = hit.speaker_community
                if not current.tk_labels and hit.tk_labels:
                    current.tk_labels = hit.tk_labels

    add(semantic, 1.15)
    add(lexical, 1.0)
    ordered = sorted(combined.values(), key=lambda hit: hit.score, reverse=True)
    return ordered[:limit]
