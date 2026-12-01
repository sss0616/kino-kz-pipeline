import logging
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_PATH = PROJECT_ROOT / "data" / "clean_sessions.csv"
DB_PATH = PROJECT_ROOT / "data" / "output.db"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "create_tables.sql"

MOVIE_COLUMNS = ["movie_id", "movie_title", "genre", "main_genre", "age_rating", "is_presale"]
CINEMA_COLUMNS = ["cinema_id", "cinema", "city"]
SESSION_COLUMNS = [
    "session_id", "movie_id", "cinema_id", "city", "hall", "session_datetime", "weekday",
    "session_hour", "is_evening", "language", "format", "price_adult", "price_child",
    "price_student", "price_vip", "source_url", "scraped_at",
]

logger = logging.getLogger(__name__)


def upsert(conn, table, columns, key, rows):
    placeholders = ", ".join("?" for _ in columns)
    updates = ", ".join(f"{c} = excluded.{c}" for c in columns if c != key)
    sql = (
        f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders}) "
        f"ON CONFLICT({key}) DO UPDATE SET {updates}"
    )
    conn.executemany(sql, rows)


def to_rows(df):
    df = df.astype(object).where(df.notna(), None)
    return [tuple(row) for row in df.itertuples(index=False)]


def run_loader():
    df = pd.read_csv(CLEAN_PATH)
    for column in ["price_adult", "price_child", "price_student", "price_vip"]:
        df[column] = df[column].astype("Int64")
    logger.info("Clean rows to load: %d", len(df))

    movies = df[MOVIE_COLUMNS].drop_duplicates(subset=["movie_id"])
    cinemas = df[CINEMA_COLUMNS].drop_duplicates(subset=["cinema_id"])
    sessions = df[SESSION_COLUMNS]

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    before = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
    with conn:
        upsert(conn, "movies", MOVIE_COLUMNS, "movie_id", to_rows(movies))
        upsert(conn, "cinemas", CINEMA_COLUMNS, "cinema_id", to_rows(cinemas))
        upsert(conn, "sessions", SESSION_COLUMNS, "session_id", to_rows(sessions))
    after = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]

    with conn:
        conn.execute(
            "INSERT INTO load_log (run_time, input_rows, new_sessions, total_sessions) VALUES (?, ?, ?, ?)",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), len(df), after - before, after),
        )

    logger.info("Movies in table: %d", conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0])
    logger.info("Cinemas in table: %d", conn.execute("SELECT COUNT(*) FROM cinemas").fetchone()[0])
    logger.info("Loading finished: %d new sessions, %d sessions in table", after - before, after)
    conn.close()
    return after


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_loader()
