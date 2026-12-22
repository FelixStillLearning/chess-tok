import time
from pathlib import Path
from typing import Any

import chess
import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.analyzer import centipawns_to_win_chance, evaluator
from app.services.feed_service import feed_service
from app.services.storage import ReelStorage


def test_health_check(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["engine_active"] is True
    assert data["feed_count"] >= 4


def test_centipawns_to_win_chance() -> None:
    assert centipawns_to_win_chance(0, None) == 50.0
    assert centipawns_to_win_chance(1000, None) > 95.0
    assert centipawns_to_win_chance(-1000, None) < 5.0
    assert centipawns_to_win_chance(None, 1) == 100.0
    assert centipawns_to_win_chance(None, -1) == 0.0


def test_get_feed(client: TestClient) -> None:
    response = client.get("/api/feed")
    assert response.status_code == 200
    reels = response.json()
    assert len(reels) >= 4
    first = reels[0]
    assert "id" in first
    assert "moves" in first
    assert len(first["moves"]) > 0
    assert "accuracy" in first


def test_like_and_bookmark(client: TestClient) -> None:
    # Like
    like_resp = client.post("/api/feed/reel_opera_game/like")
    assert like_resp.status_code == 200
    data = like_resp.json()
    assert data["is_liked"] is True

    # Bookmark
    bm_resp = client.post("/api/feed/reel_opera_game/bookmark")
    assert bm_resp.status_code == 200
    bm_data = bm_resp.json()
    assert bm_data["is_bookmarked"] is True


def test_add_comment(client: TestClient) -> None:
    resp = client.post(
        "/api/feed/reel_opera_game/comments",
        json={"author": "TestMagnus", "text": "Insane tactical execution!"}
    )
    assert resp.status_code == 200
    comment = resp.json()
    assert comment["author"] == "TestMagnus"
    assert comment["text"] == "Insane tactical execution!"


def test_analyze_pgn(client: TestClient) -> None:
    sample_pgn = """[Event "Quick Test"]
[White "Player1"]
[Black "Player2"]
[Result "1-0"]

1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7# 1-0"""

    resp = client.post("/api/analyze/pgn", json={"pgn": sample_pgn, "depth": 8, "create_reel": True})
    assert resp.status_code == 200
    data = resp.json()
    assert data["white"] == "Player1"
    assert data["black"] == "Player2"
    assert len(data["moves"]) == 7
    assert data["accuracy"]["white"] > 0
    # Check that Scholar's mate created a key moment or checkmate
    assert len(data["key_moments"]) >= 1


def test_analyze_fen(client: TestClient) -> None:
    start_fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    resp = client.post("/api/analyze/fen", json={"fen": start_fen, "depth": 8})
    assert resp.status_code == 200
    data = resp.json()
    assert data["best_move_uci"]
    assert 40.0 <= data["win_chance_white"] <= 60.0


def test_empty_category_returns_empty_list(client: TestClient) -> None:
    resp = client.get("/api/feed?category=nonexistent_category")
    assert resp.status_code == 200
    assert resp.json() == []


def test_puzzle_is_back_rank_mate_and_counters_start_at_zero(client: TestClient) -> None:
    resp = client.get("/api/feed")
    assert resp.status_code == 200
    reels = resp.json()
    for reel in reels:
        assert reel["likes_count"] == reel["comments_count"] == reel["bookmarks_count"] == 0
        assert reel["comments"] == []
    puzzle, = [r for r in reels if r["puzzle_mode"]]
    assert "Back-Rank Mate" in puzzle["title"]
    assert puzzle["puzzle_fen"] == "6k1/5ppp/8/8/8/8/4QPPP/5NK1 w - - 0 1"
    assert puzzle["puzzle_solution_moves"] == ["e2e8"]
    move, = puzzle["moves"]
    board = chess.Board(puzzle["puzzle_fen"])
    assert move["fen_before"] == board.fen()
    assert move["uci"] == puzzle["puzzle_solution_moves"][0]
    board.push_uci(move["uci"])
    assert board.is_checkmate() and move["fen_after"] == board.fen()
    assert move["san"] == "Qe8#" and move["classification"] == "best"
    assert puzzle["key_moments"][0]["san"] == "Qe8#"


@pytest.mark.parametrize(("pgn", "chance"), [
    ("1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7# 1-0", 100),
    ("1. f3 e5 2. g4 Qh4# 0-1", 0),
])
def test_checkmate_is_decisive(client: TestClient, pgn: str, chance: int) -> None:
    data = client.post("/api/analyze/pgn", json={"pgn": pgn}).json()
    assert data["moves"][-1]["win_chance_white"] == chance


def test_no_accuracy_for_a_player_without_moves(client: TestClient) -> None:
    data = client.post("/api/analyze/pgn", json={"pgn": "1. e4 *"}).json()
    assert data["accuracy"]["black"] is None
    reel = client.get("/api/feed/user_" + data["id"]).json()
    assert "85.0%" not in reel["caption"] and "None" not in reel["caption"]


def test_analyze_pgn_rejected_when_stockfish_unavailable(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(evaluator, "_engine", None)
    resp = client.post(
        "/api/analyze/pgn",
        json={"pgn": "1. e4 e5 2. Nf3 Nc6 1-0", "depth": 8, "create_reel": True},
    )
    assert resp.status_code == 503
    assert "Stockfish" in resp.json()["detail"]


def test_sqlite_persistence_across_restart(tmp_path: Path, fake_engine: object) -> None:
    db_path = tmp_path / "persist.db"
    feed_service.set_storage(ReelStorage(db_path))

    with TestClient(app, base_url="http://localhost") as c1:
        assert c1.post("/api/feed/reel_opera_game/like").status_code == 200
        assert c1.post("/api/feed/reel_opera_game/bookmark").status_code == 200
        assert c1.post(
            "/api/feed/reel_opera_game/comments",
            json={"author": "Persister", "text": "Survives restart!"},
        ).status_code == 200
        assert c1.post(
            "/api/analyze/pgn",
            json={"pgn": "1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7# 1-0", "depth": 8, "create_reel": True},
        ).status_code == 200

    # Simulate fresh process restart pointing at the same SQLite file
    feed_service.set_storage(ReelStorage(db_path))
    with TestClient(app, base_url="http://localhost") as c2:
        reel = c2.get("/api/feed/reel_opera_game").json()
        assert reel["is_liked"] is True
        assert reel["likes_count"] == 1
        assert reel["is_bookmarked"] is True
        assert reel["bookmarks_count"] == 1
        assert reel["comments_count"] == 1
        assert reel["comments"][0]["text"] == "Survives restart!"

        feed = c2.get("/api/feed").json()
        assert len(feed) >= 5
        assert feed[0]["category"] == "community"


def test_background_import_job_creates_max_3_reels(client: TestClient) -> None:
    pgn = """[Event "Background Import Test"]
[White "Alice"]
[Black "Bob"]
[Result "1-0"]

1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7# 1-0"""
    resp = client.post("/api/import/analyze", json={"pgn": pgn, "depth": 8})
    assert resp.status_code == 202
    job_id = resp.json()["job_id"]

    job_data: dict[str, Any] = {}
    for _ in range(50):
        poll = client.get(f"/api/import/jobs/{job_id}")
        assert poll.status_code == 200
        job_data = poll.json()
        if job_data["status"] in ("completed", "failed"):
            break
        time.sleep(0.02)

    assert job_data["status"] == "completed"
    assert job_data["progress"] == 100
    assert 1 <= len(job_data["reel_ids"]) <= 3

    feed_ids = {r["id"] for r in client.get("/api/feed").json()}
    for rid in job_data["reel_ids"]:
        assert rid in feed_ids


def test_background_import_rejected_without_stockfish(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(evaluator, "_engine", None)
    resp = client.post("/api/import/analyze", json={"pgn": "1. e4 e5 1-0", "depth": 8})
    assert resp.status_code == 503


def test_chesscom_and_lichess_import_with_mock_data(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    class FakeResponse:
        def __init__(self, status_code: int = 200, json_data: Any = None, text: str = "") -> None:
            self.status_code = status_code
            self._json = json_data
            self.text = text

        def json(self) -> Any:
            return self._json

        def raise_for_status(self) -> None:
            if self.status_code >= 400:
                raise httpx.HTTPStatusError("err", request=httpx.Request("GET", "https://example.com"), response=httpx.Response(self.status_code))

    class FakeAsyncClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        async def __aenter__(self) -> "FakeAsyncClient":
            return self

        async def __aexit__(self, *args: Any) -> None:
            pass

        async def get(self, url: str) -> FakeResponse:
            if "chess.com/pub/player/hikaru/games/archives" in url:
                return FakeResponse(json_data={"archives": ["https://api.chess.com/pub/player/hikaru/games/2026/12"]})
            if "chess.com/pub/player/hikaru/games/2026/12" in url:
                return FakeResponse(
                    json_data={
                        "games": [
                            {
                                "url": "https://chess.com/game/1",
                                "pgn": "1. e4 e5 2. Nf3 Nc6 1-0",
                                "white": {"username": "hikaru", "rating": 3200, "result": "win"},
                                "black": {"username": "opponent", "rating": 2900, "result": "resigned"},
                                "time_class": "blitz",
                                "end_time": 1700000000,
                            }
                        ]
                    }
                )
            if "lichess.org/api/games/user/drnykterstein" in url:
                ndjson = '{"id":"abc123","pgn":"1. d4 d5 1-0","players":{"white":{"user":{"name":"DrNykterstein"},"rating":3100},"black":{"user":{"name":"Challenger"},"rating":2800}},"winner":"white","speed":"bullet","createdAt":1700000000}'
                return FakeResponse(text=ndjson)
            return FakeResponse(status_code=404)

    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)

    cc_resp = client.get("/api/import/chesscom/hikaru")
    assert cc_resp.status_code == 200
    cc_games = cc_resp.json()
    assert len(cc_games) == 1
    assert "hikaru" in cc_games[0]["white"]

    li_resp = client.get("/api/import/lichess/drnykterstein")
    assert li_resp.status_code == 200
    li_games = li_resp.json()
    assert len(li_games) == 1
    assert "DrNykterstein" in li_games[0]["white"]
    for provider in ("chesscom", "lichess"):
        assert client.get(f"/api/import/{provider}/missing").status_code == 404
        assert client.get(f"/api/import/{provider}/wrong%3Fname").status_code == 422


@pytest.mark.parametrize("path", ["/api/import/analyze", "/api/analyze/pgn"])
def test_reject_invalid_imports(client: TestClient, path: str) -> None:
    for pgn in ["1. e4 e5 2. Bh6 Nc6 1-0", "1. e4 --", "1. e4 e5 *\n\n1. d4 d5 *"]:
        assert client.post(path, json={"pgn": pgn}).status_code == 400
    assert client.post(path, json={"pgn": "x" * 100_001}).status_code == 422
    assert len(client.get("/api/feed").json()) == 4


def test_local_api(client: TestClient) -> None:
    foreign = {"Origin": "http://example.invalid"}
    assert client.get("/api/feed", headers=foreign).status_code == 403
    assert client.post("/api/import/analyze", headers=foreign, json={"pgn": "1. e4"}).status_code == 403
    assert client.get("/api/feed", headers={"Host": "example.invalid"}).status_code == 400
    assert client.get("/api/feed", headers={"Origin": "http://localhost:5173"}).status_code == 200
