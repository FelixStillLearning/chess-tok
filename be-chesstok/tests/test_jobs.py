import threading
import time
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.models.evaluation import MoveClassification
from app.models.reports import ImportJobResponse
from app.services.analyzer import evaluator
from app.services.feed_service import feed_service
from app.services.import_jobs import ImportJobManager


def wait_for_job(client: TestClient, job_id: str) -> dict[str, Any]:
    for _ in range(200):
        job: dict[str, Any] = client.get(f"/api/import/jobs/{job_id}").json()
        if job["status"] in {"completed", "failed"}:
            return job
        time.sleep(0.01)
    pytest.fail("Import never finished")


def test_bounded_serial_imports(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    entered, release = threading.Event(), threading.Event()
    engine = evaluator._engine
    assert engine
    analyse = engine.analyse
    calls = 0

    def slow(*args: Any, **kwargs: Any) -> Any:
        nonlocal calls
        calls += 1
        entered.set()
        assert release.wait(3)
        return analyse(*args, **kwargs)

    monkeypatch.setattr(engine, "analyse", slow)
    try:
        jobs = [client.post("/api/import/analyze", json={"pgn": "1. e4 e5"}) for _ in range(4)]
        assert entered.wait(1)
        assert client.post("/api/import/analyze", json={"pgn": "1. e4"}).status_code == 429
        assert calls == 1
    finally:
        release.set()
    for job in jobs:
        assert wait_for_job(client, job.json()["job_id"])["status"] == "completed"
    assert calls == 12


def test_engine_failure_never_publishes_material(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError("engine disconnected")

    monkeypatch.setattr(evaluator._engine, "analyse", fail)
    response = client.post("/api/import/analyze", json={"pgn": "1. d4 d5"})
    job = wait_for_job(client, response.json()["job_id"])
    assert job["status"] == "failed"
    assert "Stockfish" in job["error"]
    assert len(client.get("/api/feed").json()) == 4
    assert not client.get("/api/health").json()["engine_active"]


def test_saved_job_survives_restart(client: TestClient) -> None:
    job_id = client.post("/api/import/analyze", json={"pgn": "1. d4 d5"}).json()["job_id"]
    job = wait_for_job(client, job_id)
    assert job["status"] == "completed"
    manager = ImportJobManager()
    try:
        stored = manager.get_job(job_id)
        assert stored and stored.model_dump() == job
    finally:
        manager.close()


def test_restart_marks_abandoned_jobs_and_prunes_history(client: TestClient) -> None:
    storage = feed_service.storage
    job = ImportJobResponse(job_id="abandoned", status="queued", progress=0, current_ply=0, total_plies=2)
    storage.save_job(job)
    for n in range(101):
        storage.save_job(job.model_copy(update={"job_id": str(n), "status": "completed"}))
    storage.init_schema()
    assert storage.get_job("0") is None
    failed = storage.get_job("abandoned")
    assert failed and failed.status == "failed"


def test_refresh_material_reels_preserves_interactions(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    service = feed_service
    reel = service.get_reel("reel_opera_game")
    assert reel
    service.toggle_like(reel.id)
    reel.analysis_source = "unknown"
    service.storage.save_reel(reel)
    with monkeypatch.context() as m:
        m.setattr(evaluator, "_engine", None)
        service.load()
        material = service.get_reel(reel.id)
        assert material and material.analysis_source == "material"
        assert material.moves[0].best_move_uci is None
    service.load()
    refreshed = service.get_reel(reel.id)
    assert refreshed and refreshed.analysis_source == "stockfish" and refreshed.is_liked
    assert refreshed.moves[0].best_move_uci


def test_import_limits_and_orders_competing_moments(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    labels = iter([MoveClassification.GREAT, MoveClassification.BLUNDER,
                   MoveClassification.BRILLIANT, MoveClassification.BLUNDER])

    def classify(**kwargs: Any) -> tuple[MoveClassification, bool, str]:
        return next(labels), False, "Test moment"

    monkeypatch.setattr("app.services.classifier.classify_move", classify)
    job_id = client.post("/api/import/analyze", json={"pgn": "1. e4 e5 2. Nf3 Nc6 *"}).json()["job_id"]
    job = wait_for_job(client, job_id)
    reels = [client.get("/api/feed/" + rid).json() for rid in job["reel_ids"]]
    assert [r["key_moments"][0]["ply"] for r in reels] == [2, 1, 3]
    for reel in reels:
        assert reel["title"] == reel["key_moments"][0]["title"]


def test_exited_engine_is_unavailable_before_next_import(client: TestClient) -> None:
    assert evaluator._engine
    evaluator._engine.returncode.set_result(1)
    assert not client.get("/api/health").json()["engine_active"]
    assert client.post("/api/import/analyze", json={"pgn": "1. e4 e5"}).status_code == 503
