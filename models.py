from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class PostStatus(str, Enum):
    DRAFT = "DRAFT"
    AUTO_REVIEW_FAILED = "AUTO_REVIEW_FAILED"
    ANTI_NOISE_FAILED = "ANTI_NOISE_FAILED"
    ANTI_OBVIOUS_FAILED = "ANTI_OBVIOUS_FAILED"
    VISIBILITY_REVIEW_FAILED = "VISIBILITY_REVIEW_FAILED"
    AUTO_REVIEW_PASSED = "AUTO_REVIEW_PASSED"
    PENDING_MANUAL_REVIEW = "PENDING_MANUAL_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SCHEDULED = "SCHEDULED"
    PUBLISHED = "PUBLISHED"
    NEEDS_REVISION = "NEEDS_REVISION"


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Tema o consulta editorial para buscar referencias internas.")
    limit: int = Field(default=5, ge=1, le=20)


class KnowledgeReference(BaseModel):
    id: str
    title: str
    category: str
    content: str
    score: int


class KnowledgeSearchResponse(BaseModel):
    query: str
    references: List[KnowledgeReference]


class DraftRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    angle: Optional[str] = None
    audience: Optional[str] = None
    objective: Optional[str] = None
    content: Optional[str] = Field(
        default=None,
        description="Opcional. Si el GPT ya redactó el post, puede mandarlo para guardarlo como borrador."
    )


class DraftResponse(BaseModel):
    post_id: int
    status: PostStatus
    topic: str
    angle: Optional[str]
    audience: Optional[str]
    objective: Optional[str]
    content: str
    guidance: List[str]
    knowledge_references: List[KnowledgeReference]


class ReviewRequest(BaseModel):
    content: str = Field(..., min_length=1)
    topic: Optional[str] = None
    angle: Optional[str] = None
    audience: Optional[str] = None
    post_id: Optional[int] = Field(default=None, description="Si se envía, actualiza ese post con el resultado de revisión.")


class Score(BaseModel):
    clarity: int
    authority: int
    practical_utility: int
    originality: int
    strategic_depth: int
    strategic_density: int
    linkedin_visibility: int
    personal_brand_alignment: int


class ReviewFlags(BaseModel):
    anti_noise_passed: bool
    anti_obvious_passed: bool
    visibility_passed: bool
    has_clear_hook: bool
    has_cta: bool
    has_depth_layer: bool
    has_forbidden_claims: bool
    generic_risk: str
    exaggerated_promise_risk: str
    reputational_risk: str


class VisibilityDiagnostics(BaseModel):
    word_count: int
    minimum_recommended_words: int
    main_keyword_detected: bool
    cta_detected: bool
    depth_layer_detected: bool
    keyword_groups_detected: int
    strategic_density_score: int
    missing_suggested_keywords: List[str]
    reason: str
    recommendation: str


class ReviewResponse(BaseModel):
    status: PostStatus
    score: Score
    flags: ReviewFlags
    visibility_diagnostics: VisibilityDiagnostics
    depth_layer_detected: Optional[str]
    main_keyword: Optional[str]
    secondary_keywords: List[str]
    suggested_hashtags: List[str]
    suggested_first_comment: str
    issues: List[str]
    recommendations: List[str]


class PostRecord(BaseModel):
    id: int
    topic: str
    angle: Optional[str]
    audience: Optional[str]
    objective: Optional[str]
    content: str
    status: PostStatus
    review_json: Optional[Dict[str, Any]] = None
    created_at: str
    updated_at: str


class PostListResponse(BaseModel):
    posts: List[PostRecord]


class ApprovalRequest(BaseModel):
    approval_phrase: str = Field(..., description="Debe ser una frase explícita de aprobación manual.")


class ApprovalResponse(BaseModel):
    post_id: int
    previous_status: PostStatus
    status: PostStatus
    message: str


class RejectRequest(BaseModel):
    reason: Optional[str] = None


class GenericMessage(BaseModel):
    message: str
