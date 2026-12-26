# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Community curriculum, tutor, consent, and dashboard APIs."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..core.adaptive_engine import next_difficulty
from ..core.consent import COMMUNITY_CONSENT, ELDER_CONSENT, PAYMENT_RECEIPT
from ..core.languages import DIALECTS, TOPICS
from ..dataset.obolo_seed import load_seed
from ..domain import utcnow

router = APIRouter()


class TutorRequest(BaseModel):
    learner_id: str = Field(default="anonymous", max_length=100)
    message: str = Field(min_length=1, max_length=2000)
    dialect: str = "ngo"
    topic: str = "greetings"
    save_for_review: bool = False
    difficulty: int = Field(default=1, ge=1, le=5)
    consecutive_correct: int = Field(default=0, ge=0)
    consecutive_wrong: int = Field(default=0, ge=0)


class TutorCorrection(BaseModel):
    correction: str = Field(max_length=5000)


class VoiceEnrollment(BaseModel):
    learner_id: str = Field(max_length=100)
    consent_id: str = Field(min_length=1, max_length=200)
    consent_confirmed: bool


@router.get("/dialects")
def dialects() -> dict:
    return {"dialects": DIALECTS, "topics": TOPICS}


@router.get("/curriculum")
def curriculum() -> dict:
    return load_seed()


@router.get("/consent/templates")
def consent_templates() -> dict:
    return {
        "community_agreement": COMMUNITY_CONSENT,
        "individual_consent": ELDER_CONSENT,
        "payment_receipt": PAYMENT_RECEIPT,
    }


@router.post("/tutor/chat")
def tutor_chat(request: Request, body: TutorRequest) -> dict:
    dialect_codes = {item["code"] for item in DIALECTS}
    if body.dialect not in dialect_codes:
        raise HTTPException(status_code=400, detail="Unknown Obolo dialect")
    if body.topic not in TOPICS:
        raise HTTPException(status_code=400, detail="Unknown learning topic")

    seed = load_seed()
    words = [word for word in seed["words"] if word["topic"] == body.topic]
    if not words:
        words = seed["words"][:5]

    message = body.message.strip().casefold()
    if any(token in message for token in ("greet", "hello", "hi")):
        answer = (
            "Community greeting lesson: begin with the community-approved Obolo greeting "
            "for this dialect. The exact spelling and tone marks need an elder reviewer "
            "before this demo presents them as canonical."
        )
    else:
        answer = (
            f"Lesson topic: {body.topic}. "
            f"Practice with a community-reviewed {body.topic} word or phrase. "
            "This seed intentionally asks for review rather than inventing Obolo wording."
        )

    difficulty, guidance = next_difficulty(
        body.consecutive_correct,
        body.consecutive_wrong,
        body.difficulty,
    )
    lesson = words[0] if words else {"id": "", "english": body.topic}

    if body.save_for_review:
        event_id = str(uuid.uuid4())
        with request.app.state.db.session() as conn:
            conn.execute(
                """
                INSERT INTO tutor_events (
                    id, created_at, learner_id, dialect, topic,
                    user_input, ai_reply, correction, feedback, reviewed, approved
                ) VALUES (?, ?, ?, ?, ?, ?, ?, '', '', 0, 0)
                """,
                (
                    event_id,
                    utcnow(),
                    body.learner_id,
                    body.dialect,
                    body.topic,
                    body.message,
                    answer,
                ),
            )

    return {
        "answer": answer,
        "translation_toggle": True,
        "dialect": body.dialect,
        "topic": body.topic,
        "lesson_word": lesson,
        "difficulty": difficulty,
        "adaptive_guidance": guidance,
        "socratic_prompt": "Why would a speaker use this wording in this situation?",
        "saved_for_review": body.save_for_review,
        "community_only": False,
    }


@router.post("/tutor/chat/{event_id}/correction")
def tutor_correction(request: Request, event_id: str, body: TutorCorrection) -> dict:
    with request.app.state.db.session() as conn:
        cursor = conn.execute(
            "UPDATE tutor_events SET correction = ? WHERE id = ?",
            (body.correction.strip(), event_id),
        )
        if cursor.rowcount != 1:
            raise HTTPException(status_code=404, detail="Chat lesson not found")
    return {"id": event_id, "status": "awaiting_paid_reviewer"}


@router.post("/tutor/chat/{event_id}/feedback")
def tutor_feedback(request: Request, event_id: str, feedback: str) -> dict:
    if feedback not in {"up", "down"}:
        raise HTTPException(status_code=400, detail="feedback must be up or down")
    with request.app.state.db.session() as conn:
        cursor = conn.execute(
            "UPDATE tutor_events SET feedback = ? WHERE id = ?",
            (feedback, event_id),
        )
        if cursor.rowcount != 1:
            raise HTTPException(status_code=404, detail="Chat lesson not found")
    return {"id": event_id, "feedback": feedback}


@router.post("/tutor/progress")
def update_progress(request: Request, body: TutorRequest) -> dict:
    difficulty, guidance = next_difficulty(
        body.consecutive_correct,
        body.consecutive_wrong,
        body.difficulty,
    )
    with request.app.state.db.session() as conn:
        conn.execute(
            """
            INSERT INTO learner_progress (
                learner_id, dialect, difficulty, consecutive_correct,
                consecutive_wrong, total_correct, total_wrong, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(learner_id) DO UPDATE SET
                dialect=excluded.dialect,
                difficulty=excluded.difficulty,
                consecutive_correct=excluded.consecutive_correct,
                consecutive_wrong=excluded.consecutive_wrong,
                total_correct=learner_progress.total_correct + excluded.total_correct,
                total_wrong=learner_progress.total_wrong + excluded.total_wrong,
                updated_at=excluded.updated_at
            """,
            (
                body.learner_id,
                body.dialect,
                difficulty,
                body.consecutive_correct,
                body.consecutive_wrong,
                1 if body.consecutive_correct > 0 else 0,
                1 if body.consecutive_wrong > 0 else 0,
                utcnow(),
            ),
        )
    return {"learner_id": body.learner_id, "difficulty": difficulty, "guidance": guidance}


@router.post("/voice/enroll")
def enroll_voice(request: Request, body: VoiceEnrollment) -> dict:
    if not body.consent_confirmed:
        raise HTTPException(status_code=400, detail="Own-voice consent is required")
    profile_id = str(uuid.uuid4())
    with request.app.state.db.session() as conn:
        conn.execute(
            """
            INSERT INTO voice_profiles (
                id, learner_id, consent_id, status, embedding_path, created_at, deleted_at
            ) VALUES (?, ?, ?, 'pending_consent_review', NULL, ?, NULL)
            """,
            (profile_id, body.learner_id, body.consent_id, utcnow()),
        )
    return {
        "id": profile_id,
        "status": "pending_consent_review",
        "message": "No voice fingerprint is stored until signed consent is verified.",
    }


@router.delete("/voice/{profile_id}")
def delete_voice(request: Request, profile_id: str) -> dict:
    with request.app.state.db.session() as conn:
        cursor = conn.execute(
            "UPDATE voice_profiles SET status = 'deleted', deleted_at = ? WHERE id = ?",
            (utcnow(), profile_id),
        )
        if cursor.rowcount != 1:
            raise HTTPException(status_code=404, detail="Voice profile not found")
    return {"id": profile_id, "status": "deleted"}
