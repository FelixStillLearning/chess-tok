from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.services.storage import ReelStorage


def test_equal_length_games_keep_distinct_links_and_interactions(client: TestClient) -> None:
    def add(pgn: str) -> str:
        response = client.post("/api/analyze/pgn", json={"pgn": pgn})
        assert response.status_code == 200
        return f"/api/feed/user_{response.json()['id']}"

    first = add("1. e4 e5 *")
    client.post(first + "/like")
    client.post(first + "/comments", json={"text": "Game A"})
    second = add("1. d4 d5 *")
    assert first != second
    assert client.get(first).json()["moves"][0]["san"] == "e4"
    assert not client.get(second).json()["comments"]
    assert not client.get(second).json()["is_liked"]
    assert first == add("1. e4 e5 *")
    assert client.get(first).json()["comments"][0]["text"] == "Game A"


@pytest.mark.parametrize("action", ["like", "bookmark"])
def test_concurrent_toggles(client: TestClient, tmp_path: Path, action: str) -> None:
    storage = ReelStorage(tmp_path / "test.db")
    toggle = storage.toggle_like if action == "like" else storage.toggle_bookmark
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(toggle, ["reel_opera_game"] * 8))
    assert sorted(getattr(r, action + "s_count") for r in results) == [0] * 4 + [1] * 4
    assert client.get("/api/feed/reel_opera_game").json()[action + "s_count"] == 0
