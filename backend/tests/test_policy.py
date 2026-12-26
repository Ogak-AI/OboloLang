# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0

from app.domain import (
    Consent,
    Recording,
    chunk_text,
    fts_match_query,
    index_decision,
    resolve_audio_type,
)


def _recording(text: str, *, search: bool = True, labels: list[str] | None = None) -> Recording:
    consent = Consent(
        id="c",
        recording_id="r",
        consented_at="2026-01-01T00:00:00+00:00",
        consenter_name="Speaker",
        consent_statement="statement",
        store_recording=True,
        transcribe=True,
        include_in_search=search,
        allow_future_training=False,
        allow_external_sharing=False,
        tk_labels=labels or [],
        notes="",
    )
    return Recording(
        id="r",
        created_at="2026-01-01T00:00:00+00:00",
        updated_at="2026-01-01T00:00:00+00:00",
        title="Title",
        description="",
        speaker_name="Speaker",
        speaker_community="",
        speaker_role="",
        language_code="ann",
        language_name="Obolo",
        audio_filename="audio.wav",
        audio_mime="audio/wav",
        audio_bytes=8,
        transcript_text=text,
        transcript_status="corrected",
        transcript_engine="human",
        transcript_detected_language=None,
        transcript_error=None,
        searchable=False,
        exclude_reason=None,
        consent=consent,
    )


def test_chunk_text_overlaps_long_transcripts():
    text = " ".join(f"word{i}" for i in range(400))
    chunks = chunk_text(text, size=180, overlap=40)
    assert len(chunks) > 2
    assert all(chunks)
    assert chunks[0] != chunks[1]


def test_chunk_text_empty():
    assert chunk_text("   ") == []


def test_fts_query_drops_question_words():
    assert fts_match_query("What is the river?") == '"river"'


def test_index_decision_blocks_restricted_labels_and_missing_consent():
    allowed, reason = index_decision(_recording("A public story"))
    assert allowed and reason is None

    blocked, reason = index_decision(_recording("A sacred story", labels=["TK_SS"]))
    assert not blocked
    assert "TK_SS" in reason

    blocked, reason = index_decision(_recording("A story", search=False))
    assert not blocked
    assert "did not agree" in reason

    blocked, reason = index_decision(_recording("  "))
    assert not blocked
    assert "No transcript" in reason


def test_browser_mime_parameters_are_stripped():
    assert resolve_audio_type("audio/webm;codecs=opus", "take.webm") == ("audio/webm", ".webm")
