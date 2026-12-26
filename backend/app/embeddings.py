# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Optional local embeddings.

If the model cannot be loaded, search continues with SQLite FTS5.
"""

from __future__ import annotations

import logging
import os
import threading

from .config import Settings

log = logging.getLogger("obololang.embeddings")


class Embedder:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model = None
        self._failed = False
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return self._load() is not None

    def embed_documents(self, texts: list[str]) -> list[list[float]] | None:
        model = self._load()
        if model is None or not texts:
            return None
        try:
            vectors = list(model.embed(texts))
        except Exception:
            log.exception("Embedding documents failed")
            return None
        return [_as_list(vector) for vector in vectors]

    def embed_query(self, text: str) -> list[float] | None:
        vectors = self.embed_documents([text])
        if not vectors:
            return None
        return vectors[0]

    def _load(self):
        if not self.settings.embeddings_enabled or self._failed:
            return None
        if self._model is not None:
            return self._model
        with self._lock:
            if self._model is not None:
                return self._model
            if self._failed:
                return None
            cache = self.settings.data_dir / "models" / "fastembed"
            cache.mkdir(parents=True, exist_ok=True)
            os.environ.setdefault("FASTEMBED_CACHE_PATH", str(cache))
            try:
                from fastembed import TextEmbedding

                log.info("Loading embedding model %s", self.settings.embedding_model)
                self._model = TextEmbedding(model_name=self.settings.embedding_model, cache_dir=str(cache))
            except Exception:
                log.exception(
                    "Embeddings are unavailable. Keyword search still works. "
                    "Model: %s",
                    self.settings.embedding_model,
                )
                self._failed = True
                return None
            return self._model


def _as_list(vector) -> list[float]:
    if hasattr(vector, "tolist"):
        return [float(value) for value in vector.tolist()]
    return [float(value) for value in vector]
