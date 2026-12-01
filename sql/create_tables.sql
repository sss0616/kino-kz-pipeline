CREATE TABLE IF NOT EXISTS movies (
    movie_id     INTEGER PRIMARY KEY,
    movie_title  TEXT    NOT NULL,
    genre        TEXT,
    main_genre   TEXT,
    age_rating   INTEGER NOT NULL CHECK (age_rating BETWEEN 0 AND 21),
    is_presale   INTEGER NOT NULL CHECK (is_presale IN (0, 1))
);

CREATE TABLE IF NOT EXISTS cinemas (
    cinema_id  INTEGER PRIMARY KEY,
    cinema     TEXT NOT NULL,
    city       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id        INTEGER PRIMARY KEY,
    movie_id          INTEGER NOT NULL REFERENCES movies(movie_id),
    cinema_id         INTEGER NOT NULL REFERENCES cinemas(cinema_id),
    city              TEXT    NOT NULL,
    hall              TEXT,
    session_datetime  TEXT    NOT NULL,
    weekday           TEXT    NOT NULL,
    session_hour      INTEGER NOT NULL CHECK (session_hour BETWEEN 0 AND 23),
    is_evening        INTEGER NOT NULL CHECK (is_evening IN (0, 1)),
    language          TEXT    NOT NULL,
    format            TEXT    NOT NULL,
    price_adult       INTEGER CHECK (price_adult IS NULL OR price_adult > 0),
    price_child       INTEGER CHECK (price_child IS NULL OR price_child >= 0),
    price_student     INTEGER CHECK (price_student IS NULL OR price_student >= 0),
    price_vip         INTEGER CHECK (price_vip IS NULL OR price_vip >= 0),
    source_url        TEXT    NOT NULL,
    scraped_at        TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sessions_movie ON sessions(movie_id);
CREATE INDEX IF NOT EXISTS idx_sessions_cinema ON sessions(cinema_id);
CREATE INDEX IF NOT EXISTS idx_sessions_datetime ON sessions(session_datetime);

CREATE TABLE IF NOT EXISTS load_log (
    run_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    run_time       TEXT    NOT NULL,
    input_rows     INTEGER NOT NULL,
    new_sessions   INTEGER NOT NULL,
    total_sessions INTEGER NOT NULL
);
