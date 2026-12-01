import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.cleaner import run_cleaner
from src.loader import run_loader
from src.scraper import run_scraper

logger = logging.getLogger(__name__)


def scrape_task():
    rows = run_scraper()
    logger.info("SCRAPE DONE: %d raw rows", rows)
    return rows


def clean_task(ti):
    raw_rows = ti.xcom_pull(task_ids="scrape_kino_kz")
    clean_rows = run_cleaner()
    logger.info("CLEAN DONE: %d raw rows -> %d clean rows", raw_rows, clean_rows)
    if clean_rows < 200:
        raise ValueError(f"Only {clean_rows} clean rows, need at least 200")
    return clean_rows


def load_task(ti):
    clean_rows = ti.xcom_pull(task_ids="clean_data")
    total = run_loader()
    logger.info("LOAD DONE: %d clean rows loaded, %d sessions in SQLite", clean_rows, total)
    return total


default_args = {
    "owner": "kino_kz_team",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="kino_kz_pipeline",
    description="kino.kz sessions: scrape -> clean -> load to SQLite",
    default_args=default_args,
    start_date=datetime(2026, 12, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    tags=["final_project", "kino_kz"],
) as dag:
    scrape = PythonOperator(
        task_id="scrape_kino_kz",
        python_callable=scrape_task,
        execution_timeout=timedelta(minutes=60),
    )
    clean = PythonOperator(task_id="clean_data", python_callable=clean_task)
    load = PythonOperator(task_id="load_to_sqlite", python_callable=load_task)

    scrape >> clean >> load
