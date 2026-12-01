import pandas as pd

from src import cleaner


def make_raw(rows):
    base = {
        "session_id": "1", "cinema_id": "11", "session_time": "18:10", "cinema": "Saryarqa Cinema",
        "hall": "Зал 5", "tags": "КАЗ", "price_adult": "1 700 ₸", "price_child": "800 ₸",
        "price_student": "1 300 ₸", "price_vip": "–", "movie_id": "12398", "movie_title": "Күлпәш",
        "genre": "драма", "age_rating": "16+", "is_presale": "False", "city": "Алматы",
        "session_date": "2026-12-02", "source_url": "https://kino.kz/ru/movie/12398",
        "scraped_at": "2026-12-01 19:00:00",
    }
    return pd.DataFrame([{**base, **row} for row in rows])


def run_on(tmp_path, monkeypatch, df):
    raw, clean = tmp_path / "raw.csv", tmp_path / "clean.csv"
    df.to_csv(raw, index=False)
    monkeypatch.setattr(cleaner, "RAW_PATH", raw)
    monkeypatch.setattr(cleaner, "CLEAN_PATH", clean)
    count = cleaner.run_cleaner()
    return count, pd.read_csv(clean)


def test_price_conversion():
    prices = cleaner.to_price(pd.Series(["1 700 ₸", "–", "30 000 ₸"]))
    assert prices.tolist()[0] == 1700
    assert pd.isna(prices.tolist()[1])
    assert prices.tolist()[2] == 30000


def test_language_and_format():
    assert cleaner.get_language("КАЗ") == "kaz"
    assert cleaner.get_language("") == "unknown"
    assert cleaner.get_format("РУС 3D") == "3D"
    assert cleaner.get_format("РУС") == "2D"


def test_full_cleaning(tmp_path, monkeypatch):
    df = make_raw([
        {"session_id": "1"},
        {"session_id": "1"},
        {"session_id": "2", "session_time": None},
        {"session_id": "3", "price_adult": "–", "price_child": "–", "price_student": "–"},
        {"session_id": "4", "cinema": "Kinopark 11", "hall": "Kinopark 11", "tags": "Зал 9 РУС"},
        {"session_id": "5", "cinema": "  Saryarqa   Cinema ", "session_time": "21:00"},
    ])
    count, out = run_on(tmp_path, monkeypatch, df)
    assert count == 3
    assert out["session_id"].is_unique
    fixed = out[out["session_id"] == 4].iloc[0]
    assert fixed["hall"] == "Зал 9" and fixed["language"] == "rus"
    row = out[out["session_id"] == 5].iloc[0]
    assert row["cinema"] == "Saryarqa Cinema"
    assert row["is_evening"] == 1 and row["age_rating"] == 16 and row["city"] == "Almaty"
    assert pd.isna(out[out["session_id"] == 1].iloc[0]["price_vip"])
