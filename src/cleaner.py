import logging
from pathlib import Path

import pandas as pd
import pandera.pandas as pa

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = PROJECT_ROOT / "data" / "raw_sessions.csv"
CLEAN_PATH = PROJECT_ROOT / "data" / "clean_sessions.csv"

CITY_NAMES = {"Алматы": "Almaty", "Астана": "Astana"}
LANGUAGES = {"КАЗ": "kaz", "РУС": "rus", "ENG": "eng", "АНГ": "eng"}
PRICE_COLUMNS = ["price_adult", "price_child", "price_student", "price_vip"]

logger = logging.getLogger(__name__)

schema = pa.DataFrameSchema(
    {
        "session_id": pa.Column(int, unique=True),
        "movie_id": pa.Column(int),
        "movie_title": pa.Column(str),
        "age_rating": pa.Column(int, pa.Check.isin([0, 6, 12, 14, 16, 18, 21])),
        "city": pa.Column(str, pa.Check.isin(list(CITY_NAMES.values()))),
        "cinema_id": pa.Column(int),
        "cinema": pa.Column(str),
        "session_datetime": pa.Column("datetime64[ns]"),
        "language": pa.Column(str, pa.Check.isin(["kaz", "rus", "eng", "other", "unknown"])),
        "price_adult": pa.Column("Int64", pa.Check.in_range(100, 100000), nullable=True),
        "price_child": pa.Column("Int64", pa.Check.ge(0), nullable=True),
        "price_student": pa.Column("Int64", pa.Check.ge(0), nullable=True),
        "price_vip": pa.Column("Int64", pa.Check.ge(0), nullable=True),
        "is_evening": pa.Column(int, pa.Check.isin([0, 1])),
    }
)


def clean_text(series):
    return (
        series.astype("string")
        .str.replace(" ", " ", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )


def to_price(series):
    digits = clean_text(series).str.replace(r"[^\d]", "", regex=True)
    return pd.to_numeric(digits.replace("", pd.NA), errors="coerce").astype("Int64")


def remove_language(tags):
    if pd.isna(tags):
        return "unknown"
    words = [word for word in tags.split() if word not in LANGUAGES]
    return " ".join(words) if words else "unknown"


def keep_language(tags):
    if pd.isna(tags):
        return tags
    return " ".join(word for word in tags.split() if word in LANGUAGES)


def get_language(tags):
    if pd.isna(tags) or tags == "":
        return "unknown"
    for word in tags.split():
        if word in LANGUAGES:
            return LANGUAGES[word]
    return "other"


def get_format(tags):
    if pd.isna(tags):
        return "2D"
    found = [word for word in tags.split() if word not in LANGUAGES]
    return " ".join(found) if found else "2D"


def run_cleaner():
    df = pd.read_csv(RAW_PATH, dtype=str)
    logger.info("Raw rows: %d", len(df))
    logger.info("Missing values before cleaning:\n%s", df.isna().sum().to_string())
    for column in PRICE_COLUMNS:
        logger.info("%s: %d cells with '–' (no price)", column, (df[column].str.strip() == "–").sum())

    text_columns = ["movie_title", "genre", "cinema", "hall", "tags", "city", "session_time", "age_rating"]
    for column in text_columns:
        df[column] = clean_text(df[column])

    before = len(df)
    df = df.dropna(subset=["session_id", "movie_id", "cinema_id", "session_time", "session_date", "cinema"])
    logger.info("Removed %d rows without key fields", before - len(df))

    shifted = df["hall"] == df["cinema"]
    df.loc[shifted, "hall"] = df.loc[shifted, "tags"].apply(remove_language)
    df.loc[shifted, "tags"] = df.loc[shifted, "tags"].apply(keep_language)
    logger.info("Fixed %d rows where the hall was shifted into tags", shifted.sum())

    before = len(df)
    df = df.drop_duplicates(subset=["session_id"])
    logger.info("Removed %d duplicate sessions", before - len(df))

    df["session_id"] = df["session_id"].astype(int)
    df["movie_id"] = df["movie_id"].astype(int)
    df["cinema_id"] = df["cinema_id"].astype(int)
    df["age_rating"] = df["age_rating"].str.extract(r"(\d+)")[0].fillna(0).astype(int)
    df["is_presale"] = df["is_presale"].map({"True": 1, "False": 0}).fillna(0).astype(int)

    for column in PRICE_COLUMNS:
        df[column] = to_price(df[column])
    before = len(df)
    df = df[df[PRICE_COLUMNS].notna().any(axis=1)]
    logger.info("Removed %d rows without any price", before - len(df))

    df["session_datetime"] = pd.to_datetime(df["session_date"] + " " + df["session_time"], format="%Y-%m-%d %H:%M", errors="coerce")
    before = len(df)
    df = df.dropna(subset=["session_datetime"])
    logger.info("Removed %d rows with wrong date or time", before - len(df))

    df["city"] = df["city"].map(CITY_NAMES).fillna(df["city"])
    df["main_genre"] = df["genre"].str.split("•").str[0].str.strip().str.lower()
    df["genre"] = df["genre"].str.replace(" • ", ", ", regex=False).str.lower()
    df["language"] = df["tags"].apply(get_language)
    df["format"] = df["tags"].apply(get_format)
    df["hall"] = df["hall"].fillna("unknown")
    df["weekday"] = df["session_datetime"].dt.day_name()
    df["session_hour"] = df["session_datetime"].dt.hour
    df["is_evening"] = (df["session_hour"] >= 18).astype(int)
    df["scraped_at"] = pd.to_datetime(df["scraped_at"], errors="coerce")

    df = df.drop(columns=["tags", "session_date", "session_time"])
    df = df.sort_values(["city", "session_datetime", "cinema"]).reset_index(drop=True)

    df = schema.validate(df)
    logger.info("Pandera validation passed")
    logger.info("Missing values after cleaning:\n%s", df.isna().sum().to_string())

    df.to_csv(CLEAN_PATH, index=False, encoding="utf-8")
    logger.info("Cleaning finished: %d clean rows saved to %s", len(df), CLEAN_PATH)
    return len(df)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_cleaner()
