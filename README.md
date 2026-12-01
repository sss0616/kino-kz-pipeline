# kino.kz Sessions Pipeline (Final Project)

Course: Data Collection and Preparation
Topic: Movie Sessions in Kazakhstan Cinemas: from kino.kz to SQLite with Apache Airflow

Team: Orynbayeva Symbat, Narbay Yersaiyn, Aman Yenglik, Zhaparov Bekzat

## 1. Website description

[kino.kz](https://kino.kz) is a Kazakh website where people look at the movie schedule and buy
cinema tickets. For every movie it shows all sessions in the selected city: time, cinema,
hall, language and ticket prices (adult, child, student, VIP).

The website is dynamic. The session list is not in the HTML source of the page. When the
page opens or when a user clicks another date, JavaScript sends a request to
`/api/trpc/sessions.getSessions` and then draws the sessions on the page. The city is chosen
in a pop-up window. Because of this, `requests` + BeautifulSoup gets an empty page, so we use
Playwright, which opens a real browser.

One record in our dataset = one movie session.

## 2. Pipeline

```
kino.kz  ->  scraper.py (Playwright)  ->  data/raw_sessions.csv
         ->  cleaner.py (pandas, Pandera)  ->  data/clean_sessions.csv
         ->  loader.py (sqlite3)  ->  data/output.db
Airflow DAG "kino_kz_pipeline" runs these 3 steps once a day (@daily)
```

## 3. Project structure

```
README.md
requirements.txt
airflow_dag.py             Airflow DAG: scrape -> clean -> load
main.py                    runs the 3 steps without Airflow
pytest.ini                 test settings
.airflowignore             folders Airflow should not scan
src/scraper.py             Playwright scraper
src/cleaner.py             cleaning and Pandera validation
src/loader.py              loading into SQLite
src/analysis.py            SQL analysis and charts
tests/                     pytest tests for every module
sql/create_tables.sql      table schema
sql/queries.sql            queries for results
data/raw_sessions.csv      raw data from the website
data/clean_sessions.csv    cleaned data
data/output.db             SQLite database
docs/data_dictionary.md    description of all columns
docs/diagrams/             architecture and ER diagram
docs/screenshots/          Airflow and SQLite screenshots
figures/                   charts from src/analysis.py
report/                    project report
slides/                    presentation
```

## 4. Installation

Python 3.10 - 3.13 is needed.

```bash
git clone https://github.com/sss0616/kino-kz-pipeline.git
cd kino-kz-pipeline
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

## 5. How to run scraping

Each step can be run alone from the project folder:

```bash
python -m src.scraper      # creates data/raw_sessions.csv
python -m src.cleaner      # creates data/clean_sessions.csv
python -m src.loader       # creates or updates data/output.db
```

Or all three steps with one command (without Airflow):

```bash
python main.py                 # scrape, clean, load
python main.py --skip-scrape   # clean and load the existing raw file
```

Settings are at the top of `src/scraper.py`:

| Setting | Value | Meaning |
|---|---|---|
| `CITIES` | Алматы, Астана | cities to collect |
| `DAYS_PER_MOVIE` | 2 | how many dates to open for each movie |
| `MAX_RETRIES` | 2 | tries for one movie if the page fails |
| `HEADLESS` | True | set False to watch the browser |

Scraping takes about 10 - 15 minutes.

## 6. How to run Airflow

Airflow runs on macOS, Linux or Windows WSL. Open a terminal in the project folder with
the venv activated:

```bash
export AIRFLOW_HOME=$(pwd)/airflow_home
export AIRFLOW__CORE__DAGS_FOLDER=$(pwd)
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES     # only on macOS
airflow standalone
```

1. Open http://localhost:8080
2. Login: `admin`, password is in `airflow_home/simple_auth_manager_passwords.json.generated`
3. Find the DAG `kino_kz_pipeline`, turn it on and press Trigger
4. Open Graph view: all 3 tasks must become green (success)
5. Click every task and open Logs

Run without the web interface (good for a quick check):

```bash
airflow dags test kino_kz_pipeline
```

DAG settings:

| Setting | Value |
|---|---|
| dag_id | kino_kz_pipeline |
| schedule | @daily (once in 24 hours) |
| tasks | scrape_kino_kz -> clean_data -> load_to_sqlite |
| retries | 2, retry_delay 5 minutes |
| catchup | False |
| check | clean_data fails if there are less than 200 clean rows |

## 7. Expected output

- `data/raw_sessions.csv` - about 2500 raw sessions (our run on 1 Dec 2026: 2488)
- `data/clean_sessions.csv` - cleaned sessions (our run: 2488 rows)
- `data/output.db` with tables `movies`, `cinemas`, `sessions`, `load_log`
- Airflow logs with lines like:

```
SCRAPE DONE: <N> raw rows
CLEAN DONE: <N> raw rows -> <M> clean rows
Pandera validation passed
LOAD DONE: <M> clean rows loaded, <K> sessions in SQLite
```

If the DAG runs again on the next day, old sessions stay and new sessions are added.
A session with the same `session_id` is updated, not duplicated.

Check the database:

```bash
sqlite3 data/output.db "SELECT COUNT(*) FROM sessions;"
sqlite3 data/output.db < sql/queries.sql
```

or open `data/output.db` in DB Browser for SQLite.

## 8. Tests and analysis

```bash
pytest                      # 9 tests: parser, cleaner, loader, DAG structure
python -m src.analysis      # statistics in the console + 4 charts in figures/
```

## 9. Database schema

`sql/create_tables.sql` creates 4 tables:

| Table | Key | Content |
|---|---|---|
| movies | movie_id | title, genre, age rating, presale flag |
| cinemas | cinema_id | cinema name and city |
| sessions | session_id | one session: date and time, hall, language, format, 4 prices |
| load_log | run_id | one row for every loading run |

`sessions.movie_id` and `sessions.cinema_id` are foreign keys to `movies` and `cinemas`.
All columns are described in `docs/data_dictionary.md`.

## 10. Team

| Part | Member | Files |
|---|---|---|
| 1. Scraping | Orynbayeva Symbat | src/scraper.py, tests/test_scraper.py |
| 2. Cleaning | Zhaparov Bekzat | src/cleaner.py, docs/data_dictionary.md, tests/test_cleaner.py |
| 3. Storage and analysis | Aman Yenglik | sql/, src/loader.py, src/analysis.py, tests/test_loader.py |
| 4. Automation | Narbay Yersaiyn | airflow_dag.py, main.py, README.md, tests/test_dag.py |

## 11. Ethics

We only collect public schedule information, we do not log in and do not buy tickets.
The scraper waits between pages and runs once a day, so it does not load the website.
