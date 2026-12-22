import chess
from fastapi import APIRouter, HTTPException

from app.models.evaluation import GameAnalysis
from app.models.reports import FENAnalysisRequest, FENAnalysisResponse, PGNAnalysisRequest
from app.services.analyzer import evaluator
from app.services.classifier import analyze_game
from app.services.feed_service import feed_service
from app.services.parser import parse_pgn_text

router = APIRouter(prefix="/api/analyze", tags=["analyze"])


@router.post("/pgn", response_model=GameAnalysis)
def analyze_pgn_endpoint(payload: PGNAnalysisRequest) -> GameAnalysis:
    if not evaluator.is_available:
        raise HTTPException(
            status_code=503,
            detail="Stockfish engine is not available. Import and analysis require Stockfish.",
        )

    try:
        parsed = parse_pgn_text(payload.pgn)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse PGN: {str(e)}") from e

    if not parsed.moves:
        raise HTTPException(status_code=400, detail="PGN has no valid moves.")

    try:
        analysis = analyze_game(parsed, depth=payload.depth or 10)
        if payload.create_reel:
            feed_service.add_custom_game_reel(analysis)
        return analysis
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing game: {str(e)}") from e


@router.post("/fen", response_model=FENAnalysisResponse)
def analyze_fen_endpoint(payload: FENAnalysisRequest) -> FENAnalysisResponse:
    try:
        board = chess.Board(payload.fen)
        if not board.is_valid():
            raise ValueError("Invalid position")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid FEN string") from None

    try:
        res = evaluator.evaluate_position(board, depth=payload.depth or 12, multipv=3)
        return FENAnalysisResponse(
            fen=payload.fen,
            best_move_uci=res.get("best_move_uci"),
            best_move_san=res.get("best_move_san"),
            score_cp=res.get("score_cp"),
            mate_in=res.get("mate_in"),
            win_chance_white=res.get("win_chance_white", 50.0),
            top_lines=res.get("top_lines", []),
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Engine evaluation error: {str(e)}") from e
