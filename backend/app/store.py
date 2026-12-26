# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Recording, consent, and FTS storage."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass

from .db import RECORDING_COLUMNS, Database
from .domain import Consent, Recording, fts_match_query, utcnow


@dataclass
class SearchHit:
    chunk_id: str
    recording_id: str
    title: str
    speaker_name: str
    speaker_community: str
    text: str
    score: float
    tk_labels: list[str]


def _consent_from_row(row) -> Consent:
    return Consent(
        id=row["consent_id"],
        recording_id=row["id"],
        consented_at=row["consented_at"],
        consenter_name=row["consenter_name"],
        consent_statement=row["consent_statement"],
        store_recording=bool(row["store_recording"]),
        transcribe=bool(row["transcribe"]),
        include_in_search=bool(row["include_in_search"]),
        allow_future_training=bool(row["allow_future_training"]),
        allow_external_sharing=bool(row["allow_external_sharing"]),
        tk_labels=json.loads(row["tk_labels"] or "[]"),
        notes=row["consent_notes"] or "",
    )


def recording_from_row(row) -> Recording:
    return Recording(
        id=row["id"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        title=row["title"],
        description=row["description"] or "",
        speaker_name=row["speaker_name"],
        speaker_community=row["speaker_community"] or "",
        speaker_role=row["speaker_role"] or "",
        language_code=row["language_code"],
        language_name=row["language_name"],
        audio_filename=row["audio_filename"],
        audio_mime=row["audio_mime"],
        audio_bytes=row["audio_bytes"],
        transcript_text=row["transcript_text"] or "",
        transcript_status=row["transcript_status"],
        transcript_engine=row["transcript_engine"],
        transcript_detected_language=row["transcript_detected_language"],
        transcript_error=row["transcript_error"],
        searchable=bool(row["searchable"]),
        exclude_reason=row["exclude_reason"],
        consent=_consent_from_row(row),
        dialect=row["dialect"],
        village=row["village"],
        topic=row["topic"],
        community_consent_id=row["community_consent_id"],
        payment_receipt_id=row["payment_receipt_id"],
        community_only=bool(row["community_only"]),
    )


class Store:
    def __init__(self, db: Database) -> None:
        self.db = db

    def insert(self, recording: Recording) -> None:
        consent = recording.consent
        with self.db.session() as conn:
            conn.execute(
                """
                INSERT INTO recordings (
                    id, created_at, updated_at, title, description,
                    speaker_name, speaker_community, speaker_role,
                    language_code, language_name, audio_filename, audio_mime,
                    audio_bytes, transcript_text, transcript_status,
                    transcript_engine, transcript_detected_language,
                    transcript_error, searchable, exclude_reason,
                    dialect, village, topic, community_consent_id,
                    payment_receipt_id, community_only
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    recording.id,
                    recording.created_at,
                    recording.updated_at,
                    recording.title,
                    recording.description,
                    recording.speaker_name,
                    recording.speaker_community,
                    recording.speaker_role,
                    recording.language_code,
                    recording.language_name,
                    recording.audio_filename,
                    recording.audio_mime,
                    recording.audio_bytes,
                    recording.transcript_text,
                    recording.transcript_status,
                    recording.transcript_engine,
                    recording.transcript_detected_language,
                    recording.transcript_error,
                    int(recording.searchable),
                    recording.exclude_reason,
                    recording.dialect,
                    recording.village,
                    recording.topic,
                    recording.community_consent_id,
                    recording.payment_receipt_id,
                    int(recording.community_only),
                ),
            )
            conn.execute(
                """
                INSERT INTO consents (
                    id, recording_id, consented_at, consenter_name,
                    consent_statement, store_recording, transcribe,
                    include_in_search, allow_future_training,
                    allow_external_sharing, tk_labels, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    consent.id,
                    recording.id,
                    consent.consented_at,
                    consent.consenter_name,
                    consent.consent_statement,
                    int(consent.store_recording),
                    int(consent.transcribe),
                    int(consent.include_in_search),
                    int(consent.allow_future_training),
                    int(consent.allow_external_sharing),
                    json.dumps(consent.tk_labels),
                    consent.notes,
                ),
            )

    def get(self, recording_id: str) -> Recording | None:
        with self.db.session() as conn:
            row = conn.execute(
                f"""
                SELECT {RECORDING_COLUMNS}
                FROM recordings r
                JOIN consents c ON c.recording_id = r.id
                WHERE r.id = ?
                """,
                (recording_id,),
            ).fetchone()
        if row is None:
            return None
        return recording_from_row(row)

    def list_recordings(self, limit: int) -> list[Recording]:
        with self.db.session() as conn:
            rows = conn.execute(
                f"""
                SELECT {RECORDING_COLUMNS}
                FROM recordings r
                JOIN consents c ON c.recording_id = r.id
                ORDER BY r.created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [recording_from_row(row) for row in rows]

    def list_ids(self) -> list[str]:
        with self.db.session() as conn:
            rows = conn.execute("SELECT id FROM recordings ORDER BY created_at").fetchall()
        return [row["id"] for row in rows]

    def set_status(self, recording_id: str, status: str, error: str | None) -> None:
        with self.db.session() as conn:
            conn.execute(
                """
                UPDATE recordings
                SET transcript_status = ?, transcript_error = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, error, utcnow(), recording_id),
            )

    def update_transcript(
        self,
        recording_id: str,
        *,
        text: str,
        status: str,
        engine: str | None,
        detected_language: str | None,
        error: str | None,
    ) -> None:
        with self.db.session() as conn:
            cursor = conn.execute(
                """
                UPDATE recordings
                SET transcript_text = ?, transcript_status = ?, transcript_engine = ?,
                    transcript_detected_language = ?, transcript_error = ?, updated_at = ?
                WHERE id = ?
                """,
                (text, status, engine, detected_language, error, utcnow(), recording_id),
            )
            if cursor.rowcount != 1:
                raise KeyError(recording_id)

    def replace_search_index(
        self,
        recording: Recording,
        *,
        searchable: bool,
        reason: str | None,
        chunks: list[tuple[str, int, str]],
    ) -> None:
        with self.db.session() as conn:
            conn.execute("DELETE FROM chunk_fts WHERE recording_id = ?", (recording.id,))
            conn.execute("DELETE FROM chunks WHERE recording_id = ?", (recording.id,))
            conn.execute(
                """
                UPDATE recordings
                SET searchable = ?, exclude_reason = ?, updated_at = ?
                WHERE id = ?
                """,
                (int(searchable), reason, utcnow(), recording.id),
            )
            for chunk_id, index, text in chunks:
                conn.execute(
                    """
                    INSERT INTO chunks (id, recording_id, chunk_index, text)
                    VALUES (?, ?, ?, ?)
                    """,
                    (chunk_id, recording.id, index, text),
                )
                conn.execute(
                    """
                    INSERT INTO chunk_fts (chunk_id, recording_id, title, speaker_name, body)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (chunk_id, recording.id, recording.title, recording.speaker_name, text),
                )

    def delete(self, recording_id: str) -> bool:
        with self.db.session() as conn:
            conn.execute("DELETE FROM chunk_fts WHERE recording_id = ?", (recording_id,))
            cursor = conn.execute("DELETE FROM recordings WHERE id = ?", (recording_id,))
            return cursor.rowcount == 1

    def reset_stuck_transcriptions(self) -> int:
        with self.db.session() as conn:
            cursor = conn.execute(
                """
                UPDATE recordings
                SET transcript_status = 'pending', transcript_error = NULL
                WHERE transcript_status = 'processing'
                """
            )
            return cursor.rowcount

    def stats(self) -> dict:
        with self.db.session() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS recordings,
                    COALESCE(SUM(CASE WHEN searchable = 1 THEN 1 ELSE 0 END), 0) AS searchable,
                    COALESCE(SUM(CASE WHEN length(trim(transcript_text)) > 0 THEN 1 ELSE 0 END), 0)
                        AS with_transcript,
                    COALESCE(SUM(audio_bytes), 0) AS audio_bytes
                FROM recordings
                """
            ).fetchone()
        return {
            "recordings": row["recordings"],
            "searchable": row["searchable"],
            "with_transcript": row["with_transcript"],
            "audio_bytes": row["audio_bytes"],
        }

    def search_fts(self, query: str, limit: int) -> list[SearchHit]:
        match = fts_match_query(query)
        if match is None:
            return []
        with self.db.session() as conn:
            try:
                rows = conn.execute(
                    """
                    SELECT chunk_id, recording_id, title, speaker_name, body,
                           bm25(chunk_fts) AS bm25_score
                    FROM chunk_fts
                    WHERE chunk_fts MATCH ?
                    ORDER BY bm25_score
                    LIMIT ?
                    """,
                    (match, limit),
                ).fetchall()
            except Exception:
                return []
        hits = [
            SearchHit(
                chunk_id=row["chunk_id"],
                recording_id=row["recording_id"],
                title=row["title"],
                speaker_name=row["speaker_name"],
                speaker_community="",
                text=row["body"],
                score=float(-row["bm25_score"]) if row["bm25_score"] is not None else 0.0,
                tk_labels=[],
            )
            for row in rows
        ]
        return self._hydrate(hits)

    def _hydrate(self, hits: list[SearchHit]) -> list[SearchHit]:
        if not hits:
            return []
        ids = sorted({hit.recording_id for hit in hits})
        placeholders = ",".join("?" for _ in ids)
        with self.db.session() as conn:
            rows = conn.execute(
                f"""
                SELECT r.id, r.title, r.speaker_name, r.speaker_community, c.tk_labels
                FROM recordings r
                JOIN consents c ON c.recording_id = r.id
                WHERE r.id IN ({placeholders})
                """,
                ids,
            ).fetchall()
        meta = {row["id"]: row for row in rows}
        hydrated: list[SearchHit] = []
        for hit in hits:
            row = meta.get(hit.recording_id)
            if row is None:
                continue
            hit.title = row["title"]
            hit.speaker_name = row["speaker_name"]
            hit.speaker_community = row["speaker_community"] or ""
            hit.tk_labels = json.loads(row["tk_labels"] or "[]")
            hydrated.append(hit)
        return hydrated


def new_chunk_id() -> str:
    return str(uuid.uuid4())
