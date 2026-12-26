# OboloLang
# CPU-only image: API, local transcription, and the built web interface.
# SPDX-License-Identifier: Apache-2.0

FROM node:22-bookworm-slim AS web

WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    ANONYMIZED_TELEMETRY=False \
    DO_NOT_TRACK=1 \
    DATA_DIR=/data \
    STATIC_DIR=/srv/obololang \
    WHISPER_BACKEND=faster-whisper \
    WHISPER_MODEL=base \
    WHISPER_DEVICE=cpu \
    WHISPER_COMPUTE_TYPE=int8 \
    EMBEDDINGS_ENABLED=true

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin obololang \
    && mkdir -p /data \
    && chown obololang:obololang /data

WORKDIR /opt/obololang

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY --from=web /web/dist /srv/obololang

RUN chown -R obololang:obololang /opt/obololang /srv/obololang

USER obololang

EXPOSE 8000

VOLUME ["/data"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
