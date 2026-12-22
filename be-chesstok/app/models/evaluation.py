from enum import Enum
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class MoveClassification(str, Enum):
    BRILLIANT = "brilliant"      # !!
    GREAT = "great"              # !
    BEST = "best"                # ⭐
    EXCELLENT = "excellent"      # ✓
    GOOD = "good"                # 
    INACCURACY = "inaccuracy"    # ?!
    MISTAKE = "mistake"          # ?
    BLUNDER = "blunder"          # ??
    MISS = "miss"                # ✕
    BOOK = "book"                # 📖


class MoveEvaluation(BaseModel):
    ply: int
    move_number: int
    color: str                   # "white" | "black"
    san: str                     # e.g. "Nxf7+"
    uci: str                     # e.g. "e2e4"
    fen_before: str
    fen_after: str
    score_cp: Optional[int] = 0  # Centipawns from White's perspective (+ = White ahead, - = Black ahead)
    mate_in: Optional[int] = None # None, or +/- integer
    win_chance_white: float = 50.0 # 0.0 - 100.0
    best_move_san: Optional[str] = None
    best_move_uci: Optional[str] = None
    classification: MoveClassification = MoveClassification.GOOD
    is_sacrifice: bool = False
    commentary: Optional[str] = None


class KeyMoment(BaseModel):
    ply: int
    move_number: int
    color: str
    san: str
    classification: MoveClassification
    title: str
    description: str
    fen_before: str
    fen_after: str


class PlayerAccuracyCounts(BaseModel):
    brilliant: int = 0
    great: int = 0
    best: int = 0
    excellent: int = 0
    good: int = 0
    inaccuracy: int = 0
    mistake: int = 0
    blunder: int = 0
    miss: int = 0


class GameAccuracy(BaseModel):
    white: float | None = None
    black: float | None = None
    white_counts: PlayerAccuracyCounts = Field(default_factory=PlayerAccuracyCounts)
    black_counts: PlayerAccuracyCounts = Field(default_factory=PlayerAccuracyCounts)


class Comment(BaseModel):
    id: str
    author: str
    avatar: str
    text: str
    likes: int = 0
    time_ago: str = "Just now"


class FeedReel(BaseModel):
    analysis_source: Literal["stockfish", "material", "unknown"] = "unknown"
    id: str
    title: str
    subtitle: str
    caption: str
    hashtags: List[str] = Field(default_factory=list)
    author_name: str = "ChessTok Official"
    author_avatar: str = "https://images.unsplash.com/photo-1529699211952-734e80c4d42b?w=100&h=100&fit=crop&crop=faces"
    white_player: str
    white_elo: Optional[str] = None
    black_player: str
    black_elo: Optional[str] = None
    result: str = "*"
    category: str = "viral"     # "viral", "tactics", "immortal", "blunders", "community"
    sound_title: str = "Original Audio - ChessTok Viral Beats"
    likes_count: int = 0
    comments_count: int = 0
    bookmarks_count: int = 0
    is_liked: bool = False
    is_bookmarked: bool = False
    moves: List[MoveEvaluation] = Field(default_factory=list)
    key_moments: List[KeyMoment] = Field(default_factory=list)
    accuracy: Optional[GameAccuracy] = None
    puzzle_mode: bool = False
    puzzle_fen: Optional[str] = None
    puzzle_solution_moves: Optional[List[str]] = None
    puzzle_hint: Optional[str] = None
    comments: List[Comment] = Field(default_factory=list)


class GameAnalysis(BaseModel):
    id: str
    event: Optional[str] = "Casual Game"
    site: Optional[str] = "ChessTok"
    date: Optional[str] = "2026.11.10"
    white: str
    black: str
    white_elo: Optional[str] = None
    black_elo: Optional[str] = None
    result: str
    opening: Optional[str] = None
    accuracy: GameAccuracy
    moves: List[MoveEvaluation]
    key_moments: List[KeyMoment]
    pgn: str
