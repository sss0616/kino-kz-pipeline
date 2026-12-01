import logging
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "output.db"
FIGURES_DIR = PROJECT_ROOT / "figures"
PREMIUM_PRICE = 10000

logger = logging.getLogger(__name__)


def read_sessions(conn):
    query = """
        SELECT s.*, m.movie_title, m.main_genre, c.cinema
        FROM sessions s
        JOIN movies m ON m.movie_id = s.movie_id
        JOIN cinemas c ON c.cinema_id = s.cinema_id
    """
    return pd.read_sql_query(query, conn)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / name, dpi=150)
    plt.close(fig)
    logger.info("Saved figures/%s", name)


def run_analysis():
    FIGURES_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    df = read_sessions(conn)
    conn.close()

    regular = df[df["price_adult"] < PREMIUM_PRICE]
    logger.info("Sessions: %d, movies: %d, cinemas: %d", len(df), df["movie_id"].nunique(), df["cinema_id"].nunique())
    logger.info("Sessions by city:\n%s", df["city"].value_counts().to_string())
    logger.info("Language share, %%:\n%s", (df["language"].value_counts(normalize=True) * 100).round(1).to_string())
    logger.info("Median adult price by city:\n%s", df.groupby("city")["price_adult"].median().to_string())
    logger.info("Premium sessions (adult price >= %d): %d", PREMIUM_PRICE, (df["price_adult"] >= PREMIUM_PRICE).sum())

    top = df["movie_title"].value_counts().head(10).sort_values()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(top.index, top.values, color="#7A5CC8")
    ax.set_xlabel("Number of sessions")
    ax.set_title("Top 10 movies by number of sessions")
    save(fig, "top_movies.png")

    pivot = df.pivot_table(index="city", columns="language", values="session_id", aggfunc="count", fill_value=0)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    pivot.plot(kind="bar", ax=ax, color=["#E8A33D", "#7A5CC8", "#4F8A8B", "#8E8A96"][: len(pivot.columns)])
    ax.set_xlabel("")
    ax.set_ylabel("Number of sessions")
    ax.set_title("Sessions by city and language")
    ax.tick_params(axis="x", rotation=0)
    save(fig, "city_language.png")

    by_hour = regular.groupby("session_hour")["price_adult"].median()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(by_hour.index, by_hour.values, color="#7A5CC8")
    ax.set_ylim(0, by_hour.max() + 300)
    ax.set_xlabel("Session start hour")
    ax.set_ylabel("Median adult price, tenge")
    ax.set_title("Adult ticket price during the day (without premium halls)")
    ax.set_xticks(range(0, 24, 1))
    save(fig, "price_by_hour.png")

    genres = df["main_genre"].value_counts().head(8).sort_values()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(genres.index, genres.values, color="#4F8A8B")
    ax.set_xlabel("Number of sessions")
    ax.set_title("Sessions by main genre")
    save(fig, "genres.png")

    return len(df)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_analysis()
