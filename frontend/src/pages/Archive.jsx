import { useEffect, useState } from "react";
import { api, formatBytes, formatWhen } from "../api";

const STATUS = {
  pending: "Waiting to transcribe",
  processing: "Transcribing on this machine",
  completed: "Machine transcript",
  corrected: "Human transcript",
  failed: "Transcription failed",
  not_requested: "Transcription not requested",
};

export default function Archive({ selectedId, onOpen }) {
  const [rows, setRows] = useState([]);
  const [detail, setDetail] = useState(null);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    api("/api/recordings")
      .then((body) => {
        if (!cancelled) setRows(body.recordings);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [refreshKey]);

  useEffect(() => {
    if (!selectedId) {
      setDetail(null);
      return undefined;
    }
    let cancelled = false;
    let timer = 0;
    async function load() {
      try {
        const body = await api(`/api/recordings/${selectedId}`);
        if (cancelled) return;
        setDetail(body);
        setDraft(body.transcript_text || "");
        if (body.transcript_status === "pending" || body.transcript_status === "processing") {
          timer = window.setTimeout(load, 2000);
        }
      } catch (err) {
        if (!cancelled) setError(err.message);
      }
    }
    load();
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [selectedId, refreshKey]);

  async function saveTranscript(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const body = await api(`/api/recordings/${detail.id}/transcript`, {
        method: "PATCH",
        body: JSON.stringify({ text: draft }),
      });
      setDetail(body);
      setNotice("Transcript saved.");
      setRefreshKey((value) => value + 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function transcribe(force) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await api(`/api/recordings/${detail.id}/transcribe`, {
        method: "POST",
        body: JSON.stringify({ force }),
      });
      setRefreshKey((value) => value + 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    const confirmed = window.confirm("Delete this recording from this machine? This removes the audio, transcript, and search entry.");
    if (!confirmed) return;
    setBusy(true);
    try {
      await api(`/api/recordings/${detail.id}`, { method: "DELETE" });
      setDetail(null);
      onOpen("");
      setRefreshKey((value) => value + 1);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  async function rebuild() {
    setBusy(true);
    setError("");
    try {
      const body = await api("/api/recordings/index/rebuild", { method: "POST" });
      setNotice(`Search index rebuilt. ${body.searchable} of ${body.recordings} recordings are searchable.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <h1 className="page-title">Archive</h1>
      <div className="layout">
        <aside className="panel">
          <div style={{ display: "flex", justifyContent: "space-between", gap: 8, alignItems: "center" }}>
            <h2>Recordings</h2>
            <button className="button-quiet" type="button" onClick={rebuild} disabled={busy}>Rebuild search</button>
          </div>
          {rows.length === 0 && <p className="note">No recordings yet.</p>}
          <div className="list">
            {rows.map((item) => (
              <button key={item.id} type="button" aria-current={item.id === selectedId} onClick={() => onOpen(item.id)}>
                <strong>{item.title}</strong>
                <div className="meta">{item.speaker_name}</div>
                <div className="meta">{formatWhen(item.created_at)}</div>
                <div className={item.searchable ? "badge" : "badge warn"}>
                  {item.searchable ? "In local search" : "Not in search"}
                </div>
              </button>
            ))}
          </div>
        </aside>
        <article className="panel">
          {!detail && <p className="note">Choose a recording to play it, read the consent, and correct the transcript.</p>}
          {detail && (
            <>
              <h2>{detail.title}</h2>
              <p className="meta">
                {detail.speaker_name}
                {detail.speaker_role ? ` · ${detail.speaker_role}` : ""}
                {detail.speaker_community ? ` · ${detail.speaker_community}` : ""}
              </p>
              <p className="meta">
                {detail.language_name} ({detail.language_code}) · {formatWhen(detail.created_at)} · {formatBytes(detail.audio_bytes)}
              </p>
              <p>
                <span className={detail.transcript_status === "failed" ? "badge warn" : "badge"}>
                  {STATUS[detail.transcript_status] || detail.transcript_status}
                </span>
                {detail.transcript_engine ? ` · ${detail.transcript_engine}` : ""}
                {detail.transcript_detected_language ? ` · detected ${detail.transcript_detected_language}` : ""}
              </p>
              {detail.description && <p>{detail.description}</p>}
              {detail.exclude_reason && <p className="note">{detail.exclude_reason}</p>}
              {detail.transcript_error && <p className="alert">{detail.transcript_error}</p>}
              <div className="chips">
                {detail.tk_labels.map((label) => (
                  <span key={label} className={["TK_SS", "TK_CS", "TK_S", "TK_WR", "TK_MR"].includes(label) ? "chip restricted" : "chip"}>
                    {label}
                  </span>
                ))}
              </div>
              <audio controls src={detail.audio_url} style={{ width: "100%", margin: "12px 0" }} />
              {detail.transcript_status === "completed" && (
                <p className="note">
                  This is a machine transcript. Obolo is not a language Whisper was built for. Please correct it before treating a spelling as final.
                </p>
              )}
              <form onSubmit={saveTranscript}>
                <label>
                  Transcript
                  <textarea value={draft} onChange={(event) => setDraft(event.target.value)} />
                </label>
                <div className="recorder" style={{ marginTop: 12 }}>
                  <button className="button" type="submit" disabled={busy}>Save transcript</button>
                  {detail.consent.transcribe && detail.transcript_status !== "corrected" && (
                    <button className="button-quiet" type="button" disabled={busy} onClick={() => transcribe(false)}>
                      Transcribe again
                    </button>
                  )}
                  {detail.consent.transcribe && detail.transcript_status === "corrected" && (
                    <button className="button-quiet" type="button" disabled={busy} onClick={() => transcribe(true)}>
                      Replace with machine transcript
                    </button>
                  )}
                  <button className="button-danger" type="button" disabled={busy} onClick={remove}>Delete</button>
                </div>
              </form>
              <details style={{ marginTop: 16 }}>
                <summary>Consent stored with this recording</summary>
                <p className="meta">
                  {detail.consent.consenter_name} · {formatWhen(detail.consent.consented_at)}
                </p>
                <div className="statement">{detail.consent.consent_statement}</div>
                <ul>
                  <li>Store recording: {yesNo(detail.consent.store_recording)}</li>
                  <li>Transcribe on this machine: {yesNo(detail.consent.transcribe)}</li>
                  <li>Local search: {yesNo(detail.consent.include_in_search)}</li>
                  <li>Future community model training: {yesNo(detail.consent.allow_future_training)}</li>
                  <li>Sharing outside this archive: {yesNo(detail.consent.allow_external_sharing)}</li>
                </ul>
                {detail.consent.notes && <p>{detail.consent.notes}</p>}
              </details>
            </>
          )}
          {notice && <p role="status">{notice}</p>}
          {error && <p className="alert" role="alert">{error}</p>}
        </article>
      </div>
    </section>
  );
}

function yesNo(value) {
  return value ? "yes" : "no";
}
