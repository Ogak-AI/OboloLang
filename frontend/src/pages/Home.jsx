import { useEffect, useState } from "react";
import { api, formatWhen } from "../api";

export default function Home({ onNavigate }) {
  const [stats, setStats] = useState(null);
  const [recent, setRecent] = useState([]);

  useEffect(() => {
    api("/api/stats").then(setStats).catch(() => setStats(null));
    api("/api/recordings?limit=4").then((body) => setRecent(body.recordings)).catch(() => setRecent([]));
  }, []);

  return (
    <section className="hero">
      <p className="meta">A community-controlled AI for a living language</p>
      <h1>Obolo knowledge, recorded and answered locally.</h1>
      <p className="lede">
        OboloLang is an AI assistant grounded in Obolo recordings and transcripts.
        It helps families, speakers, teachers, and keepers preserve language and ask questions on a computer they control.
      </p>
      <div className="mission">
        <strong>This project exists to serve the Obolo people. It must never be controlled by a commercial entity.</strong>
        <p>
          The software is free to run and to fork. The language, the recordings, the transcripts,
          and any future model trained from them stay under the authority of the speakers and the Obolo community.
        </p>
      </div>
      {stats && (
        <div className="stats" aria-label="Archive counts">
          <div><strong>{stats.recordings}</strong> recordings</div>
          <div><strong>{stats.with_transcript}</strong> with transcripts</div>
          <div><strong>{stats.searchable}</strong> in local search</div>
        </div>
      )}
      <div className="grid">
        <article className="card">
          <h2>1. Record</h2>
          <p>Capture speech with a name or a pseudonym, and store the consent beside the audio.</p>
          <button className="button" type="button" onClick={() => onNavigate("record")}>Record</button>
        </article>
        <article className="card">
          <h2>2. Review</h2>
          <p>Whisper can draft a transcript. Obolo is not one of its languages, so a person should correct it.</p>
          <button className="button" type="button" onClick={() => onNavigate("archive")}>Open the archive</button>
        </article>
        <article className="card">
          <h2>3. Ask</h2>
          <p>Questions are answered from consented transcripts only, with the recording cited.</p>
          <button className="button" type="button" onClick={() => onNavigate("ask")}>Ask the archive</button>
        </article>
      </div>
      {recent.length > 0 && (
        <section className="panel" style={{ marginTop: 18 }}>
          <h2>Recent recordings</h2>
          <div className="list">
            {recent.map((item) => (
              <button key={item.id} type="button" onClick={() => onNavigate("archive", item.id)}>
                <strong>{item.title}</strong>
                <div className="meta">{item.speaker_name} · {formatWhen(item.created_at)}</div>
              </button>
            ))}
          </div>
        </section>
      )}
    </section>
  );
}
