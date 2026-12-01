SELECT COUNT(*) AS sessions FROM sessions;

SELECT city, COUNT(*) AS sessions, COUNT(DISTINCT cinema_id) AS cinemas
FROM sessions
GROUP BY city;

SELECT m.movie_title, COUNT(*) AS sessions
FROM sessions s
JOIN movies m ON m.movie_id = s.movie_id
GROUP BY m.movie_title
ORDER BY sessions DESC
LIMIT 10;

SELECT c.cinema, c.city, ROUND(AVG(s.price_adult)) AS avg_adult_price, COUNT(*) AS sessions
FROM sessions s
JOIN cinemas c ON c.cinema_id = s.cinema_id
GROUP BY c.cinema_id
ORDER BY avg_adult_price DESC
LIMIT 10;

SELECT language, COUNT(*) AS sessions,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM sessions), 1) AS percent
FROM sessions
GROUP BY language
ORDER BY sessions DESC;

SELECT CASE WHEN is_evening = 1 THEN 'evening (18:00+)' ELSE 'day' END AS part_of_day,
       ROUND(AVG(price_adult)) AS avg_adult_price, COUNT(*) AS sessions
FROM sessions
GROUP BY is_evening;

SELECT * FROM load_log ORDER BY run_id DESC;
