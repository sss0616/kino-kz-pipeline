import argparse
import logging

from src.cleaner import run_cleaner
from src.loader import run_loader
from src.scraper import run_scraper

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("pipeline")


def main():
    parser = argparse.ArgumentParser(description="kino.kz pipeline without Airflow")
    parser.add_argument("--skip-scrape", action="store_true", help="use the existing data/raw_sessions.csv")
    args = parser.parse_args()

    if args.skip_scrape:
        logger.info("Step 1: scraping skipped, using data/raw_sessions.csv")
    else:
        raw_rows = run_scraper()
        logger.info("Step 1: %d raw rows", raw_rows)

    clean_rows = run_cleaner()
    logger.info("Step 2: %d clean rows", clean_rows)

    total = run_loader()
    logger.info("Step 3: %d sessions in SQLite", total)


if __name__ == "__main__":
    main()
