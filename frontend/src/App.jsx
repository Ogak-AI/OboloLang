import { useEffect, useState } from "react";
import { api } from "./api";
import About from "./pages/About";
import Archive from "./pages/Archive";
import Ask from "./pages/Ask";
import Home from "./pages/Home";
import Record from "./pages/Record";

const VIEWS = [
  ["home", "Home"],
  ["record", "Record"],
  ["archive", "Archive"],
  ["ask", "Community AI"],
  ["about", "About"],
];

function parseHash() {
  const raw = window.location.hash.replace(/^#\/?/, "");
  const [view, id] = raw.split("/");
  if (!VIEWS.some(([key]) => key === view)) {
    return { view: "home", id: "" };
  }
  return { view, id: id || "" };
}

export default function App() {
  const [route, setRoute] = useState(parseHash);
  const [meta, setMeta] = useState(null);
  const [metaError, setMetaError] = useState("");

  useEffect(() => {
    const onHash = () => setRoute(parseHash());
    window.addEventListener("hashchange", onHash);
    api("/api/meta")
      .then(setMeta)
      .catch((error) => setMetaError(error.message));
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  function go(view, id = "") {
    window.location.hash = id ? `/${view}/${id}` : `/${view}`;
  }

  return (
    <>
      <a className="skip" href="#content">Skip to content</a>
      <div className="shell">
        <header className="top">
          <a className="brand" href="#/home">
            <span className="mark" aria-hidden="true">
              <svg width="28" height="16" viewBox="0 0 28 16" fill="none">
                <path d="M1 10c3-6 5-6 8 0s5 6 8 0 5-6 8 0" stroke="#f4efe6" strokeWidth="2" strokeLinecap="round" />
              </svg>
            </span>
            <span>
              <span className="brand-name">Obolo<span>Lang</span></span>
              <small>OBOLO · ISO 639-3 ANN</small>
            </span>
          </a>
          <nav className="nav" aria-label="Primary">
            {VIEWS.map(([key, label]) => (
              <a key={key} href={`#/${key}`} aria-current={route.view === key ? "page" : undefined}>
                {label}
              </a>
            ))}
          </nav>
        </header>
        <main id="content">
          {metaError && <p className="alert" role="alert">The archive API is not reachable. {metaError}</p>}
          {route.view === "home" && <Home onNavigate={go} />}
          {route.view === "record" && <Record meta={meta} onSaved={(id) => go("archive", id)} />}
          {route.view === "archive" && <Archive selectedId={route.id} onOpen={(id) => go("archive", id)} />}
          {route.view === "ask" && <Ask onOpen={(id) => go("archive", id)} />}
          {route.view === "about" && <About meta={meta} />}
        </main>
        <footer className="footer">
          <p>
            This project exists to serve the Obolo people. It must never be controlled by a commercial entity.
            Recordings stay on this machine. There is no account and no telemetry.
          </p>
        </footer>
      </div>
    </>
  );
}
