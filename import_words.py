"""One-off import of data/french.json into the words table. Safe to re-run."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

from db import DB_PATH

SOURCE = Path(__file__).parent / "french.json"

SCHEMA = """
CREATE TABLE words (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    article_with_word TEXT,
    cefr_level TEXT,
    english TEXT,
    example_fr TEXT,
    example_en TEXT,
    pos TEXT,
    frequency INTEGER,
    useful_for_flashcard INTEGER
)
"""


def main() -> None:
    records = json.loads(SOURCE.read_text(encoding="utf-8"))
    rows = [
        (
            r["word"],
            r.get("article_with_word") or None,
            r.get("cefr_level"),
            r.get("english_translation"),
            r.get("example_sentence_native"),
            r.get("example_sentence_english"),
            r.get("pos"),
            r.get("word_frequency"),
            bool(r.get("useful_for_flashcard")),
        )
        for r in records
    ]
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        conn.execute("DROP TABLE IF EXISTS words")
        conn.execute(SCHEMA)
        conn.executemany(
            """INSERT INTO words (word, article_with_word, cefr_level, english,
                example_fr, example_en, pos, frequency, useful_for_flashcard)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )
        conn.execute("CREATE INDEX idx_words_level ON words (cefr_level, frequency)")
    print(f"Imported {len(rows):,} words")


if __name__ == "__main__":
    main()