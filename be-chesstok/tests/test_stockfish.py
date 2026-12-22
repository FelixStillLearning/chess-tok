"""Integration tests. Run with: STOCKFISH_PATH=... pytest -m stockfish"""

from collections.abc import Iterator

import chess
import pytest

from app.services.analyzer import EngineEvaluator

pytestmark = pytest.mark.stockfish


@pytest.fixture(scope="module")
def engine() -> Iterator[EngineEvaluator]:
    e = EngineEvaluator()
    e.start()
    if e._engine is None:
        pytest.fail("Stockfish not found; set STOCKFISH_PATH")
    yield e
    e.close()


def test_finds_mate_in_one(engine: EngineEvaluator) -> None:
    result = engine.evaluate_position(chess.Board("6k1/5ppp/8/8/8/8/4QPPP/5NK1 w - - 0 1"), depth=8)
    assert result["best_move_uci"] == "e2e8"
    assert result["mate_in"] == 1
