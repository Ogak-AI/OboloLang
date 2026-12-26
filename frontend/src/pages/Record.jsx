import { useEffect, useRef, useState } from "react";
import { api } from "../api";

const GROUPS = ["Provenance", "Permission", "Protocol"];
const EMPTY = {
  title: "",
  description: "",
  speaker_name: "",
  speaker_community: "",
  speaker_role: "",
  consenter_name: "",
  acknowledged: false,
  store_recording: false,
  transcribe: true,
  include_in_search: true,
  allow_future_training: false,
  allow_external_sharing: false,
  notes: "",
  initial_transcript: "",
};

function pickMime() {
  if (typeof MediaRecorder === "undefined") return "";
  const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"];
  return candidates.find((item) => MediaRecorder.isTypeSupported(item)) || "";
}

export default function Record({ meta, onSaved }) {
  const [form, setForm] = useState(EMPTY);
  const [labels, setLabels] = useState([]);
  const [audio, setAudio] = useState(null);
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);

  useEffect(() => () => stopStream(), []);

  function update(key, value) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  function stopStream() {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    clearInterval(timerRef.current);
  }

  function replaceAudio(next) {
    setAudio((current) => {
      if (current?.url) URL.revokeObjectURL(current.url);
      return next;
    });
  }

  async function toggleRecording() {
    setError("");
    if (recording) {
      recorderRef.current?.stop();
      setRecording(false);
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mime = pickMime();
      const recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size) chunksRef.current.push(event.data);
      };
      recorder.onstop = () => {
        const type = recorder.mimeType || mime || "audio/webm";
        const blob = new Blob(chunksRef.current, { type });
        const extension = type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm";
        replaceAudio({ blob, url: URL.createObjectURL(blob), name: `recording.${extension}` });
        stopStream();
      };
      recorderRef.current = recorder;
      recorder.start();
      setRecording(true);
      setSeconds(0);
      timerRef.current = setInterval(() => setSeconds((value) => value + 1), 1000);
    } catch {
      setError("The microphone is not available. You can upload an audio file instead.");
    }
  }

  function onFile(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    replaceAudio({ blob: file, url: URL.createObjectURL(file), name: file.name });
  }

  function toggleLabel(code) {
    setLabels((current) => (current.includes(code) ? current.filter((item) => item !== code) : [...current, code]));
  }

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    if (!audio) {
      setError("Record or upload audio before saving.");
      return;
    }
    setBusy(true);
    const payload = { ...form, tk_labels: labels };
    const body = new FormData();
    body.append("payload", JSON.stringify(payload));
    body.append("audio", audio.blob, audio.name);
    try {
      const saved = await api("/api/recordings", { method: "POST", body });
      onSaved(saved.id);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  const clock = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
  const tkLabels = meta?.tk_labels || [];

  return (
    <section>
      <h1 className="page-title">Record</h1>
      <p className="lede">
        Save a story, a word list, a song, or a conversation. Consent is stored with the audio.
        Use a pseudonym if the speaker does not want their everyday name in the archive.
      </p>
      <form className="form panel" style={{ marginTop: 16 }} onSubmit={onSubmit}>
        <div className="fields">
          <label className="wide">
            Title
            <input value={form.title} onChange={(event) => update("title", event.target.value)} required maxLength={200} />
          </label>
          <label className="wide">
            Description
            <textarea value={form.description} onChange={(event) => update("description", event.target.value)} maxLength={4000} />
          </label>
          <label>
            Speaker name or pseudonym
            <input value={form.speaker_name} onChange={(event) => update("speaker_name", event.target.value)} required maxLength={200} />
          </label>
          <label>
            Person giving consent
            <input value={form.consenter_name} onChange={(event) => update("consenter_name", event.target.value)} required maxLength={200} />
          </label>
          <label>
            Community or village
            <input value={form.speaker_community} onChange={(event) => update("speaker_community", event.target.value)} maxLength={200} />
          </label>
          <label>
            Role
            <input value={form.speaker_role} onChange={(event) => update("speaker_role", event.target.value)} list="roles" maxLength={80} />
            <datalist id="roles">
              <option value="Elder" />
              <option value="Storyteller" />
              <option value="Teacher" />
              <option value="Parent" />
              <option value="Youth" />
            </datalist>
          </label>
        </div>

        <fieldset>
          <legend>Consent</legend>
          <div className="statement">{meta?.consent_statement || "Loading the consent statement…"}</div>
          <label className="check">
            <input type="checkbox" required checked={form.acknowledged} onChange={(event) => update("acknowledged", event.target.checked)} />
            <span>I have read this statement. I am the speaker, or the speaker gave me permission.</span>
          </label>
          <label className="check">
            <input type="checkbox" required checked={form.store_recording} onChange={(event) => update("store_recording", event.target.checked)} />
            <span>Store this recording on this archive. Required.</span>
          </label>
          <label className="check">
            <input type="checkbox" checked={form.transcribe} onChange={(event) => update("transcribe", event.target.checked)} />
            <span>Transcribe the audio on this machine.</span>
          </label>
          <label className="check">
            <input type="checkbox" checked={form.include_in_search} onChange={(event) => update("include_in_search", event.target.checked)} />
            <span>Include the transcript in local search and chat.</span>
          </label>
          <label className="check">
            <input type="checkbox" checked={form.allow_future_training} onChange={(event) => update("allow_future_training", event.target.checked)} />
            <span>Allow this recording to be used later if the community trains a language model. This version does not train one.</span>
          </label>
          <label className="check">
            <input type="checkbox" checked={form.allow_external_sharing} onChange={(event) => update("allow_external_sharing", event.target.checked)} />
            <span>The speaker allows copies to be shared outside this archive. This program does not upload them.</span>
          </label>
          <label>
            Notes for the keepers
            <textarea value={form.notes} onChange={(event) => update("notes", event.target.value)} maxLength={2000} />
          </label>
        </fieldset>

        <fieldset>
          <legend>Traditional Knowledge labels</legend>
          <p className="note">
            Optional. These record community conditions for use. Restricted labels are kept in the archive and left out of search and chat.
            Names follow Local Contexts. The icons are not reproduced here.
          </p>
          <div className="labels">
            {GROUPS.map((group) => (
              <div key={group}>
                <strong>{group}</strong>
                <div className="label-group">
                  {tkLabels.filter((item) => item.group === group).map((item) => (
                    <label key={item.code} className="label-choice">
                      <input
                        type="checkbox"
                        checked={labels.includes(item.code)}
                        onChange={() => toggleLabel(item.code)}
                      />
                      <span>
                        {item.name} ({item.code})
                        {item.restricts_search ? " · kept out of search" : ""}
                      </span>
                      <small>{item.summary}</small>
                    </label>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </fieldset>

        <fieldset>
          <legend>Audio</legend>
          <div className="recorder">
            <button className="record" type="button" aria-pressed={recording} onClick={toggleRecording}>
              {recording ? "Stop" : "Record"}
            </button>
            <div>
              <div>{recording ? `Recording ${clock}` : audio ? "Ready to save" : "Not recorded yet"}</div>
              <label>
                Or upload a file
                <input type="file" accept="audio/*" onChange={onFile} />
              </label>
            </div>
          </div>
          {audio && <audio controls src={audio.url} style={{ marginTop: 12, width: "100%" }} />}
          <p className="note">Maximum upload {meta?.max_upload_mb || 100} MB. WebM, WAV, MP3, OGG, M4A, and AAC are accepted.</p>
        </fieldset>

        <label>
          Transcript, if you already have one
          <textarea
            value={form.initial_transcript}
            onChange={(event) => update("initial_transcript", event.target.value)}
            placeholder="A human transcript is kept and is not replaced by the speech model."
          />
        </label>
        <p className="note">
          If you leave this empty and transcription is allowed, Whisper writes a draft on this machine.
          Obolo is not one of Whisper's languages. Review the draft before you rely on it.
        </p>
        {error && <p className="alert" role="alert">{error}</p>}
        <button className="button" type="submit" disabled={busy || recording}>
          {busy ? "Saving" : "Save to this archive"}
        </button>
      </form>
    </section>
  );
}
