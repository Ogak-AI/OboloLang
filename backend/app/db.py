# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""SQLite access. One connection, one lock, WAL mode.

FTS5 is the lexical index and works with no model download. Vector search
is optional and lives outside this file.
"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from collections.abc import Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS recordings (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    speaker_name TEXT NOT NULL,
    speaker_community TEXT NOT NULL DEFAULT '',
    speaker_role TEXT NOT NULL DEFAULT '',
    language_code TEXT NOT NULL DEFAULT 'ann',
    language_name TEXT NOT NULL DEFAULT 'Obolo',
    audio_filename TEXT NOT NULL,
    audio_mime TEXT NOT NULL,
    audio_bytes INTEGER NOT NULL,
    transcript_text TEXT NOT NULL DEFAULT '',
    transcript_status TEXT NOT NULL,
    transcript_engine TEXT,
    transcript_detected_language TEXT,
    transcript_error TEXT,
    searchable INTEGER NOT NULL DEFAULT 0,
    exclude_reason TEXT
);

CREATE TABLE IF NOT EXISTS consents (
    id TEXT PRIMARY KEY,
    recording_id TEXT NOT NULL UNIQUE,
    consented_at TEXT NOT NULL,
    consenter_name TEXT NOT NULL,
    consent_statement TEXT NOT NULL,
    store_recording INTEGER NOT NULL,
    transcribe INTEGER NOT NULL,
    include_in_search INTEGER NOT NULL,
    allow_future_training INTEGER NOT NULL,
    allow_external_sharing INTEGER NOT NULL,
    tk_labels TEXT NOT NULL DEFAULT '[]',
    notes TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (recording_id) REFERENCES recordings(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY,
    recording_id TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    FOREIGN KEY (recording_id) REFERENCES recordings(id) ON DELETE CASCADE
);

CREATE VIRTUAL TABLE IF NOT EXISTS chunk_fts USING fts5(
    chunk_id UNINDEXED,
    recording_id UNINDEXED,
    title,
    speaker_name,
    body,
    tokenize = 'unicode61 remove_diacritics 2'
);
"""

RECORDING_COLUMNS = """
    r.id, r.created_at, r.updated_at, r.title, r.description,
    r.speaker_name, r.speaker_community, r.speaker_role,
    r.language_code, r.language_name,
    r.audio_filename, r.audio_mime, r.audio_bytes,
    r.transcript_text, r.transcript_status, r.transcript_engine,
    r.transcript_detected_language, r.transcript_error,
    r.searchable, r.exclude_reason,
    r.dialect, r.village, r.topic, r.community_consent_id,
    r.payment_receipt_id, r.community_only,
    c.id AS consent_id, c.consented_at, c.consenter_name, c.consent_statement,
    c.store_recording, c.transcribe, c.include_in_search,
    c.allow_future_training, c.allow_external_sharing,
    c.tk_labels, c.notes AS consent_notes
"""


class Database:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.execute("PRAGMA journal_mode = WAL")

    def migrate(self) -> None:
        with self._lock:
            self._conn.executescript(SCHEMA)
            existing = {
                row["name"] for row in self._conn.execute("PRAGMA table_info(recordings)").fetchall()
            }
            additions = {
                "dialect": "TEXT NOT NULL DEFAULT 'ngo'",
                "village": "TEXT NOT NULL DEFAULT ''",
                "topic": "TEXT NOT NULL DEFAULT 'stories'",
                "community_consent_id": "TEXT NOT NULL DEFAULT ''",
                "payment_receipt_id": "TEXT NOT NULL DEFAULT ''",
                "community_only": "INTEGER NOT NULL DEFAULT 0",
            }
            for column, definition in additions.items():
                if column not in existing:
                    self._conn.execute(
                        f"ALTER TABLE recordings ADD COLUMN {column} {definition}"
                    )
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tutor_events (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    learner_id TEXT NOT NULL,
                    dialect TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    user_input TEXT NOT NULL,
                    ai_reply TEXT NOT NULL,
                    correction TEXT NOT NULL DEFAULT '',
                    feedback TEXT NOT NULL DEFAULT '',
                    reviewed INTEGER NOT NULL DEFAULT 0,
                    approved INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS learner_progress (
                    learner_id TEXT PRIMARY KEY,
                    dialect TEXT NOT NULL DEFAULT 'ngo',
                    difficulty INTEGER NOT NULL DEFAULT 1,
                    consecutive_correct INTEGER NOT NULL DEFAULT 0,
                    consecutive_wrong INTEGER NOT NULL DEFAULT 0,
                    total_correct INTEGER NOT NULL DEFAULT 0,
                    total_wrong INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS voice_profiles (
                    id TEXT PRIMARY KEY,
                    learner_id TEXT NOT NULL,
                    consent_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    embedding_path TEXT,
                    created_at TEXT NOT NULL,
                    deleted_at TEXT
                );
                """
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            try:
                yield self._conn
                self._conn.commit()
            except Exception:
                self._conn.rollback()
                raise
