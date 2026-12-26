# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Local Chroma index. Telemetry is turned off."""

from __future__ import annotations

import logging

from .config import Settings
from .embeddings import Embedder
from .store import SearchHit

log = logging.getLogger("obololang.vectors")


class VectorIndex:
    def __init__(self, settings: Settings, embedder: Embedder) -> None:
        self.settings = settings
        self.embedder = embedder
        self._collection = None

    def replace(self, recording_id: str, title: str, speaker_name: str, chunks: list[tuple[str, int, str]]) -> None:
        if not self.settings.embeddings_enabled:
            return
        self.delete(recording_id)
        if not chunks:
            return
        embeddings = self.embedder.embed_documents([text for _, _, text in chunks])
        if embeddings is None:
            return
        collection = self._open()
        if collection is None:
            return
        collection.upsert(
            ids=[chunk_id for chunk_id, _, _ in chunks],
            documents=[text for _, _, text in chunks],
            embeddings=embeddings,
            metadatas=[
                {
                    "recording_id": recording_id,
                    "chunk_id": chunk_id,
                    "title": title,
                    "speaker_name": speaker_name,
                    "chunk_index": index,
                }
                for chunk_id, index, _ in chunks
            ],
        )

    def delete(self, recording_id: str) -> None:
        if not self.settings.embeddings_enabled:
            return
        collection = self._open()
        if collection is None:
            return
        try:
            collection.delete(where={"recording_id": recording_id})
        except Exception:
            log.debug("No vector rows to delete for %s", recording_id, exc_info=True)

    def search(self, query: str, limit: int) -> list[SearchHit]:
        if not self.settings.embeddings_enabled:
            return []
        vector = self.embedder.embed_query(query)
        if vector is None:
            return []
        collection = self._open()
        if collection is None:
            return []
        try:
            count = collection.count()
        except Exception:
            log.exception("Vector count failed")
            return []
        if count <= 0:
            return []
        try:
            result = collection.query(query_embeddings=[vector], n_results=min(limit, count))
        except Exception:
            log.exception("Vector query failed")
            return []
        ids = (result.get("ids") or [[]])[0]
        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        hits: list[SearchHit] = []
        for index, chunk_id in enumerate(ids):
            meta = metadatas[index] or {}
            distance = float(distances[index]) if index < len(distances) and distances[index] is not None else 1.0
            hits.append(
                SearchHit(
                    chunk_id=str(meta.get("chunk_id") or chunk_id),
                    recording_id=str(meta.get("recording_id") or ""),
                    title=str(meta.get("title") or ""),
                    speaker_name=str(meta.get("speaker_name") or ""),
                    speaker_community="",
                    text=str(documents[index] or ""),
                    score=max(0.0, 1.0 - distance),
                    tk_labels=[],
                )
            )
        return [hit for hit in hits if hit.recording_id and hit.text]

    def _open(self):
        if self._collection is not None:
            return self._collection
        if not self.settings.embeddings_enabled or self.embedder._failed:
            return None
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings
        except Exception:
            log.exception("Chroma is not installed. Keyword search still works.")
            return None
        try:
            self.settings.chroma_dir.mkdir(parents=True, exist_ok=True)
            client = chromadb.PersistentClient(
                path=str(self.settings.chroma_dir),
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            self._collection = client.get_or_create_collection(
                name="obolo_chunks",
                metadata={"hnsw:space": "cosine"},
            )
        except Exception:
            log.exception("Could not open the local vector store")
            return None
        return self._collection
