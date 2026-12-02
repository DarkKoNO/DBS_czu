from lib import *


def build():
    h1("14  The WITH Clause (Common Table Expressions)")
    p("Long queries with subqueries inside subqueries are hard to read. `WITH` lets us give a **name** to a subquery and then use it like a table. Such a named subquery is called a **CTE** (Common Table Expression).")
    code("""WITH name1 AS (SELECT ...),
     name2 AS (SELECT ... FROM name1 ...)   -- may use the previous ones
SELECT ...
FROM name1 JOIN name2 ...;""", title="WITH – syntax")
    callout("idea", None, "WITH is like writing a long calculation on paper in several steps: \"first compute this and call it X, then compute Y from X, and the final answer from X and Y\". The named tables exist **only during this one query**.")

    h2("14.1  A simple example")
    example("What is the average number of copies per movie (only movies that have copies)?",
            "WITH copies_per_movie AS (\n    SELECT name_m, COUNT(*) AS cnt\n    FROM copy\n    GROUP BY name_m\n)\nSELECT ROUND(AVG(cnt), 2) AS avg_copies\nFROM copies_per_movie;")
    p("It is the same query as in Chapter 10.5, but the subquery has a name and stands at the beginning, so the query reads from top to bottom.")

    h2("14.2  A \"for all\" query in steps (division with EXCEPT)")
    task("Find cinemas that show all movies in which the actor Nový O. plays.")
    p("Idea: (1) make all pairs (cinema, movie of Nový O.) that **should** exist; (2) remove the pairs that **really** exist in the program; (3) what remains are the **missing** pairs – the cinemas in them do not show everything; (4) all cinemas minus those cinemas = the answer.")
    code("""WITH -- r1: cinemas that have a program
     r1 AS (SELECT DISTINCT name_c FROM performance),
     -- r2: movies of Nový O.
     r2 AS (SELECT mc.name_m
            FROM movie_cast mc JOIN actor a ON (mc.actor_n = a.actor_n)
            WHERE a.name = 'Nový O.'),
     -- r: all pairs (cinema, movie) that should exist
     r  AS (SELECT * FROM r1 CROSS JOIN r2),
     -- s: pairs that are missing in the program
     s  AS (SELECT * FROM r
            EXCEPT
            SELECT name_c, name_m FROM performance),
     -- t: cinemas with something missing
     t  AS (SELECT DISTINCT name_c FROM s)
SELECT name_c FROM r1
EXCEPT
SELECT name_c FROM t;""", title="Division with WITH and EXCEPT")
    base = """WITH r1 AS (SELECT DISTINCT name_c FROM performance),
     r2 AS (SELECT mc.name_m FROM movie_cast mc JOIN actor a ON (mc.actor_n = a.actor_n) WHERE a.name = 'Nový O.'),
     r  AS (SELECT * FROM r1 CROSS JOIN r2),
     s  AS (SELECT * FROM r EXCEPT SELECT name_c, name_m FROM performance),
     t  AS (SELECT DISTINCT name_c FROM s)
"""
    p("Let us look at the intermediate tables:")
    t_r1 = qtable(base + "SELECT * FROM r1 ORDER BY 1;", caption="r1 (cinemas)")
    t_r2 = qtable(base + "SELECT * FROM r2 ORDER BY 1;", caption="r2 (movies of Nový O.)")
    side_by_side(t_r1, t_r2)
    missing = run(base + "SELECT name_c, name_m FROM s;")[1]
    ms = {tuple(x) for x in missing}
    t_r = qtable(base + "SELECT * FROM r ORDER BY 1, 2;", caption="r = r1 × r2 (red = missing in the program → s)",
                 rowfill_fn=lambda r: "r" if (r["name_c"], r["name_m"]) in ms else "g")
    t_t = qtable(base + "SELECT * FROM t ORDER BY 1;", caption="t (cinemas in s)", rowfill_fn=lambda r: "r")
    side_by_side(t_r, t_t)
    result(base + "SELECT name_c FROM r1 EXCEPT SELECT name_c FROM t ORDER BY 1;", caption="Final result = r1 EXCEPT t")
    p("Mir and Lucerna show both movies of Nový O. (Kristián and Eva tropí hlouposti); Aero shows neither of them. The same steps written in relational algebra:")
    code("""R1 := performance[name_c]
R2 := (movie_cast * actor)(name = 'Nový O.')[name_m]
R  := R1 × R2
S  := R − performance[name_c, name_m]
T  := S[name_c]
U  := R1 − T""", title="Relational algebra (the same steps)")
    callout("tip", None, "Compare the three ways to write \"for all\": double NOT EXISTS (Chapter 11.6), counting with HAVING (Chapter 11.6) and EXCEPT with WITH (here). All are correct; use the one you understand best.")
    callout("oracle", None, ["Oracle supports `WITH` the same way.",
                             "In old Oracle code you may see `SELECT UNIQUE` – it is an old Oracle synonym for `SELECT DISTINCT`. Use `DISTINCT`."])
    p("`WITH RECURSIVE` (not part of this course) can even query hierarchies, e.g. an organisation chart of who is whose boss.")

    exercises(14, "WITH", [
        ("Using WITH, first compute the total price paid by each customer, then show the customers (name) who paid more than the average of these totals.",
         "WITH totals AS (\n    SELECT customer_n, SUM(price) AS total\n    FROM rental\n    GROUP BY customer_n\n)\nSELECT c.name, t.total\nFROM totals t JOIN customer c ON (t.customer_n = c.customer_n)\nWHERE t.total > (SELECT AVG(total) FROM totals);"),
    ])
