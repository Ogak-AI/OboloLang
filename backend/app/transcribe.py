# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Local transcription.

faster-whisper runs on this machine. Audio is not uploaded by this software.
Obolo (ann) is not one of Whisper's language codes, so the default is
automatic detection plus a short initial prompt. Transcripts need human review.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from pathlib import Path

from .config import Settings

log = logging.getLogger("obololang.transcribe")


@dataclass(frozen=True)
class TranscriptResult:
    text: str
    engine: str
    detected_language: str | None = None


class FakeTranscriber:
    """Used by tests and by WHISPER_BACKEND=fake. Never touches the network."""

    def transcribe(self, path: Path) -> TranscriptResult:
        return TranscriptResult(
            text="Fake local transcript for archive testing.",
            engine="fake",
            detected_language=None,
        )


class FasterWhisperTranscriber:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model = None
        self._lock = threading.Lock()

    def transcribe(self, path: Path) -> TranscriptResult:
        with self._lock:
            model = self._load()
            kwargs: dict = {}
            if self.settings.whisper_initial_prompt:
                kwargs["initial_prompt"] = self.settings.whisper_initial_prompt
            if self.settings.whisper_language:
                kwargs["language"] = self.settings.whisper_language
            try:
                segments, info = model.transcribe(str(path), vad_filter=True, **kwargs)
                texts = _collect(segments)
            except Exception:
                log.warning("Voice activity detection failed; transcribing without it", exc_info=True)
                segments, info = model.transcribe(str(path), vad_filter=False, **kwargs)
                texts = _collect(segments)
            language = getattr(info, "language", None)
            return TranscriptResult(
                text=" ".join(texts).strip(),
                engine=f"faster-whisper:{self.settings.whisper_model}",
                detected_language=language,
            )

    def _load(self):
        if self._model is not None:
            return self._model
        from faster_whisper import WhisperModel

        download_root = self.settings.data_dir / "models" / "whisper"
        download_root.mkdir(parents=True, exist_ok=True)
        log.info(
            "Loading faster-whisper model %s on %s (%s)",
            self.settings.whisper_model,
            self.settings.whisper_device,
            self.settings.whisper_compute_type,
        )
        self._model = WhisperModel(
            self.settings.whisper_model,
            device=self.settings.whisper_device,
            compute_type=self.settings.whisper_compute_type,
            download_root=str(download_root),
        )
        return self._model


def _collect(segments) -> list[str]:
    texts: list[str] = []
    for segment in segments:
        piece = (getattr(segment, "text", "") or "").strip()
        if piece:
            texts.append(piece)
    return texts


def build_transcriber(settings: Settings):
    backend = settings.whisper_backend
    if backend == "fake":
        return FakeTranscriber()
    if backend == "faster-whisper":
        return FasterWhisperTranscriber(settings)
    raise RuntimeError(f"Unknown WHISPER_BACKEND: {backend}")
