# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from ..domain import (
    CONSENT_STATEMENT,
    Consent,
    Recording,
    parse_recording_id,
    parse_submission,
    recording_public,
    resolve_audio_type,
    utcnow,
)
from ..files import audio_path, remove_archive, write_archive
from ..indexing import reindex_all, reindex_recording
from ..jobs import run_transcription

log = logging.getLogger("obololang.recordings")

router = APIRouter(prefix="/recordings")


class TranscriptUpdate(BaseModel):
    text: str = Field(max_length=200_000)


class TranscribeRequest(BaseModel):
    force: bool = False


@router.get("")
def list_recordings(request: Request, limit: int = Query(default=200, ge=1, le=500)) -> dict:
    recordings = request.app.state.store.list_recordings(limit)
    return {"recordings": [recording_public(item, detail=False) for item in recordings]}


@router.post("", status_code=201)
async def create_recording(
    request: Request,
    background: BackgroundTasks,
    audio: UploadFile = File(...),
    payload: str = Form(...),
) -> dict:
    try:
        data = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="payload must be JSON") from exc
    submission = parse_submission(data)
    raw = await audio.read()
    settings = request.app.state.settings
    if not raw:
        raise HTTPException(status_code=400, detail="Audio file is empty")
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="Audio file is too large")
    mime, extension = resolve_audio_type(audio.content_type, audio.filename)
    recording = _build_recording(submission, mime, extension, len(raw))
    try:
        write_archive(settings, recording, raw)
        request.app.state.store.insert(recording)
    except Exception:
        log.exception("Could not store recording %s", recording.id)
        remove_archive(settings, recording.id)
        raise
    if recording.transcript_status == "corrected":
        reindex_recording(settings, request.app.state.store, request.app.state.vectors, recording.id)
    elif submission.transcribe:
        _schedule(request, background, recording.id)
    else:
        request.app.state.store.set_status(
            recording.id,
            "not_requested",
            "Speaker did not agree to automatic transcription",
        )
        reindex_recording(settings, request.app.state.store, request.app.state.vectors, recording.id)
    stored = request.app.state.store.get(recording.id)
    if stored is None:
        raise HTTPException(status_code=500, detail="Recording was not saved")
    return recording_public(stored, detail=True)


@router.get("/{recording_id}")
def get_recording(request: Request, recording_id: str) -> dict:
    recording = _require(request, recording_id)
    return recording_public(recording, detail=True)


@router.get("/{recording_id}/audio")
def get_audio(request: Request, recording_id: str) -> FileResponse:
    recording = _require(request, recording_id)
    path = audio_path(request.app.state.settings, recording)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Audio file is missing")
    return FileResponse(path, media_type=recording.audio_mime, filename=path.name)


@router.patch("/{recording_id}/transcript")
def update_transcript(request: Request, recording_id: str, body: TranscriptUpdate) -> dict:
    _require(request, recording_id)
    text = body.text.strip()
    request.app.state.store.update_transcript(
        parse_recording_id(recording_id),
        text=text,
        status="corrected",
        engine="human",
        detected_language=None,
        error=None,
    )
    reindex_recording(
        request.app.state.settings,
        request.app.state.store,
        request.app.state.vectors,
        parse_recording_id(recording_id),
    )
    updated = _require(request, recording_id)
    return recording_public(updated, detail=True)


@router.post("/{recording_id}/transcribe")
def transcribe_again(request: Request, recording_id: str, background: BackgroundTasks, body: TranscribeRequest | None = None) -> dict:
    recording = _require(request, recording_id)
    if not recording.consent.transcribe:
        raise HTTPException(status_code=400, detail="This speaker did not agree to transcription")
    force = bool(body.force) if body is not None else False
    if recording.transcript_status == "corrected" and not force:
        raise HTTPException(
            status_code=409,
            detail="A human transcript is already saved. Send force=true to replace it with a machine transcript.",
        )
    if force and recording.transcript_status == "corrected":
        request.app.state.store.set_status(recording.id, "pending", None)
    _schedule(request, background, recording.id)
    updated = _require(request, recording_id)
    return recording_public(updated, detail=True)


@router.delete("/{recording_id}", status_code=204)
def delete_recording(request: Request, recording_id: str) -> None:
    recording = _require(request, recording_id)
    request.app.state.vectors.delete(recording.id)
    request.app.state.store.delete(recording.id)
    remove_archive(request.app.state.settings, recording.id)


@router.post("/index/rebuild")
def rebuild_index(request: Request) -> dict:
    return reindex_all(request.app.state.settings, request.app.state.store, request.app.state.vectors)


def _require(request: Request, recording_id: str) -> Recording:
    canonical = parse_recording_id(recording_id)
    recording = request.app.state.store.get(canonical)
    if recording is None:
        raise HTTPException(status_code=404, detail="Recording not found")
    return recording


def _schedule(request: Request, background: BackgroundTasks, recording_id: str) -> None:
    settings = request.app.state.settings
    if settings.whisper_backend == "fake":
        run_transcription(request.app, recording_id)
        return
    background.add_task(run_transcription, request.app, recording_id)


def _build_recording(submission, mime: str, extension: str, size: int) -> Recording:
    now = utcnow()
    recording_id = str(uuid.uuid4())
    has_human = bool(submission.initial_transcript.strip())
    consent = Consent(
        id=str(uuid.uuid4()),
        recording_id=recording_id,
        consented_at=now,
        consenter_name=submission.consenter_name,
        consent_statement=CONSENT_STATEMENT,
        store_recording=True,
        transcribe=submission.transcribe,
        include_in_search=submission.include_in_search,
        allow_future_training=submission.allow_future_training,
        allow_external_sharing=submission.allow_external_sharing,
        tk_labels=list(submission.tk_labels),
        notes=submission.notes,
    )
    return Recording(
        id=recording_id,
        created_at=now,
        updated_at=now,
        title=submission.title,
        description=submission.description,
        speaker_name=submission.speaker_name,
        speaker_community=submission.speaker_community,
        speaker_role=submission.speaker_role,
        language_code="ann",
        language_name="Obolo",
        audio_filename=f"audio{extension}",
        audio_mime=mime,
        audio_bytes=size,
        transcript_text=submission.initial_transcript.strip(),
        transcript_status="corrected" if has_human else "pending",
        transcript_engine="human" if has_human else None,
        transcript_detected_language=None,
        transcript_error=None,
        searchable=False,
        exclude_reason=None,
        consent=consent,
        dialect=submission.dialect,
        village=submission.village,
        topic=submission.topic,
        community_consent_id=submission.community_consent_id,
        payment_receipt_id=submission.payment_receipt_id,
        community_only=submission.community_only,
    )
