from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from app.models.evaluation import Comment, FeedReel
from app.models.reports import AddCommentRequest, BookmarkResponse, LikeResponse
from app.services.feed_service import feed_service

router = APIRouter(prefix="/api/feed", tags=["feed"])


@router.get("", response_model=List[FeedReel])
def get_feed(category: Optional[str] = Query(None, description="Filter category: all, tactics, immortal, blunders, community")) -> List[FeedReel]:
    return feed_service.get_feed(category=category)


@router.get("/{reel_id}", response_model=FeedReel)
def get_reel(reel_id: str) -> FeedReel:
    reel = feed_service.get_reel(reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    return reel


@router.post("/{reel_id}/like", response_model=LikeResponse)
def toggle_like(reel_id: str) -> LikeResponse:
    reel = feed_service.toggle_like(reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    return LikeResponse(
        game_id=reel_id,
        is_liked=reel.is_liked,
        likes_count=reel.likes_count,
    )


@router.post("/{reel_id}/bookmark", response_model=BookmarkResponse)
def toggle_bookmark(reel_id: str) -> BookmarkResponse:
    reel = feed_service.toggle_bookmark(reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    return BookmarkResponse(
        game_id=reel_id,
        is_bookmarked=reel.is_bookmarked,
        bookmarks_count=reel.bookmarks_count,
    )


@router.get("/{reel_id}/comments", response_model=List[Comment])
def get_comments(reel_id: str) -> List[Comment]:
    reel = feed_service.get_reel(reel_id)
    if not reel:
        raise HTTPException(status_code=404, detail="Reel not found")
    return reel.comments


@router.post("/{reel_id}/comments", response_model=Comment)
def add_comment(reel_id: str, payload: AddCommentRequest) -> Comment:
    comment = feed_service.add_comment(reel_id, author=payload.author, text=payload.text)
    if not comment:
        raise HTTPException(status_code=404, detail="Reel not found")
    return comment
