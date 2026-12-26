You are an expert open-source Python engineer specializing in low-resource language tools and local-first AI systems.

Build a minimal but production-quality open-source MVP called **OboloLang** for the Obolo language (ISO 639-3: ann) of Nigeria.

### Goal of the MVP
Create a fully open-source, self-hostable system that lets the Obolo community:
1. Record speech and stories from speakers with clear consent
2. Transcribe the recordings locally
3. Search and ask questions over the collected knowledge
4. Get answers in a simple chat interface

The system must be owned and controlled by the community. No proprietary lock-in. No required external cloud services.

### Open Source Requirements (Mandatory)
- All code must be released under the **Apache License 2.0**
- Create a clear `LICENSE` file
- Create a `CONTRIBUTING.md` that explains how community members and developers can contribute
- Create a `GOVERNANCE.md` that defines:
  - Who controls the project
  - How decisions about data and models are made
  - That the Obolo community has ultimate authority over the language data and any trained models
  - How forks and local deployments are encouraged
- Add a strong statement in the README that this project exists to serve the Obolo people and must never be controlled by a commercial entity
- Prefer community-friendly data licenses and mention support for Traditional Knowledge / Local Contexts labels where appropriate
- No telemetry, no required online accounts, no proprietary dependencies

### Scope (strictly limited)

**In scope:**
- Guided audio recording + consent capture
- Local transcription (Whisper-based)
- Storage of audio + transcripts + consent metadata
- Simple RAG over the transcripts
- Basic web chat interface
- One-command local deployment with Docker Compose
- Full open-source documentation (LICENSE, CONTRIBUTING.md, GOVERNANCE.md, README)

**Out of scope for MVP:**
- Full model fine-tuning
- Text-to-speech
- Mobile apps
- Complex multi-user authentication
- Public model publishing

### Technical Requirements
- Primary language: Python 3.11+
- Backend: FastAPI
- Frontend: Simple modern web UI (React + Vite, SvelteKit, or HTMX)
- ASR: faster-whisper or whisper.cpp (fully local)
- Vector store: Chroma or LanceDB (local)
- LLM for answering: small local model via llama-cpp-python / Ollama (optional; pure retrieval is acceptable if no model is available)
- Storage: Local filesystem + SQLite
- Deployment: Docker Compose (CPU-only)
- License: Apache-2.0

### Required Components

1. **Recording Interface**
   - Web form to record audio, capture speaker info, and collect explicit consent
   - Save audio + JSON metadata

2. **Transcription Pipeline**
   - Local Whisper-based transcription
   - Store transcript with the audio

3. **Dataset Store**
   - Filesystem + SQLite
   - Consent metadata must be attached to every recording

4. **RAG + Chat**
   - Chunk and embed transcripts
   - Simple retrieval + generation
   - Web chat UI with source citations

5. **Open Source & Documentation**
   - `LICENSE` (Apache-2.0)
   - `CONTRIBUTING.md`
   - `GOVERNANCE.md`
   - Clear README with setup instructions and mission statement

6. **Deployment**
   - `docker compose up` starts the entire system

### Deliverables (in this order)
1. Project structure
2. LICENSE + CONTRIBUTING.md + GOVERNANCE.md + README
3. Data models (Recording, Consent, Transcript)
4. Recording + storage flow
5. Local transcription
6. Basic RAG pipeline
7. Simple chat interface
8. Docker Compose setup
9. Short community user guide

Start by creating the repository structure and the open-source documentation files (LICENSE, CONTRIBUTING.md, GOVERNANCE.md, README). Then implement the vertical slice: Record → Transcribe → Store → Ask questions.

Keep the code clean, typed, and well-documented. The MVP must be usable by a small community tech team and remain fully under community control.