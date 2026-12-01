import logging
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = PROJECT_ROOT / "data" / "raw_sessions.csv"

BASE_URL = "https://kino.kz"
CITIES = ["Алматы", "Астана"]
CITY_IDS = {"Астана": "1", "Алматы": "2"}
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
DAYS_PER_MOVIE = 2
MAX_RETRIES = 2
HEADLESS = True

logger = logging.getLogger(__name__)


def choose_city(page, city):
    page.goto(f"{BASE_URL}/ru/movie", wait_until="domcontentloaded")
    page.wait_for_selector('a[href^="/ru/movie/"]', timeout=30000)
    try:
        city_button = page.locator('button[aria-haspopup="dialog"]').filter(has_text=re.compile("|".join(CITY_IDS))).first
        city_button.click(timeout=10000)
        page.get_by_role("dialog").get_by_role("button", name=city, exact=True).click(timeout=10000)
        page.wait_for_timeout(2000)
        logger.info("City selected in the pop-up: %s", city)
    except PlaywrightTimeout:
        page.context.add_cookies([{"name": "city", "value": CITY_IDS[city], "domain": "kino.kz", "path": "/"}])
        page.reload(wait_until="domcontentloaded")
        page.wait_for_selector('a[href^="/ru/movie/"]', timeout=30000)
        logger.info("City selected with cookie: %s", city)


def get_movies(page):
    cards = page.locator('a[href^="/ru/movie/"]')
    hrefs = cards.evaluate_all("els => els.map(e => e.getAttribute('href'))")
    texts = cards.all_inner_texts()

    movies = {}
    for href, text in zip(hrefs, texts):
        if not re.fullmatch(r"/ru/movie/\d+", href):
            continue
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        age = next((line for line in lines if re.fullmatch(r"\d{1,2}\+", line)), None)
        if age is None or len(lines) < 3:
            continue
        title = lines[lines.index(age) + 1]
        movies[href] = {
            "movie_id": href.split("/")[-1],
            "movie_title": title,
            "genre": lines[-1],
            "age_rating": age,
            "is_presale": "Предпродажа" in lines,
        }
    return list(movies.values())


def parse_session(text, href):
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if len(lines) > 2 and lines[2] == lines[1]:
        del lines[2]
    if len(lines) < 7:
        return None
    ticket = re.search(r"/tickets/(\d+)", href)
    cinema_id = re.search(r"cinemaId=(\d+)", href)
    return {
        "session_id": ticket.group(1) if ticket else None,
        "cinema_id": cinema_id.group(1) if cinema_id else None,
        "session_time": lines[0],
        "cinema": lines[1],
        "hall": lines[2],
        "tags": " ".join(lines[3:-4]),
        "price_adult": lines[-4],
        "price_child": lines[-3],
        "price_student": lines[-2],
        "price_vip": lines[-1],
    }


def scrape_movie(page, movie, city):
    url = f"{BASE_URL}/ru/movie/{movie['movie_id']}"
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_selector('button[role="tab"][id*="-trigger-20"]', timeout=15000)
    try:
        page.wait_for_selector('button[role="tab"][id*="-trigger-20"]:not([disabled])', timeout=10000)
    except PlaywrightTimeout:
        logger.info("%s | %s: no active dates", city, movie["movie_title"])
        return []
    page.wait_for_timeout(500)

    tabs = page.locator('button[role="tab"][id*="-trigger-20"]:not([disabled])')
    dates = [tab_id[-10:] for tab_id in tabs.evaluate_all("els => els.map(e => e.id)")]
    dates = dates[:DAYS_PER_MOVIE]

    records = []
    for date in dates:
        tab = page.locator(f'button[role="tab"][id$="-trigger-{date}"]')
        if tab.get_attribute("aria-selected") != "true":
            with page.expect_response(lambda r: "sessions.getSessions" in r.url, timeout=15000):
                tab.click()
        else:
            try:
                page.wait_for_selector('a[href*="/tickets/"]', timeout=8000)
            except PlaywrightTimeout:
                logger.info("%s | %s | %s: no sessions", city, movie["movie_title"], date)
        page.wait_for_timeout(800)

        rows = page.locator('a[href*="/tickets/"]')
        texts = rows.all_inner_texts()
        hrefs = rows.evaluate_all("els => els.map(e => e.getAttribute('href'))")

        for text, href in zip(texts, hrefs):
            session = parse_session(text, href)
            if session is None:
                continue
            session.update(movie)
            session["city"] = city
            session["session_date"] = date
            session["source_url"] = url
            session["scraped_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            records.append(session)

        logger.info("%s | %s | %s: %d sessions", city, movie["movie_title"], date, len(texts))
    return records


def run_scraper():
    all_records = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=HEADLESS)
        context = browser.new_context(user_agent=USER_AGENT, locale="ru-RU", viewport={"width": 1280, "height": 900})
        page = context.new_page()

        for city in CITIES:
            try:
                choose_city(page, city)
            except PlaywrightTimeout:
                RAW_PATH.parent.mkdir(exist_ok=True)
                page.screenshot(path=str(RAW_PATH.parent / "debug_page.png"), full_page=True)
                logger.error("Movie list did not load. Page title: %s, url: %s", page.title(), page.url)
                raise
            movies = get_movies(page)
            logger.info("%s: found %d movies", city, len(movies))

            for movie in movies:
                for attempt in range(1, MAX_RETRIES + 1):
                    try:
                        all_records.extend(scrape_movie(page, movie, city))
                        break
                    except Exception as error:
                        logger.warning("Movie %s, attempt %d failed: %s", movie["movie_id"], attempt, error)
                page.wait_for_timeout(1000)

        browser.close()

    if not all_records:
        raise RuntimeError("Scraper did not collect any sessions")

    df = pd.DataFrame(all_records)
    RAW_PATH.parent.mkdir(exist_ok=True)
    df.to_csv(RAW_PATH, index=False, encoding="utf-8")
    logger.info("Scraping finished: %d raw rows saved to %s", len(df), RAW_PATH)
    return len(df)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_scraper()
