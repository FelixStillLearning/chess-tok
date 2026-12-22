import threading
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional

from app.services.classifier import analyze_game
from app.services.feed_service import feed_service
from app.services.parser import ParsedGame

JobStatus = Literal["queued", "running", "completed", "failed"]


@dataclass
class ImportJobState:
    job_id: str
    status: JobStatus = "queued"
    progress: int = 0
    current_ply: int = 0
    total_plies: int = 0
    reel_ids: List[str] = field(default_factory=list)
    error: Optional[str] = None


class ImportJobManager:
    def __init__(self) -> None:
        self._jobs: Dict[str, ImportJobState] = {}
        self._lock = threading.Lock()

    def start_job(self, parsed: ParsedGame, depth: int = 10) -> ImportJobState:
        job_id = str(uuid.uuid4())[:12]
        job = ImportJobState(
            job_id=job_id,
            status="running",
            progress=0,
            current_ply=0,
            total_plies=len(parsed.moves),
        )
        with self._lock:
            self._jobs[job_id] = job

        thread = threading.Thread(
            target=self._run_job,
            args=(job_id, parsed, depth),
            daemon=True,
        )
        thread.start()
        return job

    def _run_job(self, job_id: str, parsed: ParsedGame, depth: int) -> None:
        def on_progress(done: int, total: int) -> None:
            pct = int((done / total) * 100) if total > 0 else 100
            with self._lock:
                job = self._jobs.get(job_id)
                if job:
                    job.current_ply = done
                    job.total_plies = total
                    job.progress = min(99, pct)

        try:
            analysis = analyze_game(parsed, depth=depth, on_progress=on_progress)
            reels = feed_service.create_reels_from_analysis(analysis, max_reels=3)
            with self._lock:
                job = self._jobs.get(job_id)
                if job:
                    job.status = "completed"
                    job.progress = 100
                    job.current_ply = job.total_plies
                    job.reel_ids = [r.id for r in reels]
        except Exception as e:
            with self._lock:
                job = self._jobs.get(job_id)
                if job:
                    job.status = "failed"
                    job.error = str(e)

    def get_job(self, job_id: str) -> Optional[ImportJobState]:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            return ImportJobState(
                job_id=job.job_id,
                status=job.status,
                progress=job.progress,
                current_ply=job.current_ply,
                total_plies=job.total_plies,
                reel_ids=list(job.reel_ids),
                error=job.error,
            )


import_job_manager = ImportJobManager()
