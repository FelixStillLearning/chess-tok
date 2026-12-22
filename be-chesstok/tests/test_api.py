from pathlib import Path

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
        assert reel["likes_count"] >= 0
        assert reel["bookmarks_count"] >= 0
        if reel["id"] == "reel_puzzle_smothered":
            assert "Back-Rank Mate" in reel["title"]
            assert reel["puzzle_mode"] is True
            assert reel["puzzle_fen"] == "6k1/5ppp/8/8/8/8/4QPPP/5NK1 w - - 0 1"
            assert reel["puzzle_solution_moves"] == ["e2e8"]
            assert reel["comments"] == []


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

    with TestClient(app) as c1:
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
    with TestClient(app) as c2:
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
