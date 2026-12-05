
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATABASE_PATH = PROJECT_ROOT / "database" / "automation.db"


def current_timestamp():
    return datetime.now(
        timezone.utc
    ).isoformat(timespec="seconds")


class AutomationDB:
    """Store automation execution history in SQLite."""

    def __init__(self, db_path=DATABASE_PATH):

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize()

    def connect(self):
        connection = sqlite3.connect(
            self.db_path,
            timeout=30
        )

        connection.row_factory = sqlite3.Row

        return connection

    def initialize(self):
        """Create database tables."""

        with closing(self.connect()) as conn:

            conn.execute("PRAGMA journal_mode=WAL")

            conn.executescript("""
                CREATE TABLE IF NOT EXISTS task_runs (

                    run_id INTEGER PRIMARY KEY AUTOINCREMENT,

                    task_id TEXT NOT NULL,

                    keyword TEXT,

                    target_url TEXT,

                    status TEXT NOT NULL,

                    attempts INTEGER DEFAULT 0,

                    result TEXT,

                    error TEXT,

                    started_at TEXT NOT NULL,

                    finished_at TEXT
                );

                CREATE INDEX IF NOT EXISTS
                idx_task_runs_task_id
                ON task_runs(task_id);

                CREATE INDEX IF NOT EXISTS
                idx_task_runs_status
                ON task_runs(status);
            """)

    def start_run(self, task):
        """Create a new execution record."""

        with closing(self.connect()) as conn:

            with conn:

                cursor = conn.execute("""
                    INSERT INTO task_runs (
                        task_id,
                        keyword,
                        target_url,
                        status,
                        attempts,
                        started_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    str(task["task_id"]),
                    task.get("keyword", ""),
                    task.get("target_url", ""),
                    "In Progress",
                    0,
                    current_timestamp()
                ))

                return cursor.lastrowid

    def record_attempt(
        self,
        run_id,
        attempt,
        error=None
    ):
        """Save the latest attempt number and error."""

        with closing(self.connect()) as conn:

            with conn:

                cursor = conn.execute("""
                    UPDATE task_runs
                    SET attempts = ?,
                        error = ?
                    WHERE run_id = ?
                """, (
                    attempt,
                    str(error)[:1000] if error else None,
                    run_id
                ))

                if cursor.rowcount != 1:
                    raise ValueError(
                        f"Run not found: {run_id}"
                    )

    def finish_run(
        self,
        run_id,
        status,
        result=None,
        error=None
    ):
        """Finish an execution record."""

        if status not in ("Completed", "Failed"):
            raise ValueError("Invalid final status.")

        with closing(self.connect()) as conn:

            with conn:

                cursor = conn.execute("""
                    UPDATE task_runs
                    SET status = ?,
                        result = ?,
                        error = ?,
                        finished_at = ?
                    WHERE run_id = ?
                """, (
                    status,
                    str(result)[:45000] if result else None,
                    str(error)[:1000] if error else None,
                    current_timestamp(),
                    run_id
                ))

                if cursor.rowcount != 1:
                    raise ValueError(
                        f"Run not found: {run_id}"
                    )

    def get_summary(self):
        """Count execution records by status."""

        summary = {
            "In Progress": 0,
            "Completed": 0,
            "Failed": 0
        }

        with closing(self.connect()) as conn:

            rows = conn.execute("""
                SELECT status, COUNT(*) AS total
                FROM task_runs
                GROUP BY status
            """).fetchall()

            for row in rows:
                summary[row["status"]] = row["total"]

        return summary

    def get_recent_history(self, limit=10):
        """Return the most recent execution records."""

        if limit < 1:
            raise ValueError("Limit must be positive.")

        with closing(self.connect()) as conn:

            rows = conn.execute("""
                SELECT *
                FROM task_runs
                ORDER BY run_id DESC
                LIMIT ?
            """, (limit,)).fetchall()

            return [dict(row) for row in rows]
