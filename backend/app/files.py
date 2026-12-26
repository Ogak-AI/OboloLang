# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Filesystem archive.

Each recording is a folder the community can copy without the database:

    data/archive/<id>/audio.webm
    data/archive/<id>/metadata.json
    data/archive/<id>/transcript.txt
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .config import Settings
from .domain import Recording, metadata_document


def recording_dir(settings: Settings, recording_id: str) -> Path:
    folder = (settings.archive_dir / recording_id).resolve()
    root = settings.archive_dir.resolve()
    if folder.parent != root:
        raise ValueError("recording path escaped the archive directory")
    return folder


def write_archive(settings: Settings, recording: Recording, audio: bytes) -> None:
    folder = recording_dir(settings, recording.id)
    folder.mkdir(parents=True, exist_ok=False)
    (folder / recording.audio_filename).write_bytes(audio)
    _write_text_sidecars(folder, recording)


def refresh_sidecars(settings: Settings, recording: Recording) -> None:
    folder = recording_dir(settings, recording.id)
    if not folder.is_dir():
        raise FileNotFoundError(folder)
    _write_text_sidecars(folder, recording)


def remove_archive(settings: Settings, recording_id: str) -> None:
    folder = recording_dir(settings, recording_id)
    if folder.exists():
        shutil.rmtree(folder)


def audio_path(settings: Settings, recording: Recording) -> Path:
    return recording_dir(settings, recording.id) / recording.audio_filename


def _write_text_sidecars(folder: Path, recording: Recording) -> None:
    (folder / "transcript.txt").write_text(recording.transcript_text, encoding="utf-8")
    payload = json.dumps(metadata_document(recording), ensure_ascii=False, indent=2) + "\n"
    (folder / "metadata.json").write_text(payload, encoding="utf-8")
