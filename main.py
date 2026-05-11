from __future__ import annotations

import os
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Path, Query
from fastapi.middleware.cors import CORSMiddleware

from database import (
    create_post,
    get_post,
    init_db,
    list_posts,
    update_post_review,
    update_post_status,
)
from knowledge_base import get_guidance_for_topic, search_knowledge
from models import (
    ApprovalRequest,
    ApprovalResponse,
    DraftRequest,
    DraftResponse,
    GenericMessage,
    KnowledgeReference,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    PostListResponse,
    PostRecord,
    PostStatus,
    RejectRequest,
    ReviewRequest,
    ReviewResponse,
)
from review_engine import review_post, review_to_json

load_dotenv()

APP_NAME = "linkedin-editorial-backend"
API_KEY_ENV = "BACKEND_API_KEY"

app = FastAPI(
    title="LinkedIn Editorial Backend",
    description="Backend editorial para GPT de LinkedIn: knowledge interno, drafts, revisión, score y aprobación manual.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


def require_api_key(x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None) -> None:
    expected = os.getenv(API_KEY_ENV)

    if not expected:
        raise HTTPException(
            status_code=500,
            detail=f"Server misconfigured: missing {API_KEY_ENV}",
        )

    if not x_api_key or x_api_key != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


@app.get("/health", response_model=dict)
def health() -> dict:
    return {
        "status": "ok",
        "service": APP_NAME,
        "version": "0.1.0",
    }


@app.post(
    "/knowledge/search",
    response_model=KnowledgeSearchResponse,
    dependencies=[Depends(require_api_key)],
)
def knowledge_search(payload: KnowledgeSearchRequest) -> KnowledgeSearchResponse:
    refs = [
        KnowledgeReference(**item)
        for item in search_knowledge(payload.query, limit=payload.limit)
    ]
    return KnowledgeSearchResponse(query=payload.query, references=refs)


@app.post(
    "/posts/draft",
    response_model=DraftResponse,
    dependencies=[Depends(require_api_key)],
)
def create_draft(payload: DraftRequest) -> DraftResponse:
    guidance = get_guidance_for_topic(payload.topic, payload.angle)
    refs = [
        KnowledgeReference(**item)
        for item in search_knowledge(f"{payload.topic} {payload.angle or ''}", limit=5)
    ]

    content = payload.content or (
        "DRAFT_PLACEHOLDER: El GPT debe redactar el post usando guidance y references. "
        "Luego debe enviar el contenido final a /posts/review."
    )

    post_id = create_post(
        topic=payload.topic,
        angle=payload.angle,
        audience=payload.audience,
        objective=payload.objective,
        content=content,
        status=PostStatus.DRAFT,
    )

    return DraftResponse(
        post_id=post_id,
        status=PostStatus.DRAFT,
        topic=payload.topic,
        angle=payload.angle,
        audience=payload.audience,
        objective=payload.objective,
        content=content,
        guidance=guidance,
        knowledge_references=refs,
    )


@app.post(
    "/posts/review",
    response_model=ReviewResponse,
    dependencies=[Depends(require_api_key)],
)
def review(payload: ReviewRequest) -> ReviewResponse:
    result = review_post(
        content=payload.content,
        topic=payload.topic,
        angle=payload.angle,
        audience=payload.audience,
    )

    if payload.post_id is not None:
        existing = get_post(payload.post_id)
        if not existing:
            raise HTTPException(status_code=404, detail="Post not found")

        update_post_review(
            post_id=payload.post_id,
            content=payload.content,
            status=result.status,
            review_json=review_to_json(result),
        )

    return result


@app.get(
    "/posts",
    response_model=PostListResponse,
    dependencies=[Depends(require_api_key)],
)
def get_posts(limit: int = Query(default=50, ge=1, le=200)) -> PostListResponse:
    return PostListResponse(posts=list_posts(limit=limit))


@app.get(
    "/posts/{post_id}",
    response_model=PostRecord,
    dependencies=[Depends(require_api_key)],
)
def get_one_post(post_id: int = Path(..., ge=1)) -> PostRecord:
    post = get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


VALID_APPROVAL_PHRASES = [
    "aprobado para publicar",
    "aprobado para programar",
    "aprobado, publicalo",
    "aprobado, publícalo",
    "aprobado, programalo",
    "aprobado, prográmalo",
]


def is_valid_approval_phrase(phrase: str) -> bool:
    clean = phrase.lower().strip().rstrip(".")
    if clean in VALID_APPROVAL_PHRASES:
        return True
    if clean.startswith("aprobado para programar el "):
        return True
    return False


@app.post(
    "/posts/{post_id}/approve",
    response_model=ApprovalResponse,
    dependencies=[Depends(require_api_key)],
)
def approve_post(payload: ApprovalRequest, post_id: int = Path(..., ge=1)) -> ApprovalResponse:
    post = get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    if not is_valid_approval_phrase(payload.approval_phrase):
        raise HTTPException(
            status_code=400,
            detail="Approval phrase is ambiguous. Use explicit approval, e.g. 'Aprobado para publicar.'",
        )

    if post.status not in {PostStatus.PENDING_MANUAL_REVIEW, PostStatus.NEEDS_REVISION, PostStatus.DRAFT}:
        raise HTTPException(
            status_code=400,
            detail=f"Post cannot be approved from status {post.status}",
        )

    previous = post.status
    update_post_status(post_id, PostStatus.APPROVED)

    return ApprovalResponse(
        post_id=post_id,
        previous_status=previous,
        status=PostStatus.APPROVED,
        message="Post approved manually. No publication was performed.",
    )


@app.post(
    "/posts/{post_id}/reject",
    response_model=ApprovalResponse,
    dependencies=[Depends(require_api_key)],
)
def reject_post(payload: RejectRequest, post_id: int = Path(..., ge=1)) -> ApprovalResponse:
    post = get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    previous = post.status
    update_post_status(post_id, PostStatus.REJECTED)

    return ApprovalResponse(
        post_id=post_id,
        previous_status=previous,
        status=PostStatus.REJECTED,
        message=payload.reason or "Post rejected manually.",
    )


@app.get("/", response_model=GenericMessage)
def root() -> GenericMessage:
    return GenericMessage(message="LinkedIn Editorial Backend v0.1 is running.")
