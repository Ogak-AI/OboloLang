# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Runtime settings loaded from the environment.

Names are unprefixed so a Docker Compose file can stay readable.
Nothing here enables telemetry or a remote account.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env_str(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip()


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    return float(raw)


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    static_dir: Path | None
    max_upload_bytes: int
    whisper_backend: str
    whisper_model: str
    whisper_device: str
    whisper_compute_type: str
    whisper_language: str | None
    whisper_initial_prompt: str
    embeddings_enabled: bool
    embedding_model: str
    ollama_base_url: str | None
    ollama_model: str | None
    llm_gguf_path: Path | None
    llm_timeout_seconds: float
    cors_origins: tuple[str, ...]

    @property
    def archive_dir(self) -> Path:
        return self.data_dir / "archive"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "obololang.db"

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def llm_mode(self) -> str:
        if self.ollama_base_url and self.ollama_model:
            return "ollama"
        if self.llm_gguf_path is not None and self.llm_gguf_path.is_file():
            return "llama_cpp"
        return "none"


def load_settings() -> Settings:
    data_dir = Path(_env_str("DATA_DIR", "data")).expanduser()
    static_raw = _env_str("STATIC_DIR", "")
    static_dir = Path(static_raw).expanduser() if static_raw else None
    language = _env_str("WHISPER_LANGUAGE", "")
    ollama_url = _env_str("OLLAMA_BASE_URL", "").rstrip("/")
    ollama_model = _env_str("OLLAMA_MODEL", "")
    gguf_raw = _env_str("LLM_GGUF_PATH", "")
    origins_raw = _env_str(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    origins = tuple(part.strip() for part in origins_raw.split(",") if part.strip())
    max_upload_mb = _env_int("MAX_UPLOAD_MB", 100)
    return Settings(
        data_dir=data_dir,
        static_dir=static_dir,
        max_upload_bytes=max(1, max_upload_mb) * 1024 * 1024,
        whisper_backend=_env_str("WHISPER_BACKEND", "faster-whisper"),
        whisper_model=_env_str("WHISPER_MODEL", "base"),
        whisper_device=_env_str("WHISPER_DEVICE", "cpu"),
        whisper_compute_type=_env_str("WHISPER_COMPUTE_TYPE", "int8"),
        whisper_language=language or None,
        whisper_initial_prompt=_env_str(
            "WHISPER_INITIAL_PROMPT",
            "Obolo language, Nigeria, Latin script.",
        ),
        embeddings_enabled=_env_bool("EMBEDDINGS_ENABLED", True),
        embedding_model=_env_str(
            "EMBEDDING_MODEL",
            "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        ),
        ollama_base_url=ollama_url or None,
        ollama_model=ollama_model or None,
        llm_gguf_path=Path(gguf_raw).expanduser() if gguf_raw else None,
        llm_timeout_seconds=_env_float("LLM_TIMEOUT_SECONDS", 120),
        cors_origins=origins,
    )
