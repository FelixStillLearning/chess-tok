import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Load .env file
BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


def resolve_stockfish_path() -> str | None:
    """Auto-detects Stockfish binary path on Linux, Windows, or PATH."""
    env_path = os.getenv("STOCKFISH_PATH")
    if env_path:
        p = Path(env_path)
        if p.is_file():
            return str(p.resolve())
        # check relative to BASE_DIR
        rel_p = BASE_DIR / env_path
        if rel_p.is_file():
            return str(rel_p.resolve())

    engines_dir = BASE_DIR / "engines"
    candidates = []

    if sys.platform.startswith("linux") or sys.platform.startswith("darwin"):
        candidates = [
            engines_dir / "stockfish-linux-x86-64",
            engines_dir / "stockfish-linux-x86-64-universal",
            engines_dir / "stockfish",
            engines_dir / "stockfish-macos-universal",
        ]
    elif sys.platform.startswith("win"):
        candidates = [
            engines_dir / "stockfish-windows-x86-64-avx2.exe",
            engines_dir / "stockfish-windows-x86-64-universal.exe",
            engines_dir / "stockfish.exe",
        ]

    for candidate in candidates:
        if candidate.is_file():
            # make sure executable on posix
            if not sys.platform.startswith("win"):
                try:
                    os.chmod(candidate, 0o755)
                except Exception:
                    pass
            return str(candidate.resolve())

    # Check system PATH
    system_sf = shutil.which("stockfish")
    if system_sf:
        return system_sf

    return None


@dataclass
class EngineConfig:
    engine_path: str | None = None
    depth: int = 12
    threads: int = 2
    hash_size_mb: int = 128

    def __post_init__(self) -> None:
        if self.engine_path is None:
            self.engine_path = resolve_stockfish_path()
        self.depth = int(os.getenv("ENGINE_DEPTH", "12"))
        self.threads = int(os.getenv("ENGINE_THREADS", "2"))
        self.hash_size_mb = int(os.getenv("ENGINE_HASH", "128"))


@dataclass
class AppConfig:
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))
    db_path: Path = field(
        default_factory=lambda: Path(os.getenv("CHESSTOK_DB_PATH", str(BASE_DIR / "chesstok.db")))
    )
    engine: EngineConfig = field(default_factory=EngineConfig)


config = AppConfig()
