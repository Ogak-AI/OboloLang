export default function About({ meta }) {
  return (
    <section>
      <h1 className="page-title">About this archive</h1>
      <div className="panel">
        <h2>Who it is for</h2>
        <p>
          OboloLang is a local tool for the Obolo language (ISO 639-3: ann), spoken in the Niger Delta in Nigeria.
          It is meant to be installed by a family, a language committee, a school, or a community archive, and run on hardware they control.
        </p>
        <h2>What stays here</h2>
        <p>
          Audio, consent, and transcripts are written to a folder on this machine and indexed in a local database.
          There is no required account, no analytics, and no phone-home. The first run may download a speech model and an embedding model.
          After those files are cached, the archive works offline. Recording content is not part of that download.
        </p>
        <h2>Consent and labels</h2>
        <p>
          Every recording keeps the consent that was given when it was saved. Search and chat skip recordings the speaker did not agree to index.
          Secret, sacred, culturally sensitive, seasonal, and gender-restricted Traditional Knowledge labels also stay out of general search.
          The label names follow the public vocabulary of Local Contexts. Their icon artwork is not included.
          Read the labels at <a href="https://localcontexts.org/labels/traditional-knowledge-labels/">localcontexts.org</a>.
        </p>
        <h2>Software is not the language</h2>
        <p>
          The code is Apache-2.0. That license does not apply to recordings, transcripts, or models trained from them.
          Those remain with the speakers and the Obolo community. Read <code>GOVERNANCE.md</code> in the project for how decisions are made.
          Forks and private deployments are encouraged. A fork should not present itself as the community archive unless the community says it is.
        </p>
        <h2>Limits of this version</h2>
        <p>
          There is no login. Run it on a computer you trust, or on a private network, not on the open internet.
          There is no speech synthesis, no phone app, and no model training. A machine transcript is a draft.
          Correct it before relying on a spelling, a translation, or a story.
        </p>
        {meta && (
          <p className="meta">
            Version {meta.version}. Language model: {meta.llm === "none" ? "not loaded, answers are quoted passages" : meta.llm}.
            Embeddings: {meta.embeddings_enabled ? "enabled" : "off"}. Upload limit: {meta.max_upload_mb} MB.
          </p>
        )}
      </div>
    </section>
  );
}
