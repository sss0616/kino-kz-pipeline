from src.scraper import parse_session

HREF = "/ru/movie/12218/tickets/7164924?backUrl=%2Fmovie%2F12218&cinemaId=99&cityId=2"


def test_normal_row():
    text = "13:30\nKinopark 11 (Есентай) IMAX\nЗал 9\nРУС\n2 400 ₸\n1 500 ₸\n1 900 ₸\n–"
    row = parse_session(text, HREF)
    assert row["session_id"] == "7164924"
    assert row["cinema_id"] == "99"
    assert row["session_time"] == "13:30"
    assert row["hall"] == "Зал 9"
    assert row["tags"] == "РУС"
    assert row["price_adult"] == "2 400 ₸"
    assert row["price_vip"] == "–"


def test_cinema_name_twice():
    text = "13:30\nKinopark 11 (Есентай) IMAX\nKinopark 11 (Есентай) IMAX\nЗал 9\nРУС\n2 400 ₸\n1 500 ₸\n1 900 ₸\n–"
    row = parse_session(text, HREF)
    assert row["hall"] == "Зал 9"
    assert row["tags"] == "РУС"


def test_row_without_tags():
    text = "13:20\nKeruen Cinema (Talan Gallery)\nGold\n30 000 ₸\n–\n–\n–"
    row = parse_session(text, HREF)
    assert row["hall"] == "Gold"
    assert row["tags"] == ""
    assert row["price_adult"] == "30 000 ₸"


def test_short_row_is_skipped():
    assert parse_session("13:20\nCinema", HREF) is None
