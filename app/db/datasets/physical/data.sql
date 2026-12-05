-- Database "physical": 5000 generated titles (years 2001–2005, 4 genres) and 1–3 copies of each.

INSERT INTO ph_title (title_id, name, year_made, genre)
WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 5000)
SELECT i, 'Titul ' || i, 2001 + i % 5,
       CASE i % 4 WHEN 0 THEN 'drama' WHEN 1 THEN 'komedie' WHEN 2 THEN 'dokument' ELSE 'animovaný' END
FROM n;

INSERT INTO ph_copy (title_id, copy_id, acquired)
WITH RECURSIVE c(k) AS (SELECT 1 UNION ALL SELECT k + 1 FROM c WHERE k < 3)
SELECT t.title_id, c.k, '2024-01-01'
FROM ph_title t JOIN c ON c.k <= 1 + t.title_id % 3;
