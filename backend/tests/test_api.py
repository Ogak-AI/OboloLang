# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.domain import CONSENT_STATEMENT
from app.main import create_app

from helpers import build_settings, post_recording, submission


def test_health_reports_no_telemetry(archive):
    client, _settings = archive
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["telemetry"] is False
    assert body["language"]["code"] == "ann"
    assert body["llm"] == "none"


def test_recording_requires_explicit_consent(archive):
    client, settings = archive
    refused = post_recording(client, submission(store_recording=False))
    assert refused.status_code == 400
    assert "Storage consent" in refused.json()["detail"]

    unacknowledged = post_recording(client, submission(acknowledged=False))
    assert unacknowledged.status_code == 400

    unknown_label = post_recording(client, submission(tk_labels=["TK_NOT_A_LABEL"]))
    assert unknown_label.status_code == 400

    empty = client.post(
        "/api/recordings",
        data={"payload": json.dumps(submission())},
        files={"audio": ("clip.wav", b"", "audio/wav")},
    )
    assert empty.status_code == 400
    assert list(settings.archive_dir.glob("*")) == []


def test_human_transcript_is_stored_with_consent_and_sidecar(archive):
    client, settings = archive
    created = post_recording(client, submission())
    assert created.status_code == 201
    body = created.json()
    assert body["language_code"] == "ann"
    assert body["transcript_status"] == "corrected"
    assert body["transcript_engine"] == "human"
    assert body["searchable"] is True
    assert body["consent"]["consent_statement"] == CONSENT_STATEMENT
    assert body["consent"]["allow_future_training"] is False
    assert body["consent"]["allow_external_sharing"] is False
    assert body["consent"]["tk_labels"] == ["TK_A", "TK_NC"]

    folder = settings.archive_dir / body["id"]
    metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["language"]["iso_639_3"] == "ann"
    assert "Obolo community" in metadata["data_authority"]
    assert metadata["consent"]["store_recording"] is True
    assert "children learn Obolo" in (folder / "transcript.txt").read_text(encoding="utf-8")
    assert (folder / "audio.wav").is_file()

    audio = client.get(body["audio_url"])
    assert audio.status_code == 200
    assert audio.headers["content-type"].startswith("audio/wav")
    assert audio.content[:4] == b"RIFF"


def test_search_respects_consent_and_restricted_labels(archive):
    client, _settings = archive
    public = post_recording(client, submission()).json()
    secret = post_recording(
        client,
        submission(
            title="Private ceremony",
            speaker_name="Keeper",
            tk_labels=["TK_SS"],
            initial_transcript="The ceremonial canoe song is private alphaunique.",
        ),
    )
    assert secret.status_code == 201
    assert secret.json()["searchable"] is False
    withheld = post_recording(
        client,
        submission(
            title="Family only",
            include_in_search=False,
            initial_transcript="This family proverb betatoken stays out of search.",
        ),
    )
    assert withheld.json()["searchable"] is False

    found = client.get("/api/search", params={"q": "children learn Obolo"})
    assert found.status_code == 200
    results = found.json()["results"]
    assert [item["recording_id"] for item in results] == [public["id"]]
    assert results[0]["speaker_name"] == "Elder Test"
    assert "TK_A" in results[0]["tk_labels"]

    assert client.get("/api/search", params={"q": "alphaunique"}).json()["results"] == []
    assert client.get("/api/search", params={"q": "betatoken"}).json()["results"] == []

    chat = client.post("/api/chat", json={"message": "Where do children learn Obolo?"})
    assert chat.status_code == 200
    answer = chat.json()
    assert answer["mode"] == "retrieval"
    assert answer["sources"][0]["recording_id"] == public["id"]
    assert "River story" in answer["answer"]
    assert "alphaunique" not in answer["answer"]

    empty = client.post("/api/chat", json={"message": "alphaunique ceremonial canoe"})
    assert empty.json()["sources"] == []
    assert "Nothing in the local archive" in empty.json()["answer"]


def test_transcript_edit_reindexes_and_machine_transcript_does_not_clobber_it(archive):
    client, _settings = archive
    created = post_recording(client, submission(initial_transcript="alphaone is the first wording"))
    recording_id = created.json()["id"]

    blocked = client.post(f"/api/recordings/{recording_id}/transcribe", json={"force": False})
    assert blocked.status_code == 409
    assert client.get(f"/api/recordings/{recording_id}").json()["transcript_text"].startswith("alphaone")

    edited = client.patch(
        f"/api/recordings/{recording_id}/transcript",
        json={"text": "betatwo is the corrected Obolo wording"},
    )
    assert edited.status_code == 200
    assert edited.json()["transcript_engine"] == "human"
    assert client.get("/api/search", params={"q": "alphaone"}).json()["results"] == []
    corrected = client.get("/api/search", params={"q": "betatwo"})
    assert corrected.json()["results"][0]["recording_id"] == recording_id

    replaced = client.post(f"/api/recordings/{recording_id}/transcribe", json={"force": True})
    assert replaced.status_code == 200
    assert replaced.json()["transcript_status"] == "completed"
    assert replaced.json()["transcript_engine"] == "fake"
    assert "Fake local transcript" in replaced.json()["transcript_text"]


def test_fake_transcription_runs_when_no_human_transcript_is_provided(archive):
    client, settings = archive
    created = post_recording(client, submission(initial_transcript="", transcribe=True))
    assert created.status_code == 201
    body = created.json()
    assert body["transcript_status"] == "completed"
    assert body["transcript_engine"] == "fake"
    assert body["searchable"] is True
    text = (settings.archive_dir / body["id"] / "transcript.txt").read_text(encoding="utf-8")
    assert "Fake local transcript" in text


def test_transcription_can_be_declined(archive):
    client, _settings = archive
    created = post_recording(client, submission(initial_transcript="", transcribe=False))
    body = created.json()
    assert body["transcript_status"] == "not_requested"
    assert body["searchable"] is False
    again = client.post(f"/api/recordings/{body['id']}/transcribe", json={})
    assert again.status_code == 400


def test_delete_removes_audio_transcript_and_search_entry(archive):
    client, settings = archive
    created = post_recording(
        client,
        submission(initial_transcript="gammatoken belongs to a recording that will be deleted"),
    )
    recording_id = created.json()["id"]
    folder = settings.archive_dir / recording_id
    assert folder.is_dir()

    deleted = client.delete(f"/api/recordings/{recording_id}")
    assert deleted.status_code == 204
    assert not folder.exists()
    assert client.get(f"/api/recordings/{recording_id}").status_code == 404
    assert client.get("/api/search", params={"q": "gammatoken"}).json()["results"] == []
    assert client.get("/api/recordings/not-a-uuid").status_code == 404


def test_diacritics_still_match_keyword_search(archive):
    client, _settings = archive
    created = post_recording(
        client,
        submission(
            title="Orthography",
            initial_transcript="Òbólò úniqueqzx is written with tone marks.",
        ),
    )
    assert created.json()["searchable"] is True
    found = client.get("/api/search", params={"q": "obolo uniqueqzx"})
    assert found.json()["results"][0]["recording_id"] == created.json()["id"]


def test_failed_local_model_falls_back_to_quoted_passages(tmp_path):
    settings = build_settings(
        tmp_path,
        ollama_base_url="http://127.0.0.1:9",
        ollama_model="missing-model",
    )
    application = create_app(settings)
    with TestClient(application) as client:
        created = post_recording(client, submission())
        assert created.status_code == 201
        chat = client.post("/api/chat", json={"message": "Where do children learn Obolo?"})
        body = chat.json()
        assert body["mode"] == "retrieval"
        assert body["sources"]
        assert "could not be reached" in body["answer"]
        assert "River story" in body["answer"]
    application.state.db.close()


def test_community_seed_and_adaptive_tutor(archive):
    client, _settings = archive

    meta = client.get("/api/meta")
    assert meta.status_code == 200
    assert meta.json()["glottocode"] == "obol1243"
    assert len(meta.json()["dialects"]) == 6
    assert len(meta.json()["topics"]) == 12

    curriculum = client.get("/api/curriculum")
    assert curriculum.status_code == 200
    assert len(curriculum.json()["words"]) == 50
    assert len(curriculum.json()["stories"]) == 3
    assert curriculum.json()["glottocode"] == "obol1243"

    dialects = client.get("/api/dialects")
    assert dialects.status_code == 200
    assert {item["code"] for item in dialects.json()["dialects"]} == {
        "ngo", "ataba", "unyeada", "okoroete", "iko", "ibot-obolo",
    }

    chat = client.post(
        "/api/tutor/chat",
        json={
            "message": "Hello",
            "dialect": "ngo",
            "topic": "greetings",
            "save_for_review": True,
        },
    )
    assert chat.status_code == 200
    body = chat.json()
    assert body["dialect"] == "ngo"
    assert body["saved_for_review"] is True


def test_recording_tags_dialect_topic_and_consent_references(archive):
    client, _settings = archive
    created = post_recording(
        client,
        submission(
            dialect="ikO".replace("ikO", "iko"),
            village="Iko",
            topic="history",
            community_consent_id="COUNCIL-2026-01",
            payment_receipt_id="PAY-001",
            community_only=True,
            tk_labels=["TK_SS"],
        ),
    )
    assert created.status_code == 201
    body = created.json()
    assert body["dialect"] == "iko"
    assert body["topic"] == "history"
    assert body["community_only"] is True
    assert body["community_consent_id"] == "COUNCIL-2026-01"
    assert body["payment_receipt_id"] == "PAY-001"


def test_own_voice_requires_consent_and_can_be_deleted(archive):
    client, _settings = archive
    refused = client.post(
        "/api/voice/enroll",
        json={"learner_id": "learner-1", "consent_id": "voice-1", "consent_confirmed": False},
    )
    assert refused.status_code == 400

    enrolled = client.post(
        "/api/voice/enroll",
        json={"learner_id": "learner-1", "consent_id": "voice-1", "consent_confirmed": True},
    )
    assert enrolled.status_code == 200
    profile_id = enrolled.json()["id"]
    deleted = client.delete(f"/api/voice/{profile_id}")
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "deleted"


def test_rebuild_index(archive):
    client, _settings = archive
    post_recording(client, submission())
    rebuilt = client.post("/api/recordings/index/rebuild")
    assert rebuilt.status_code == 200
    assert rebuilt.json()["recordings"] == 1
    assert rebuilt.json()["searchable"] == 1


def test_project_documents_state_the_license_and_community_authority():
    root = Path(__file__).resolve().parents[2]
    license_text = (root / "LICENSE").read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    governance = (root / "GOVERNANCE.md").read_text(encoding="utf-8")
    contributing = (root / "CONTRIBUTING.md").read_text(encoding="utf-8")
    assert "Apache License" in license_text
    assert "Version 2.0" in license_text
    assert "must never be controlled by a commercial entity" in readme
    assert "Obolo community" in governance
    assert "ultimate authority" in governance.lower()
    assert "consent" in contributing.lower()
