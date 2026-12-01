import pytest

pytest.importorskip("airflow")


def test_dag_structure():
    from airflow_dag import dag
    assert dag.dag_id == "kino_kz_pipeline"
    assert [t.task_id for t in dag.topological_sort()] == ["scrape_kino_kz", "clean_data", "load_to_sqlite"]
    assert dag.default_args["retries"] == 2
