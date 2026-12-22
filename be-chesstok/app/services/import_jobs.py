import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from app.models.reports import ImportJobResponse
from app.services.classifier import analyze_game
from app.services.feed_service import feed_service
from app.services.parser import ParsedGame


class ImportJobManager:
    def __init__(self) -> None:
        self._jobs: dict[str, ImportJobResponse] = {}
        self._lock = threading.Lock()
        self._stopping = threading.Event()
        self._worker = ThreadPoolExecutor(max_workers=1)

    def close(self) -> None:
        self._stopping.set()
        self._worker.shutdown(wait=True)

    def start_job(self, parsed: ParsedGame, depth: int) -> ImportJobResponse | None:
        job = ImportJobResponse(
            job_id=uuid.uuid4().hex, status="queued", progress=0, current_ply=0, total_plies=len(parsed.moves)
        )
        with self._lock:
            if len(self._jobs) >= 4 or self._stopping.is_set():
                return None
            feed_service.storage.save_job(job)
            self._jobs[job.job_id] = job
            self._worker.submit(self._run_job, job, parsed, depth)
            return job.model_copy()

    def _run_job(self, job: ImportJobResponse, parsed: ParsedGame, depth: int) -> None:
        def on_progress(done: int, total: int) -> None:
            if self._stopping.is_set():
                raise RuntimeError("Import interrupted. Please try again.")
            with self._lock:
                job.status = "running"
                job.current_ply = done
                job.progress = min(99, done * 100 // total)

        try:
            on_progress(0, len(parsed.moves))
            analysis = analyze_game(parsed, depth=depth, on_progress=on_progress)
            reels = feed_service.create_reels_from_analysis(analysis)
            result = job.model_copy(update={"status": "completed", "progress": 100, "reel_ids": [r.id for r in reels]})
        except Exception as e:
            result = job.model_copy(update={"status": "failed", "error": str(e)})
        with self._lock:
            try:
                feed_service.storage.save_job(result)
            finally:
                del self._jobs[job.job_id]

    def get_job(self, job_id: str) -> ImportJobResponse | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.model_copy() if job else feed_service.storage.get_job(job_id)
