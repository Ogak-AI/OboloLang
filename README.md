# OboloLang

## The Memory of a Language - Obolo

OboloLang is a community-owned, offline-first PWA and Python/FastAPI archive for the Obolo / Andoni language (ISO 639-3 `ann`, Glottocode `obol1243`) in Rivers and Akwa Ibom States. The MVP combines a seed curriculum, elder recording studio, adaptive tutor, community consent controls, and local transcription/search.

The six supported dialect tags are: Ngo (prestige/literary standard), Ataba, Unyeada, Okoroete, Iko, and Ibot Obolo. Seed language text must be community reviewed before it is presented as canonical; the software intentionally refuses to invent verified wording.

### Community learning model

1. **Seed**: A 50-entry teaching structure and 3 story placeholders await Obolo-community review.
2. **Elder stories**: Guided prompts record, tag, and link community consent and payment receipt IDs.
3. **Reviewed chat learning**: Chats may be saved only with permission, corrected by paid Obolo reviewers, and released only as reviewed model versions. One chat never changes the model.

Community-only recordings stay outside general search and public datasets. Own-voice enrollment requires explicit learner consent and stores no fingerprint until consent is verified. Elder voices require separate council governance approval.

This project exists to serve the Obolo people and must never be controlled by a commercial entity.

OboloLang is a local archive for the Obolo language (ISO 639-3: `ann`). A family, a school, a language committee, or a community archive can run it on a computer they control. Speakers record stories and speech with explicit consent. The same machine transcribes the audio, stores the recording, and answers questions from the transcripts.

The software is free to use, change, and fork under the Apache License 2.0. The language, the recordings, the transcripts, and any model later trained from them stay under the authority of the speakers and the Obolo community. The software license does not transfer that authority. Read [GOVERNANCE.md](GOVERNANCE.md) before you deploy a copy or accept a contribution that touches language data.

There is no required account, no telemetry, and no proprietary dependency. Recording content is not uploaded by this program.

## What this copy can do

1. Record audio in the browser, or upload an existing file, and store speaker details with the consent that was given.
2. Transcribe on this machine with faster-whisper. Obolo is not one of Whisper's language codes, so a machine transcript is a draft for a person to correct.
3. Keep audio, a JSON metadata file, and `transcript.txt` on disk, with a SQLite catalogue.
4. Search the transcripts the speaker agreed to share, and leave restricted Traditional Knowledge labels out of general search.
5. Answer questions in a small chat page. Each answer cites the recording it came from. If no local language model is configured, the page quotes the matching passages directly.

This version does not fine-tune a model, synthesize speech, ship a phone app, require user accounts, or publish a model.

## Traditional Knowledge labels

The recording form can attach [Traditional Knowledge Labels](https://localcontexts.org/labels/traditional-knowledge-labels/) from Local Contexts. The names are used so keepers can record community conditions. The icon artwork is not included, and the short explanations in the form are local wording, not a copy of the Local Contexts label text.

Secret, sacred, culturally sensitive, seasonal, and gender-restricted labels stay in the archive and stay out of search and chat. This program cannot enforce who may hear them. A keeper who needs that separation should keep those recordings on a machine with its own access rules.

Recordings are not released under Apache-2.0, and this software does not stamp a Creative Commons license on them. Each recording keeps the consent choices and labels the speaker agreed to. A community that wants an additional data license can record that choice in the keeper notes. Authority remains with the speaker and the Obolo community.

## Start the whole system

Docker Compose runs the API and the web interface together, on CPU only.

```bash
docker compose up
```

Compose builds the image the first time. After you change the code, run `docker compose up --build`. Open [http://localhost:8000](http://localhost:8000).

The first transcription downloads the Whisper model into the `archive` volume. The first search that uses embeddings downloads a small multilingual embedding model into the same volume. After those files are cached, the archive works without a network. Recording content is not part of either download.

Stop it with `Ctrl+C`, or with `docker compose down` from another terminal. `docker compose down` keeps the recordings. `docker compose down -v` deletes the volume and the archive with it.

Copy `.env.example` to `.env` if you want to change the Whisper model size or the upload limit. The defaults are a CPU `base` Whisper model, local embeddings, and answers made of quoted passages.

### Optional local language model

Quoted passages are a complete answer mode. To have a small local model write the answer from those passages only, run Ollama beside the archive:

```bash
# .env
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=qwen2.5:0.5b

docker compose --profile llm up --build
docker compose exec ollama ollama pull qwen2.5:0.5b
```

A GGUF file works too. Set `LLM_GGUF_PATH` to a file inside the container and install `llama-cpp-python` in that image. If the model cannot be reached, chat quotes the passages and says so.

## Run it without Docker

You need Python 3.11 or newer, and Node.js 20 or newer for the web interface.

```bash
cd backend
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATA_DIR = "..\data"
$env:WHISPER_BACKEND = "faster-whisper"
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

macOS or Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
export DATA_DIR=../data
export WHISPER_BACKEND=faster-whisper
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). The dev server proxies `/api` to port 8000.

To serve the built interface from the API itself:

```bash
cd frontend
npm run build
cd ../backend
# PowerShell: $env:STATIC_DIR = "..\frontend\dist"
export STATIC_DIR=../frontend/dist
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Tests use a fake transcriber and do not download a model:

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
```

## Where the archive lives

`DATA_DIR` (default `data/` next to the process, or `/data` in Compose) holds:

| Path | Contents |
| --- | --- |
| `obololang.db` | SQLite catalogue of recordings, consent, and the keyword index |
| `archive/<id>/audio.*` | The recording |
| `archive/<id>/metadata.json` | Speaker, consent, labels, and file details |
| `archive/<id>/transcript.txt` | The current transcript |
| `chroma/` | Local vector index, used when embeddings are available |
| `models/` | Cached Whisper and embedding files |

Copy the `archive/` folder if you want the recordings without the database. Consent metadata is inside each folder. Do not commit `data/` to git.

This version has no login. Run it on a computer you trust, or on a private network. Do not publish port 8000 on the open internet.

## Layout

```
backend/app/          FastAPI application
frontend/             React and Vite interface
docs/COMMUNITY_GUIDE.md
docker-compose.yml    One-command local deployment
LICENSE               Apache License 2.0 for the software
CONTRIBUTING.md
GOVERNANCE.md
```

The catalogue models are `Recording`, `Consent`, and the transcript stored on each recording (`transcript_text`, status, engine, detected language, and error), also written to `transcript.txt`.

## Settings

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATA_DIR` | `data` | Archive, database, and model cache |
| `STATIC_DIR` | empty | Built web interface, if the API should serve it |
| `MAX_UPLOAD_MB` | `100` | Largest accepted audio upload |
| `WHISPER_BACKEND` | `faster-whisper` | `faster-whisper` or `fake` for tests |
| `WHISPER_MODEL` | `base` | faster-whisper model name |
| `WHISPER_DEVICE` | `cpu` | `cpu` for this deployment |
| `WHISPER_COMPUTE_TYPE` | `int8` | CPU compute type |
| `WHISPER_LANGUAGE` | empty | Leave empty so detection can run. Obolo has no Whisper code. |
| `EMBEDDINGS_ENABLED` | `true` | Local vectors. Keyword search still runs if this fails. |
| `OLLAMA_BASE_URL` | empty | Optional local Ollama, for example `http://127.0.0.1:11434` |
| `OLLAMA_MODEL` | empty | Model name already pulled in Ollama |
| `LLM_GGUF_PATH` | empty | Optional GGUF file for llama-cpp-python |
| `CORS_ORIGINS` | localhost Vite ports | Used when the interface is on another origin |

## For the people who will use it

[docs/COMMUNITY_GUIDE.md](docs/COMMUNITY_GUIDE.md) is a short guide for speakers and keepers: how to record, what the consent choices mean, how to correct a transcript, and how to ask a question.

## License

The software is Apache License 2.0. See [LICENSE](LICENSE). Contributions to the software are accepted on those terms. See [CONTRIBUTING.md](CONTRIBUTING.md).
