# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0
"""Optional local generation.

Ollama and a GGUF file via llama-cpp-python are both local. If neither is
configured, or a call fails, the caller quotes the archive directly.
"""

from __future__ import annotations

import logging
import threading

from .config import Settings

log = logging.getLogger("obololang.llm")

_LLAMA = None
_LLAMA_LOCK = threading.Lock()


def generate(settings: Settings, prompt: str) -> tuple[str, str] | None:
    if settings.ollama_base_url and settings.ollama_model:
        text = _ollama(settings, prompt)
        if text:
            return text, "ollama"
    if settings.llm_gguf_path is not None and settings.llm_gguf_path.is_file():
        text = _llama_cpp(settings, prompt)
        if text:
            return text, "llama_cpp"
    return None


def _ollama(settings: Settings, prompt: str) -> str | None:
    import httpx

    try:
        response = httpx.post(
            f"{settings.ollama_base_url}/api/generate",
            json={
                "model": settings.ollama_model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1},
            },
            timeout=settings.llm_timeout_seconds,
        )
        response.raise_for_status()
        body = response.json()
    except Exception:
        log.exception("Ollama request failed")
        return None
    text = str(body.get("response") or "").strip()
    return text or None


def _llama_cpp(settings: Settings, prompt: str) -> str | None:
    global _LLAMA
    try:
        from llama_cpp import Llama
    except Exception:
        log.exception("llama-cpp-python is not installed")
        return None
    with _LLAMA_LOCK:
        if _LLAMA is None:
            _LLAMA = Llama(
                model_path=str(settings.llm_gguf_path),
                n_ctx=4096,
                verbose=False,
            )
        llm = _LLAMA
    try:
        result = llm.create_chat_completion(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=700,
        )
    except Exception:
        log.exception("llama.cpp generation failed")
        return None
    choices = result.get("choices") or []
    if not choices:
        return None
    message = choices[0].get("message") or {}
    text = str(message.get("content") or "").strip()
    return text or None
