# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Consent rules, Traditional Knowledge labels, and small pure helpers.

The server owns the consent statement. A client cannot replace it with a
weaker sentence and still have the archive accept the recording.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from fastapi import HTTPException

CONSENT_STATEMENT = """I am the speaker, or the speaker has given me permission to submit this recording.

I have read the choices on this form. I agree that this copy may be kept on this OboloLang archive. This software stores the audio, this consent, and any transcript on the machine that runs the archive. It does not send them to a cloud service, and it does not include telemetry.

I understand that I can ask the people who keep this archive to delete the recording. Deletion removes the audio, the transcript, and the search entry from this machine.

Authority over this recording stays with the speaker and the Obolo community. The Apache-2.0 license on the software does not give anyone ownership of this recording, the transcript, or the language."""

# Label codes follow the public Traditional Knowledge Labels from Local Contexts
# (https://localcontexts.org/labels/traditional-knowledge-labels/).
# Icon artwork is not included. Wording here is a short local explanation,
# not a copy of the Local Contexts label text.
TK_LABELS: list[dict[str, object]] = [
    {
        "code": "TK_A",
        "name": "TK Attribution",
        "group": "Provenance",
        "summary": "Name the Obolo community as the source of this knowledge.",
        "restricts_search": False,
    },
    {
        "code": "TK_F",
        "name": "TK Family",
        "group": "Provenance",
        "summary": "A family is the primary authority for this material.",
        "restricts_search": False,
    },
    {
        "code": "TK_CL",
        "name": "TK Clan",
        "group": "Provenance",
        "summary": "A clan is the primary authority for this material.",
        "restricts_search": False,
    },
    {
        "code": "TK_MC",
        "name": "TK Multiple Communities",
        "group": "Provenance",
        "summary": "More than one community has an interest in this material.",
        "restricts_search": False,
    },
    {
        "code": "TK_CV",
        "name": "TK Community Voice",
        "group": "Provenance",
        "summary": "This recording carries the community's own account.",
        "restricts_search": False,
    },
    {
        "code": "TK_CO",
        "name": "TK Community Use Only",
        "group": "Permission",
        "summary": "Use stays inside the community. This local archive may still search it.",
        "restricts_search": False,
    },
    {
        "code": "TK_NC",
        "name": "TK Non-Commercial",
        "group": "Permission",
        "summary": "Not for commercial use.",
        "restricts_search": False,
    },
    {
        "code": "TK_O",
        "name": "TK Outreach",
        "group": "Permission",
        "summary": "Suitable for teaching and outreach the community approves.",
        "restricts_search": False,
    },
    {
        "code": "TK_CB",
        "name": "TK Open to Collaboration",
        "group": "Permission",
        "summary": "The community is open to collaboration that asks first.",
        "restricts_search": False,
    },
    {
        "code": "TK_OC",
        "name": "TK Open to Commercialization",
        "group": "Permission",
        "summary": "Commercial use may be considered. This does not grant a license by itself.",
        "restricts_search": False,
    },
    {
        "code": "TK_S",
        "name": "TK Seasonal",
        "group": "Protocol",
        "summary": "Access depends on season or occasion. Kept out of general search.",
        "restricts_search": True,
    },
    {
        "code": "TK_CS",
        "name": "TK Culturally Sensitive",
        "group": "Protocol",
        "summary": "Handle with care. Kept out of general search and chat.",
        "restricts_search": True,
    },
    {
        "code": "TK_SS",
        "name": "TK Secret / Sacred",
        "group": "Protocol",
        "summary": "Not for general circulation. Kept out of search and chat.",
        "restricts_search": True,
    },
    {
        "code": "TK_WG",
        "name": "TK Women General",
        "group": "Protocol",
        "summary": "Women's knowledge intended for a general audience. The label stays visible.",
        "restricts_search": False,
    },
    {
        "code": "TK_MG",
        "name": "TK Men General",
        "group": "Protocol",
        "summary": "Men's knowledge intended for a general audience. The label stays visible.",
        "restricts_search": False,
    },
    {
        "code": "TK_WR",
        "name": "TK Women Restricted",
        "group": "Protocol",
        "summary": "Restricted women's knowledge. Kept out of general search and chat.",
        "restricts_search": True,
    },
    {
        "code": "TK_MR",
        "name": "TK Men Restricted",
        "group": "Protocol",
        "summary": "Restricted men's knowledge. Kept out of general search and chat.",
        "restricts_search": True,
    },
]

LABELS_BY_CODE = {str(item["code"]): item for item in TK_LABELS}
RESTRICTED_LABELS = {
    code for code, item in LABELS_BY_CODE.items() if item["restricts_search"]
}

ALLOWED_MIME = {
    "audio/webm": ".webm",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/wave": ".wav",
    "audio/mpeg": ".mp3",
    "audio/mp3": ".mp3",
    "audio/ogg": ".ogg",
    "audio/mp4": ".m4a",
    "audio/x-m4a": ".m4a",
    "audio/aac": ".aac",
}

EXTENSION_MIME = {
    ".webm": "audio/webm",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
}

_STOPWORDS = {
    "what",
    "who",
    "whom",
    "where",
    "when",
    "why",
    "how",
    "is",
    "are",
    "was",
    "were",
    "the",
    "a",
    "an",
    "of",
    "to",
    "in",
    "on",
    "for",
    "and",
    "or",
    "does",
    "do",
    "did",
    "tell",
    "me",
    "about",
    "please",
    "any",
    "from",
    "with",
    "this",
    "that",
    "these",
    "those",
    "can",
    "could",
    "would",
    "should",
}


def utcnow() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_recording_id(value: str) -> str:
    try:
        return str(uuid.UUID(value))
    except (ValueError, AttributeError, TypeError) as exc:
        raise HTTPException(status_code=404, detail="Recording not found") from exc


@dataclass
class Consent:
    id: str
    recording_id: str
    consented_at: str
    consenter_name: str
    consent_statement: str
    store_recording: bool
    transcribe: bool
    include_in_search: bool
    allow_future_training: bool
    allow_external_sharing: bool
    tk_labels: list[str]
    notes: str


@dataclass
class Recording:
    id: str
    created_at: str
    updated_at: str
    title: str
    description: str
    speaker_name: str
    speaker_community: str
    speaker_role: str
    language_code: str
    language_name: str
    audio_filename: str
    audio_mime: str
    audio_bytes: int
    transcript_text: str
    transcript_status: str
    transcript_engine: str | None
    transcript_detected_language: str | None
    transcript_error: str | None
    searchable: bool
    exclude_reason: str | None
    consent: Consent
    dialect: str = "ngo"
    village: str = ""
    topic: str = "stories"
    community_consent_id: str = ""
    payment_receipt_id: str = ""
    community_only: bool = False


@dataclass
class NewRecording:
    title: str
    description: str
    speaker_name: str
    speaker_community: str
    speaker_role: str
    consenter_name: str
    store_recording: bool
    transcribe: bool
    include_in_search: bool
    allow_future_training: bool
    allow_external_sharing: bool
    tk_labels: list[str] = field(default_factory=list)
    notes: str = ""
    initial_transcript: str = ""
    dialect: str = "ngo"
    village: str = ""
    topic: str = "stories"
    community_consent_id: str = ""
    payment_receipt_id: str = ""
    community_only: bool = False


def _text(data: dict, key: str, limit: int, *, required: bool) -> str:
    value = data.get(key, "")
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise HTTPException(status_code=400, detail=f"{key} must be a string")
    value = value.strip()
    if required and not value:
        raise HTTPException(status_code=400, detail=f"{key} is required")
    if len(value) > limit:
        raise HTTPException(status_code=400, detail=f"{key} is too long")
    return value


def _flag(data: dict, key: str) -> bool:
    if key not in data or not isinstance(data[key], bool):
        raise HTTPException(status_code=400, detail=f"{key} must be true or false")
    return data[key]


def parse_submission(data: dict) -> NewRecording:
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="payload must be a JSON object")
    if data.get("acknowledged") is not True:
        raise HTTPException(
            status_code=400,
            detail="Explicit consent acknowledgement is required",
        )
    store = _flag(data, "store_recording")
    if not store:
        raise HTTPException(
            status_code=400,
            detail="Storage consent is required. The archive does not keep a recording without it.",
        )
    labels_raw = data.get("tk_labels", [])
    if not isinstance(labels_raw, list):
        raise HTTPException(status_code=400, detail="tk_labels must be a list")
    labels: list[str] = []
    for item in labels_raw:
        if not isinstance(item, str) or item not in LABELS_BY_CODE:
            raise HTTPException(status_code=400, detail=f"Unknown Traditional Knowledge label: {item}")
        if item not in labels:
            labels.append(item)
    if len(labels) > 12:
        raise HTTPException(status_code=400, detail="Too many Traditional Knowledge labels")
    from .core.languages import DIALECTS, TOPICS
    dialect = _text(data, "dialect", 40, required=False) or "ngo"
    if dialect not in {item["code"] for item in DIALECTS}:
        raise HTTPException(status_code=400, detail="Unknown Obolo dialect")
    topic = _text(data, "topic", 40, required=False) or "stories"
    if topic not in TOPICS:
        raise HTTPException(status_code=400, detail="Unknown recording topic")
    community_only = data.get("community_only", False)
    if not isinstance(community_only, bool):
        raise HTTPException(status_code=400, detail="community_only must be true or false")
    return NewRecording(
        title=_text(data, "title", 200, required=True),
        description=_text(data, "description", 4000, required=False),
        speaker_name=_text(data, "speaker_name", 200, required=True),
        speaker_community=_text(data, "speaker_community", 200, required=False),
        speaker_role=_text(data, "speaker_role", 80, required=False),
        consenter_name=_text(data, "consenter_name", 200, required=True),
        store_recording=True,
        transcribe=_flag(data, "transcribe"),
        include_in_search=_flag(data, "include_in_search"),
        allow_future_training=_flag(data, "allow_future_training"),
        allow_external_sharing=_flag(data, "allow_external_sharing"),
        tk_labels=labels,
        notes=_text(data, "notes", 2000, required=False),
        initial_transcript=_text(data, "initial_transcript", 200_000, required=False),
        dialect=dialect,
        village=_text(data, "village", 200, required=False),
        topic=topic,
        community_consent_id=_text(data, "community_consent_id", 200, required=False),
        payment_receipt_id=_text(data, "payment_receipt_id", 200, required=False),
        community_only=community_only,
    )


def index_decision(recording: Recording) -> tuple[bool, str | None]:
    """Decide whether a transcript may enter local search and chat.

    Restricted Traditional Knowledge labels stay in the archive and stay out
    of the general index. A local deployment cannot enforce seasonal or
    gendered access rules, so those recordings are excluded until a keeper
    changes the label.
    """

    consent = recording.consent
    if not consent.store_recording:
        return False, "Recording is not approved for storage"
    if not recording.transcript_text.strip():
        return False, "No transcript yet"
    if not consent.include_in_search:
        return False, "Speaker did not agree to local search"
    blocked = [code for code in consent.tk_labels if code in RESTRICTED_LABELS]
    if blocked:
        names = ", ".join(blocked)
        return False, f"Traditional Knowledge label restricts general search: {names}"
    return True, None


def chunk_text(text: str, size: int = 700, overlap: int = 120) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= size:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + size)
        if end < len(cleaned):
            space = cleaned.rfind(" ", start, end)
            if space > start + size // 2:
                end = space
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(cleaned):
            break
        next_start = max(end - overlap, start + 1)
        if next_start <= start:
            break
        start = next_start
    return chunks


def fts_match_query(text: str) -> str | None:
    raw_tokens = re.findall(r"\w+", text, flags=re.UNICODE)
    tokens = [token for token in raw_tokens if len(token) >= 2 and token.casefold() not in _STOPWORDS]
    if not tokens:
        tokens = [token for token in raw_tokens if len(token) >= 2]
    if not tokens:
        return None
    safe: list[str] = []
    for token in tokens[:12]:
        cleaned = token.replace('"', "")
        if cleaned:
            safe.append(cleaned)
    if not safe:
        return None
    return " OR ".join(f'"{token}"' for token in safe)


def resolve_audio_type(content_type: str | None, filename: str | None) -> tuple[str, str]:
    mime = (content_type or "").split(";", 1)[0].strip().lower()
    if mime in ALLOWED_MIME:
        return mime, ALLOWED_MIME[mime]
    extension = ""
    if filename and "." in filename:
        extension = "." + filename.rsplit(".", 1)[1].lower()
    if mime in {"", "application/octet-stream"} and extension in EXTENSION_MIME:
        return EXTENSION_MIME[extension], extension
    raise HTTPException(
        status_code=400,
        detail="Audio must be webm, wav, mp3, ogg, m4a, or aac",
    )


def consent_public(consent: Consent) -> dict:
    return {
        "id": consent.id,
        "recording_id": consent.recording_id,
        "consented_at": consent.consented_at,
        "consenter_name": consent.consenter_name,
        "consent_statement": consent.consent_statement,
        "store_recording": consent.store_recording,
        "transcribe": consent.transcribe,
        "include_in_search": consent.include_in_search,
        "allow_future_training": consent.allow_future_training,
        "allow_external_sharing": consent.allow_external_sharing,
        "tk_labels": list(consent.tk_labels),
        "notes": consent.notes,
    }


def recording_public(recording: Recording, *, detail: bool) -> dict:
    payload = {
        "id": recording.id,
        "created_at": recording.created_at,
        "updated_at": recording.updated_at,
        "title": recording.title,
        "description": recording.description,
        "speaker_name": recording.speaker_name,
        "speaker_community": recording.speaker_community,
        "speaker_role": recording.speaker_role,
        "language_code": recording.language_code,
        "language_name": recording.language_name,
        "audio_mime": recording.audio_mime,
        "audio_bytes": recording.audio_bytes,
        "audio_url": f"/api/recordings/{recording.id}/audio",
        "transcript_status": recording.transcript_status,
        "transcript_engine": recording.transcript_engine,
        "transcript_detected_language": recording.transcript_detected_language,
        "transcript_error": recording.transcript_error,
        "searchable": recording.searchable,
        "exclude_reason": recording.exclude_reason,
        "tk_labels": list(recording.consent.tk_labels),
        "dialect": recording.dialect,
        "village": recording.village,
        "topic": recording.topic,
        "community_consent_id": recording.community_consent_id,
        "payment_receipt_id": recording.payment_receipt_id,
        "community_only": recording.community_only,
    }
    if detail:
        payload["transcript_text"] = recording.transcript_text
        payload["consent"] = consent_public(recording.consent)
    else:
        preview = recording.transcript_text.strip()
        payload["transcript_preview"] = preview[:180]
    return payload


def metadata_document(recording: Recording) -> dict:
    return {
        "schema_version": 1,
        "project": "OboloLang",
        "language": {
            "code": recording.language_code,
            "name": recording.language_name,
            "iso_639_3": "ann",
        },
        "id": recording.id,
        "created_at": recording.created_at,
        "updated_at": recording.updated_at,
        "title": recording.title,
        "description": recording.description,
        "speaker": {
            "name": recording.speaker_name,
            "community": recording.speaker_community,
            "role": recording.speaker_role,
        },
        "audio": {
            "filename": recording.audio_filename,
            "mime": recording.audio_mime,
            "bytes": recording.audio_bytes,
        },
        "transcript": {
            "text_file": "transcript.txt",
            "status": recording.transcript_status,
            "engine": recording.transcript_engine,
            "detected_language": recording.transcript_detected_language,
        },
        "consent": consent_public(recording.consent),
        "community": {
            "dialect": recording.dialect,
            "village": recording.village,
            "topic": recording.topic,
            "community_consent_id": recording.community_consent_id,
            "payment_receipt_id": recording.payment_receipt_id,
            "community_only": recording.community_only,
        },
        "searchable": recording.searchable,
        "exclude_reason": recording.exclude_reason,
        "data_authority": (
            "The speaker and the Obolo community retain authority over this "
            "recording, its transcript, and any model later trained from it. "
            "The software license does not transfer that authority."
        ),
        "traditional_knowledge_labels_info": "https://localcontexts.org/labels/traditional-knowledge-labels/",
    }
