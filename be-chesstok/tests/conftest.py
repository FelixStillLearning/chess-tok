from collections.abc import Iterator
from concurrent.futures import Future
from pathlib import Path

import chess
import chess.engine
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.analyzer import evaluator
from app.services.feed_service import feed_service
from app.services.storage import ReelStorage

VALUES = {chess.PAWN: 100, chess.KNIGHT: 300, chess.BISHOP: 300, chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}


class FakeEngine:
    """Deterministic stand-in for Stockfish: mates in one, otherwise counts material."""

    def __init__(self) -> None:
        self.returncode: Future[int] = Future()

    def _material(self, board: chess.Board) -> int:
        return sum(VALUES[p.piece_type] * (1 if p.color == board.turn else -1) for p in board.piece_map().values())

    def analyse(self, board: chess.Board, limit: chess.engine.Limit, multipv: int = 1) -> list[chess.engine.InfoDict]:
        moves = list(board.legal_moves)
        if not moves:
            # Real Stockfish reports "score mate 0" for a mated side.
            score: chess.engine.Score = chess.engine.Mate(0) if board.is_check() else chess.engine.Cp(0)
            return [{"score": chess.engine.PovScore(score, board.turn)}]
        for move in moves:
            board.push(move)
            mate = board.is_checkmate()
            board.pop()
            if mate:
                return [{"score": chess.engine.PovScore(chess.engine.Mate(1), board.turn), "pv": [move]}]
        return [{"score": chess.engine.PovScore(chess.engine.Cp(self._material(board)), board.turn), "pv": [moves[0]]}]

    def quit(self) -> None:
        pass


@pytest.fixture
def fake_engine(monkeypatch: pytest.MonkeyPatch) -> FakeEngine:
    engine = FakeEngine()
    monkeypatch.setattr(evaluator, "engine_path", None)
    monkeypatch.setattr(evaluator, "_engine", engine)
    return engine


@pytest.fixture
def client(fake_engine: FakeEngine, tmp_path: Path) -> Iterator[TestClient]:
    feed_service.set_storage(ReelStorage(tmp_path / "test.db"))
    with TestClient(app, base_url="http://localhost") as c:
        yield c
