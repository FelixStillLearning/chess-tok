import sqlite3
import time
from pathlib import Path
from typing import List, Optional

from app.models.evaluation import Comment, FeedReel
from app.models.reports import ImportJobResponse


class ReelStorage:
    """SQLite persistence layer for ChessTok reels, interactions, and comments."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS reels (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    is_liked INTEGER NOT NULL DEFAULT 0,
                    likes_count INTEGER NOT NULL DEFAULT 0,
                    is_bookmarked INTEGER NOT NULL DEFAULT 0,
                    bookmarks_count INTEGER NOT NULL DEFAULT 0,
                    sort_order INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS import_jobs (
                    id TEXT PRIMARY KEY,
                    payload TEXT NOT NULL
                );
                UPDATE import_jobs SET payload = json_set(payload, '$.status', 'failed',
                    '$.error', 'Import interrupted. Please try again.')
                WHERE json_extract(payload, '$.status') = 'queued';

                CREATE TABLE IF NOT EXISTS comments (
                    id TEXT PRIMARY KEY,
                    reel_id TEXT NOT NULL,
                    author TEXT NOT NULL,
                    avatar TEXT NOT NULL,
                    text TEXT NOT NULL,
                    likes INTEGER NOT NULL DEFAULT 0,
                    time_ago TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    FOREIGN KEY (reel_id) REFERENCES reels(id) ON DELETE CASCADE
                );
                """
            )

    def save_job(self, job: ImportJobResponse) -> None:
        with self._connect() as conn:
            conn.execute("INSERT OR REPLACE INTO import_jobs VALUES (?, ?)", (job.job_id, job.model_dump_json()))
            conn.execute("""DELETE FROM import_jobs WHERE rowid IN (
                SELECT rowid FROM import_jobs WHERE json_extract(payload, '$.status') != 'queued'
                ORDER BY rowid DESC LIMIT -1 OFFSET 100)""")

    def get_job(self, job_id: str) -> ImportJobResponse | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload FROM import_jobs WHERE id = ?", (job_id,)).fetchone()
            return ImportJobResponse.model_validate_json(row["payload"]) if row else None

    def next_sort_order(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COALESCE(MAX(sort_order), 100) AS max_order FROM reels").fetchone()
            return int(row["max_order"]) + 1

    def save_reel(self, reel: FeedReel, sort_order: Optional[int] = None) -> None:
        order = sort_order if sort_order is not None else self.next_sort_order()
        payload = reel.model_dump_json()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO reels (
                    id, category, payload, is_liked, likes_count,
                    is_bookmarked, bookmarks_count, sort_order
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    category = excluded.category,
                    payload = excluded.payload
                """,
                (
                    reel.id,
                    reel.category,
                    payload,
                    int(reel.is_liked),
                    reel.likes_count,
                    int(reel.is_bookmarked),
                    reel.bookmarks_count,
                    order,
                ),
            )

    def _hydrate_reel(self, conn: sqlite3.Connection, row: sqlite3.Row) -> FeedReel:
        reel = FeedReel.model_validate_json(row["payload"])
        comment_rows = conn.execute(
            """
            SELECT id, author, avatar, text, likes, time_ago
            FROM comments
            WHERE reel_id = ?
            ORDER BY created_at DESC
            """,
            (reel.id,),
        ).fetchall()
        comments = [
            Comment(
                id=c["id"],
                author=c["author"],
                avatar=c["avatar"],
                text=c["text"],
                likes=c["likes"],
                time_ago=c["time_ago"],
            )
            for c in comment_rows
        ]
        reel.is_liked = bool(row["is_liked"])
        reel.likes_count = int(row["likes_count"])
        reel.is_bookmarked = bool(row["is_bookmarked"])
        reel.bookmarks_count = int(row["bookmarks_count"])
        reel.comments = comments
        reel.comments_count = len(comments)
        return reel

    def list_reels(self, category: Optional[str] = None) -> List[FeedReel]:
        with self._connect() as conn:
            if category and category != "all":
                rows = conn.execute(
                    "SELECT * FROM reels WHERE category = ? ORDER BY sort_order DESC",
                    (category,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM reels ORDER BY sort_order DESC").fetchall()
            return [self._hydrate_reel(conn, row) for row in rows]

    def get_reel(self, reel_id: str) -> Optional[FeedReel]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM reels WHERE id = ?", (reel_id,)).fetchone()
            if not row:
                return None
            return self._hydrate_reel(conn, row)

    def toggle_like(self, reel_id: str) -> Optional[FeedReel]:
        with self._connect() as conn:
            row = conn.execute(
                """UPDATE reels SET is_liked = NOT is_liked,
                   likes_count = MAX(0, likes_count + CASE WHEN is_liked THEN -1 ELSE 1 END)
                   WHERE id = ? RETURNING *""",
                (reel_id,),
            ).fetchone()
            return self._hydrate_reel(conn, row) if row else None

    def toggle_bookmark(self, reel_id: str) -> Optional[FeedReel]:
        with self._connect() as conn:
            row = conn.execute(
                """UPDATE reels SET is_bookmarked = NOT is_bookmarked,
                   bookmarks_count = MAX(0, bookmarks_count + CASE WHEN is_bookmarked THEN -1 ELSE 1 END)
                   WHERE id = ? RETURNING *""",
                (reel_id,),
            ).fetchone()
            return self._hydrate_reel(conn, row) if row else None

    def add_comment(self, reel_id: str, comment: Comment) -> Optional[Comment]:
        with self._connect() as conn:
            exists = conn.execute("SELECT 1 FROM reels WHERE id = ?", (reel_id,)).fetchone()
            if not exists:
                return None
            conn.execute(
                """
                INSERT INTO comments (id, reel_id, author, avatar, text, likes, time_ago, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    comment.id,
                    reel_id,
                    comment.author,
                    comment.avatar,
                    comment.text,
                    comment.likes,
                    comment.time_ago,
                    time.time(),
                ),
            )
        return comment
