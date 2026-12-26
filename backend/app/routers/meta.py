# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Request

from .. import __version__
from ..domain import CONSENT_STATEMENT, TK_LABELS
from ..core.languages import DIALECTS, TOPICS

router = APIRouter()


@router.get("/health")
def health(request: Request) -> dict:
    settings = request.app.state.settings
    return {
        "status": "ok",
        "version": __version__,
        "telemetry": False,
        "whisper_backend": settings.whisper_backend,
        "whisper_model": settings.whisper_model,
        "embeddings_enabled": settings.embeddings_enabled,
        "llm": settings.llm_mode,
        "language": {"code": "ann", "name": "Obolo"},
        "glottocode": "obol1243",
        "dialects": DIALECTS,
        "topics": TOPICS,
    }


@router.get("/meta")
def meta(request: Request) -> dict:
    settings = request.app.state.settings
    return {
        "name": "OboloLang",
        "version": __version__,
        "language": {"code": "ann", "name": "Obolo"},
        "telemetry": False,
        "consent_statement": CONSENT_STATEMENT,
        "tk_labels": TK_LABELS,
        "max_upload_mb": settings.max_upload_bytes // (1024 * 1024),
        "llm": settings.llm_mode,
        "embeddings_enabled": settings.embeddings_enabled,
        "glottocode": "obol1243",
        "dialects": DIALECTS,
        "topics": TOPICS,
    }


@router.get("/stats")
def stats(request: Request) -> dict:
    body = request.app.state.store.stats()
    body["telemetry"] = False
    body["language"] = {"code": "ann", "name": "Obolo"}
    return body
