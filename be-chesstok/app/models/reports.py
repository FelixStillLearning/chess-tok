from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class PGNAnalysisRequest(BaseModel):
    pgn: str = Field(..., max_length=100_000, description="PGN string containing the game to analyze")
    depth: Optional[int] = Field(12, ge=6, le=20, description="Stockfish search depth")
    create_reel: Optional[bool] = Field(True, description="Whether to also create a ChessTok reel from this game")


class FENAnalysisRequest(BaseModel):
    fen: str = Field(..., description="FEN string of position to analyze")
    depth: Optional[int] = Field(12, ge=6, le=20)


class FENAnalysisResponse(BaseModel):
    fen: str
    best_move_uci: Optional[str]
    best_move_san: Optional[str]
    score_cp: Optional[int]
    mate_in: Optional[int]
    win_chance_white: float
    top_lines: List[Dict[str, Any]] = Field(default_factory=list)


class AddCommentRequest(BaseModel):
    author: str = Field("Anonymous Chesser", max_length=50)
    text: str = Field(..., min_length=1, max_length=500)


class LikeResponse(BaseModel):
    game_id: str
    is_liked: bool
    likes_count: int


class BookmarkResponse(BaseModel):
    game_id: str
    is_bookmarked: bool
    bookmarks_count: int


class UserGameImport(BaseModel):
    url: str
    pgn: str
    white: str
    black: str
    result: str
    time_control: str
    date: str


class ImportJobResponse(BaseModel):
    job_id: str
    status: str
    progress: int
    current_ply: int
    total_plies: int
    reel_ids: List[str] = Field(default_factory=list)
    error: Optional[str] = None
