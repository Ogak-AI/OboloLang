import { useState } from "react";
import { api } from "../api";

const LABEL = {
  retrieval: "Quoted from the archive",
  ollama: "Written by a local model",
  llama_cpp: "Written by a local model",
};

export default function Ask({ onOpen }) {
  const [draft, setDraft] = useState("");
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function send(event) {
    event.preventDefault();
    const message = draft.trim();
    if (!message || busy) return;
    setDraft("");
    setError("");
    setBusy(true);
    setMessages((current) => [...current, { role: "user", content: message }]);
    try {
      const body = await api("/api/chat", { method: "POST", body: JSON.stringify({ message }) });
      setMessages((current) => [
        ...current,
        { role: "assistant", content: body.answer, sources: body.sources, mode: body.mode },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <h1 className="page-title">Ask the archive</h1>
      <p className="lede">
        Questions are matched against transcripts the speaker agreed to share in local search.
        Citations stay attached to the answer. Check the recording before repeating a wording or a story.
      </p>
      <div className="panel" style={{ marginTop: 16 }}>
        <div className="chat" aria-live="polite">
          {messages.length === 0 && (
            <p className="note">Try a name, a place, or a phrase you remember from a recording.</p>
          )}
          {messages.map((message, index) => (
            <div key={index}>
              <div className={`bubble ${message.role}`}>{message.content}</div>
              {message.sources && message.sources.length > 0 && (
                <div className="sources">
                  <div className="meta">{LABEL[message.mode] || message.mode}</div>
                  {message.sources.map((source) => (
                    <article key={source.chunk_id} className="source">
                      <strong>{source.title}</strong>
                      <div className="meta">
                        {source.speaker_name}
                        {source.speaker_community ? ` · ${source.speaker_community}` : ""}
                      </div>
                      <p>{source.excerpt}</p>
                      {source.tk_labels.length > 0 && (
                        <div className="chips">
                          {source.tk_labels.map((label) => <span key={label} className="chip">{label}</span>)}
                        </div>
                      )}
                      <button className="button-quiet" type="button" onClick={() => onOpen(source.recording_id)}>
                        Open recording
                      </button>
                    </article>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
        <form className="composer" onSubmit={send}>
          <label>
            Question
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  event.currentTarget.form.requestSubmit();
                }
              }}
              placeholder="Ask about something in the archive"
            />
          </label>
          <button className="button" type="submit" disabled={busy || !draft.trim()}>
            {busy ? "Searching" : "Ask"}
          </button>
        </form>
        {error && <p className="alert" role="alert">{error}</p>}
      </div>
    </section>
  );
}
