# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""OboloLang local archive.

Telemetry is disabled on purpose. Recordings stay in DATA_DIR.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import Settings, load_settings
from .db import Database
from .embeddings import Embedder
from .routers import chat, community, meta, recordings
from .store import Store
from .transcribe import build_transcriber
from .vectors import VectorIndex

log = logging.getLogger("obololang")


def _silence_telemetry(settings: Settings) -> None:
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["ANONYMIZED_TELEMETRY"] = "False"
    os.environ["DO_NOT_TRACK"] = "1"
    os.environ.setdefault("HF_HOME", str(settings.data_dir / "models" / "huggingface"))


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    _silence_telemetry(settings)
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.archive_dir.mkdir(parents=True, exist_ok=True)
    if settings.llm_gguf_path is not None and not settings.llm_gguf_path.is_file():
        log.warning("LLM_GGUF_PATH is not a file yet: %s", settings.llm_gguf_path)

    database = Database(settings.db_path)
    database.migrate()
    store = Store(database)
    store.reset_stuck_transcriptions()
    embedder = Embedder(settings)
    vectors = VectorIndex(settings, embedder)

    app = FastAPI(
        title="OboloLang",
        version=__version__,
        description=(
            "Community-controlled archive for the Obolo language (ISO 639-3: ann). "
            "Language data stays under the authority of the Obolo community. "
            "This service has no telemetry."
        ),
        docs_url="/docs",
        redoc_url=None,
    )
    app.state.settings = settings
    app.state.db = database
    app.state.store = store
    app.state.embedder = embedder
    app.state.vectors = vectors
    app.state.transcriber = build_transcriber(settings)

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["*"],
        )

    app.include_router(meta.router, prefix="/api")
    app.include_router(recordings.router, prefix="/api")
    app.include_router(chat.router, prefix="/api")
    app.include_router(community.router, prefix="/api")
    _mount_frontend(app, settings.static_dir)

    log.info(
        "OboloLang %s ready. Telemetry is off. Whisper backend: %s. LLM: %s.",
        __version__,
        settings.whisper_backend,
        settings.llm_mode,
    )
    return app


def _mount_frontend(app: FastAPI, static_dir: Path | None) -> None:
    if static_dir is None:
        return
    index = static_dir / "index.html"
    if not index.is_file():
        log.warning("STATIC_DIR is set but index.html is missing: %s", static_dir)
        return
    assets = static_dir / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/", include_in_schema=False)
    def frontend_index() -> FileResponse:
        return FileResponse(index)

    @app.get("/{full_path:path}", include_in_schema=False)
    def frontend_file(full_path: str) -> FileResponse:
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (static_dir / full_path).resolve()
        root = static_dir.resolve()
        if root == candidate or root in candidate.parents:
            if candidate.is_file():
                return FileResponse(candidate)
        return FileResponse(index)


if os.environ.get("LIVINGTONGUE_EAGER_APP", "1") == "1":
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
    app = create_app()
