import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.analyzer import evaluator, centipawns_to_win_chance
from app.services.parser import parse_pgn_text
from app.services.classifier import analyze_game, MoveClassification

client = TestClient(app)


def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["engine_active"] is True
    assert data["feed_count"] >= 4


def test_centipawns_to_win_chance():
    assert centipawns_to_win_chance(0, None) == 50.0
    assert centipawns_to_win_chance(1000, None) > 95.0
    assert centipawns_to_win_chance(-1000, None) < 5.0
    assert centipawns_to_win_chance(None, 1) == 100.0
    assert centipawns_to_win_chance(None, -1) == 0.0


def test_get_feed():
    response = client.get("/api/feed")
    assert response.status_code == 200
    reels = response.json()
    assert len(reels) >= 4
    first = reels[0]
    assert "id" in first
    assert "moves" in first
    assert len(first["moves"]) > 0
    assert "accuracy" in first


def test_like_and_bookmark():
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


def test_add_comment():
    resp = client.post(
        "/api/feed/reel_opera_game/comments",
        json={"author": "TestMagnus", "text": "Insane tactical execution!"}
    )
    assert resp.status_code == 200
    comment = resp.json()
    assert comment["author"] == "TestMagnus"
    assert comment["text"] == "Insane tactical execution!"


def test_analyze_pgn():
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


def test_analyze_fen():
    start_fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    resp = client.post("/api/analyze/fen", json={"fen": start_fen, "depth": 8})
    assert resp.status_code == 200
    data = resp.json()
    assert data["best_move_uci"] in ["e2e4", "d2d4", "g1f3", "c2c4"]
    assert 40.0 <= data["win_chance_white"] <= 60.0
