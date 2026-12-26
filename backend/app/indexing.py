# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Keep the lexical index and the vector index aligned with consent."""

from __future__ import annotations

import logging

from .domain import chunk_text, index_decision
from .files import refresh_sidecars
from .store import Store, new_chunk_id
from .vectors import VectorIndex
from .config import Settings

log = logging.getLogger("obololang.index")


def reindex_recording(settings: Settings, store: Store, vectors: VectorIndex, recording_id: str) -> None:
    recording = store.get(recording_id)
    if recording is None:
        vectors.delete(recording_id)
        return
    allowed, reason = index_decision(recording)
    chunks: list[tuple[str, int, str]] = []
    if allowed:
        for index, text in enumerate(chunk_text(recording.transcript_text)):
            chunks.append((new_chunk_id(), index, text))
    store.replace_search_index(recording, searchable=allowed, reason=reason, chunks=chunks)
    try:
        if allowed:
            vectors.replace(recording.id, recording.title, recording.speaker_name, chunks)
        else:
            vectors.delete(recording.id)
    except Exception:
        log.exception("Vector index update failed for %s", recording_id)
    updated = store.get(recording_id)
    if updated is not None:
        refresh_sidecars(settings, updated)


def reindex_all(settings: Settings, store: Store, vectors: VectorIndex) -> dict:
    ids = store.list_ids()
    searchable = 0
    for recording_id in ids:
        reindex_recording(settings, store, vectors, recording_id)
        current = store.get(recording_id)
        if current is not None and current.searchable:
            searchable += 1
    return {"recordings": len(ids), "searchable": searchable}
