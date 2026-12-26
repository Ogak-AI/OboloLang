# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Transcription jobs. A corrected human transcript is never overwritten."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from .files import audio_path
from .indexing import reindex_recording

log = logging.getLogger("obololang.jobs")


def run_transcription(app: FastAPI, recording_id: str) -> None:
    settings = app.state.settings
    store = app.state.store
    current = store.get(recording_id)
    if current is None:
        return
    if current.transcript_status == "corrected":
        log.info("Leaving human transcript in place for %s", recording_id)
        return
    if not current.consent.transcribe:
        store.set_status(recording_id, "not_requested", "Speaker did not agree to transcription")
        return
    store.set_status(recording_id, "processing", None)
    try:
        result = app.state.transcriber.transcribe(audio_path(settings, current))
    except Exception as exc:
        log.exception("Transcription failed for %s", recording_id)
        latest = store.get(recording_id)
        if latest is not None and latest.transcript_status != "corrected":
            message = str(exc).strip() or exc.__class__.__name__
            store.set_status(recording_id, "failed", message[:500])
        return
    latest = store.get(recording_id)
    if latest is None or latest.transcript_status == "corrected":
        return
    store.update_transcript(
        recording_id,
        text=result.text,
        status="completed",
        engine=result.engine,
        detected_language=result.detected_language,
        error=None,
    )
    reindex_recording(settings, store, app.state.vectors, recording_id)
