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
  const suggestions = [
    "What places or names appear in the recordings?",
    "What stories have been shared about Obolo life?",
    "Which words or phrases should I check with a speaker?",
  ];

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
      <p className="meta">Obolo community assistant</p>
      <h1 className="page-title">Obolo Community AI</h1>
      <p className="lede">
        Ask questions in plain language. Answers are grounded only in transcripts that speakers agreed to share,
        and every answer shows the community recordings used as evidence.
      </p>
      <div className="panel" style={{ marginTop: 16 }}>
        <div className="assistant-status">
          <span aria-hidden="true" className="assistant-dot" />
          Local assistant · no cloud upload
        </div>
        <div className="chat" aria-live="polite">
          {messages.length === 0 && (
            <div className="suggestions">
              <p className="note">Start with an area you want to explore:</p>
              {suggestions.map((suggestion) => (
                <button
                  key={suggestion}
                  className="suggestion"
                  type="button"
                  onClick={() => setDraft(suggestion)}
                >
                  {suggestion}
                </button>
              ))}
            </div>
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
