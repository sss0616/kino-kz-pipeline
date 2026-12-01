# Data dictionary

Source: https://kino.kz, movie pages `/ru/movie/<movie_id>`, cities Almaty and Astana.
One row of `sessions` = one movie session.

## Table movies

| Column | Type | Description | Example |
|---|---|---|---|
| movie_id | INTEGER, PK | movie id from the page link | 12398 |
| movie_title | TEXT | movie name as on the website | Күлпәш |
| genre | TEXT | all genres, lower case | боевик, приключения |
| main_genre | TEXT | first genre | боевик |
| age_rating | INTEGER | minimum age (16+ -> 16) | 16 |
| is_presale | INTEGER | 1 if the movie is in presale | 0 |

## Table cinemas

| Column | Type | Description | Example |
|---|---|---|---|
| cinema_id | INTEGER, PK | cinemaId from the session link | 149 |
| cinema | TEXT | cinema name | Kinopark 8 Moskva |
| city | TEXT | city in English | Almaty |

## Table sessions

| Column | Type | Description | Example |
|---|---|---|---|
| session_id | INTEGER, PK | ticket id from the session link | 7163255 |
| movie_id | INTEGER, FK | link to movies | 12398 |
| cinema_id | INTEGER, FK | link to cinemas | 11 |
| city | TEXT | Almaty or Astana | Almaty |
| hall | TEXT | hall name | Зал 5 |
| session_datetime | TEXT | date and time of the session | 2026-12-02 18:10:00 |
| weekday | TEXT | day of the week | Wednesday |
| session_hour | INTEGER | hour 0 - 23 | 18 |
| is_evening | INTEGER | 1 if the session starts at 18:00 or later | 1 |
| language | TEXT | kaz, rus, eng, other or unknown | kaz |
| format | TEXT | 2D, or other tags like 3D, IMAX | 2D |
| price_adult | INTEGER | adult ticket, tenge; NULL if no price | 1700 |
| price_child | INTEGER | child ticket, tenge; NULL if "–" | 800 |
| price_student | INTEGER | student ticket, tenge; NULL if "–" | 1300 |
| price_vip | INTEGER | VIP ticket, tenge; NULL if "–" | NULL |
| source_url | TEXT | page where the session was found | https://kino.kz/ru/movie/12398 |
| scraped_at | TEXT | time when the row was collected | 2026-12-05 09:00:12 |

## Table load_log

| Column | Type | Description |
|---|---|---|
| run_id | INTEGER, PK | number of the loading run |
| run_time | TEXT | time of the run |
| input_rows | INTEGER | rows in clean_sessions.csv |
| new_sessions | INTEGER | sessions that were not in the table before |
| total_sessions | INTEGER | sessions in the table after the run |

## Missing values

"–" on the website means that this ticket type is not sold for the session. We keep it as
NULL, we do not fill it with 0 or the mean, because a price of 0 would be wrong.
Rows without session id, time, date or cinema are removed. Rows with no price at all are removed.
