# Copyright 2026 OboloLang contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from ..answer import answer_question, hits_public, search_archive

router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


@router.get("/search")
def search(request: Request, q: str = Query(min_length=1, max_length=500)) -> dict:
    hits = search_archive(request.app.state.store, request.app.state.vectors, q)
    return {"query": q, "results": hits_public(hits)}


@router.post("/chat")
def chat(request: Request, body: ChatRequest) -> dict:
    message = body.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="message is required")
    hits = search_archive(request.app.state.store, request.app.state.vectors, message)
    text, mode = answer_question(request.app.state.settings, hits, message)
    return {"answer": text, "mode": mode, "sources": hits_public(hits)}
