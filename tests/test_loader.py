import sqlite3

import pandas as pd

from src import loader


def make_clean():
    return pd.DataFrame([
        {"session_id": i, "movie_id": 12398, "cinema_id": 11 + i % 2, "city": "Almaty", "hall": "Зал 5",
         "session_datetime": "2026-12-02 18:10:00", "weekday": "Wednesday", "session_hour": 18,
         "is_evening": 1, "language": "kaz", "format": "2D", "price_adult": 1700, "price_child": None,
         "price_student": 1300, "price_vip": None, "source_url": "https://kino.kz/ru/movie/12398",
         "scraped_at": "2026-12-01 19:00:00", "movie_title": "Күлпәш", "genre": "драма",
         "main_genre": "драма", "age_rating": 16, "is_presale": 0, "cinema": f"Cinema {11 + i % 2}"}
        for i in range(1, 6)
    ])


def test_repeated_load_has_no_duplicates(tmp_path, monkeypatch):
    clean = tmp_path / "clean.csv"
    make_clean().to_csv(clean, index=False)
    monkeypatch.setattr(loader, "CLEAN_PATH", clean)
    monkeypatch.setattr(loader, "DB_PATH", tmp_path / "test.db")

    assert loader.run_loader() == 5
    assert loader.run_loader() == 5

    conn = sqlite3.connect(tmp_path / "test.db")
    assert conn.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM cinemas").fetchone()[0] == 2
    log = conn.execute("SELECT new_sessions FROM load_log ORDER BY run_id").fetchall()
    assert log == [(5,), (0,)]
    assert conn.execute("SELECT price_child FROM sessions LIMIT 1").fetchone()[0] is None
