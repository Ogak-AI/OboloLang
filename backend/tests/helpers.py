# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import io
import json
import wave

from fastapi.testclient import TestClient

from app.config import Settings


def build_settings(tmp_path, **overrides) -> Settings:
    values = dict(
        data_dir=tmp_path / "data",
        static_dir=None,
        max_upload_bytes=2 * 1024 * 1024,
        whisper_backend="fake",
        whisper_model="base",
        whisper_device="cpu",
        whisper_compute_type="int8",
        whisper_language=None,
        whisper_initial_prompt="Obolo language, Nigeria, Latin script.",
        embeddings_enabled=False,
        embedding_model="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        ollama_base_url=None,
        ollama_model=None,
        llm_gguf_path=None,
        llm_timeout_seconds=2,
        cors_origins=(),
    )
    values.update(overrides)
    return Settings(**values)


def wav_bytes() -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(b"\x00\x00" * 1600)
    return buffer.getvalue()


def submission(**overrides) -> dict:
    payload = {
        "title": "River story",
        "description": "A short account for the archive.",
        "speaker_name": "Elder Test",
        "speaker_community": "Example village",
        "speaker_role": "Elder",
        "consenter_name": "Elder Test",
        "acknowledged": True,
        "store_recording": True,
        "transcribe": True,
        "include_in_search": True,
        "allow_future_training": False,
        "allow_external_sharing": False,
        "tk_labels": ["TK_A", "TK_NC"],
        "notes": "Recorded for the local archive.",
        "initial_transcript": (
            "The river feeds the community and the children learn Obolo at home."
        ),
    }
    payload.update(overrides)
    return payload


def post_recording(client: TestClient, payload: dict, audio: bytes | None = None):
    content = wav_bytes() if audio is None else audio
    return client.post(
        "/api/recordings",
        data={"payload": json.dumps(payload)},
        files={"audio": ("clip.wav", content, "audio/wav")},
    )
