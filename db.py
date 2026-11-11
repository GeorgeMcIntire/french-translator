import sqlite3
from contextlib import closing
from pathlib import Path
import pydantic
import os


from translator import TranslationResult

DB_PATH = Path(os.getenv("DB_PATH", Path(__file__).parent / "translations.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS translations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    target_language TEXT NOT NULL,
    source_text TEXT NOT NULL,
    translation TEXT NOT NULL,
    had_errors INTEGER NOT NULL,
    result_json TEXT NOT NULL
)
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(SCHEMA)
    conn.execute(PROGRESS_SCHEMA)
    return conn


def save(text: str, target: str, result: TranslationResult) -> int:
    with closing(connect()) as conn, conn:
        cur = conn.execute(
            """INSERT INTO translations
                (target_language, source_text, translation, had_errors, result_json)
                VALUES (?, ?, ?, ?, ?)""",
            (target, text, result.translation, bool(result.fixes), result.model_dump_json()),
        )
        return cur.lastrowid
    
def list_recent(limit: int = 20) -> list[sqlite3.Row]:
    with closing(connect()) as conn:
        return conn.execute(
            """SELECT id, created_at, target_language, source_text, translation, had_errors
                FROM translations ORDER BY id DESC LIMIT ?""",
            (limit,),
        ).fetchall()


def get(translation_id: int) -> tuple[str, TranslationResult] | None:
    with closing(connect()) as conn:
        row = conn.execute(
            "SELECT target_language, result_json FROM translations WHERE id = ?",
            (translation_id,),
        ).fetchone()
    if row is None:
        return None
    try:
       return row["target_language"], TranslationResult.model_validate_json(row["result_json"])
    except pydantic.ValidationError:
        return None  # saved before the registers change

PROGRESS_SCHEMA = """
CREATE TABLE IF NOT EXISTS card_progress (
    word_id INTEGER PRIMARY KEY,
    status TEXT NOT NULL CHECK (status IN ('known', 'learning')),
    times_seen INTEGER NOT NULL DEFAULT 1,
    last_seen TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
)
"""


def next_card(level: str | None) -> dict | None:
    """Due 'learning' cards first, then unseen cards by frequency. Known cards are skipped."""
    with closing(connect()) as conn:
        row = conn.execute(
            """SELECT w.* FROM words w
                LEFT JOIN card_progress p ON p.word_id = w.id
                WHERE w.useful_for_flashcard
                AND (? IS NULL OR w.cefr_level = ?)
                AND (p.status IS NULL OR p.status = 'learning')
                ORDER BY
                CASE
                    WHEN p.status = 'learning'
                        AND p.last_seen < datetime('now', 'localtime', '-10 minutes') THEN 0
                    WHEN p.status IS NULL THEN 1
                    ELSE 2
                END,
                w.frequency
                LIMIT 1""",
            (level, level),
        ).fetchone()
    return dict(row) if row else None


def record_card(word_id: int, status: str) -> None:
    with closing(connect()) as conn, conn:
        conn.execute(
            """INSERT INTO card_progress (word_id, status) VALUES (?, ?)
                ON CONFLICT(word_id) DO UPDATE SET
                status = excluded.status,
                times_seen = times_seen + 1,
                last_seen = datetime('now', 'localtime')""",
            (word_id, status),
        )


def card_stats(level: str | None) -> dict:
    with closing(connect()) as conn:
        row = conn.execute(
            """SELECT COUNT(*) AS total,
                        COALESCE(SUM(p.status = 'known'), 0) AS known,
                        COALESCE(SUM(p.status = 'learning'), 0) AS learning
                FROM words w
                LEFT JOIN card_progress p ON p.word_id = w.id
                WHERE w.useful_for_flashcard AND (? IS NULL OR w.cefr_level = ?)""",
            (level, level),
        ).fetchone()
    return dict(row)