from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .auth import require_user
from .reading import ReadingStore

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_user)])


class ReviewCard(BaseModel):
    id: UUID
    item_type: Literal["vocabulary", "concept"]
    prompt: str
    due_at: datetime


class DueReviews(BaseModel):
    items: list[ReviewCard]
    next_cursor: UUID | None


class Rating(BaseModel):
    submission_key: UUID
    quality: int = Field(ge=0, le=5, strict=True)
    assisted: bool = False


class Schedule(BaseModel):
    id: UUID
    interval_days: int
    repetitions: int
    ease: float
    due_at: datetime


class NextReview(BaseModel):
    due_at: datetime | None


class ReviewHistoryEntry(BaseModel):
    prompt: str
    item_type: Literal["vocabulary", "concept"]
    reviewed_at: datetime
    quality: int = Field(ge=0, le=5)
    assisted: bool
    next_due_at: datetime


class ComprehensionPoint(BaseModel):
    section_id: UUID
    created_at: datetime
    percentage: float


class Dashboard(BaseModel):
    section_count: int
    completed_sections: int
    mastered_words: int
    due_reviews: int
    comprehension_trend: list[ComprehensionPoint]


class DocumentLearning(BaseModel):
    dashboard: Dashboard
    cards: list[ReviewCard]
    next_due: datetime | None
    history: list[ReviewHistoryEntry]


@router.get("/documents/{document_id}/learning", response_model=DocumentLearning)
async def document_learning(document_id: UUID, store: ReadingStore = Depends()):
    try:
        return await store.rpc("document_learning", {"p_document": str(document_id)})
    except HTTPException as exc:
        if exc.status_code == 404:
            raise HTTPException(404, "Document not found.") from None
        raise


@router.get("/reviews/due", response_model=DueReviews)
async def due_reviews(cursor: UUID | None = None, store: ReadingStore = Depends()):
    filters = {"id": f"gt.{cursor}"} if cursor else {}
    rows = await store.rows(
        "review_cards", select="id,item_type,prompt,due_at", limit=21, order="id.asc",
        due_at=f"lte.{datetime.now(timezone.utc).isoformat()}", **filters,
    )
    return DueReviews(items=rows[:20], next_cursor=rows[19]["id"] if len(rows) > 20 else None)


@router.get("/reviews/next", response_model=NextReview)
async def next_review(store: ReadingStore = Depends()):
    rows = await store.rows(
        "review_cards", select="due_at", limit=1, order="due_at.asc",
        due_at=f"gt.{datetime.now(timezone.utc).isoformat()}",
    )
    return NextReview(due_at=rows[0]["due_at"] if rows else None)


@router.get("/reviews/history", response_model=list[ReviewHistoryEntry])
async def review_history(store: ReadingStore = Depends()):
    return await store.rpc("recent_reading_reviews", {})


@router.post("/reviews/{card_id}/ratings", response_model=Schedule)
async def rate(card_id: UUID, rating: Rating, store: ReadingStore = Depends()):
    return await store.rpc("rate_reading_review", {
        "p_card": str(card_id), "p_key": str(rating.submission_key),
        "p_quality": rating.quality, "p_assisted": rating.assisted,
    })


@router.get("/dashboard", response_model=Dashboard)
async def dashboard(store: ReadingStore = Depends()):
    return await store.rpc("reading_dashboard", {})
