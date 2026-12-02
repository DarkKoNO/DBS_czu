from lib import *


def build():
    h1("10  Subqueries")
    p("A **subquery** (nested query) is a `SELECT` written inside another SQL command, always in parentheses. The result of the inner query is used by the outer query – like using the result of one calculation in the next one.")
    p("A subquery can be used:")
    bullets([
        "in **WHERE** (and HAVING) – to compare with its result: `WHERE price = (SELECT MAX(price) …)`,",
        "in **SELECT** – to compute a value for each row,",
        "in **FROM** – as a temporary table.",
    ])
    p("We distinguish two kinds:")
    table(["Kind", "Description", "How many times it runs"], [
        ["non-correlated", "the inner query does not use anything from the outer query – it can run on its own", "once"],
        ["correlated", "the inner query uses a column of the outer query (e.g. `C.name_c`)", "(logically) once for every row of the outer query"],
    ], colw=[1800, 5200, 2700], caption="Two kinds of subqueries")

    h2("10.1  Non-correlated subquery returning one value")
    task("Find movies that have the same director as the movie Kristián.")
    p("We do not know who directed Kristián, so we let the database find it out in the inner query:")
    code("SELECT name_m, director\nFROM movie\nWHERE director = {{y|(SELECT director\n                  FROM movie\n                  WHERE name_m = 'Kristián')}};")
    p("**Step 1** – the inner query runs first and returns one value:")
    result("SELECT director FROM movie WHERE name_m = 'Kristián';", caption="Result of the inner query",
           cellfill_fn=lambda r, c: "y")
    p("**Step 2** – the outer query runs as if we had written `WHERE director = 'Frič M.'`:")
    result("SELECT name_m, director FROM movie WHERE director = (SELECT director FROM movie WHERE name_m = 'Kristián');")
    p("Kristián itself is in the result too. If we do not want it, we add `AND name_m <> 'Kristián'`.")
    callout("warning", "\"=\" needs exactly one value",
            ["The operator `=` (and `<`, `>`, …) expects **one** value on each side. Here it is safe, because `name_m` is the primary key of `movie` – there can be only one movie called Kristián.",
             "If the inner query returned more rows, PostgreSQL would stop with the error ~more than one row returned by a subquery used as an expression~.",
             "If you are not sure that the subquery returns only one value, use `IN` instead of `=`.",
             "If the inner query returns no row, its value is NULL – and the comparison is UNKNOWN, so the result is empty."])
    example("Find the highest rental price and list the rentals with this price.",
            "SELECT *\nFROM rental\nWHERE price = {{y|(SELECT MAX(price) FROM rental)}};",
            source="SELECT * FROM rental ORDER BY copy_n;", src_caption="Source: rental (MAX(price) = 150)",
            src_kw=keep_drop(lambda r: r["price"] == "150"))
    p("An aggregate function without GROUP BY always returns exactly one value, so `=` is safe here. This is the correct solution of the task that failed in Chapter 8.7.")

    h2("10.2  Subquery with IN – a list of values")
    p("When the inner query returns a **column of values** (more rows), we use `IN`: \"is the value one of these?\"")
    example("Find the addresses of cinemas that show the movie Kristián.",
            "SELECT name_c, address\nFROM cinema\nWHERE name_c IN (SELECT name_c\n                 FROM performance\n                 WHERE name_m = 'Kristián');")
    p("The inner query returns `Mir, Mir, Lucerna` (Mir shows Kristián twice). Duplicates do not matter for `IN`. Subqueries can be nested more times:")
    task("Find the names of customers who have a reservation for a movie directed by Frič M.")
    code("SELECT name\nFROM customer\nWHERE customer_n IN ({{b|SELECT customer_n}}\n                     {{b|FROM reservation}}\n                     {{b|WHERE name_m IN}} ({{o|SELECT name_m}}\n                                      {{o|FROM movie}}\n                                      {{o|WHERE director = 'Frič M.'}}));")
    p("Read it from the inside out:")
    r1 = qtable("SELECT name_m FROM movie WHERE director = 'Frič M.';", caption="1. Frič's movies", rowfill_fn=lambda r: "o")
    r2 = qtable("SELECT customer_n FROM reservation WHERE name_m IN (SELECT name_m FROM movie WHERE director = 'Frič M.');", caption="2. Who reserved them", rowfill_fn=lambda r: "b")
    r3 = qtable("SELECT name FROM customer WHERE customer_n IN (SELECT customer_n FROM reservation WHERE name_m IN (SELECT name_m FROM movie WHERE director = 'Frič M.'));", caption="3. Their names")
    side_by_side(r1, r2, r3)
    p("The same result can be obtained with joins. Choose the version that is easier for you to read – a good optimizer handles both well.")
    code("SELECT DISTINCT c.name\nFROM customer c\n     JOIN reservation r ON (c.customer_n = r.customer_n)\n     JOIN movie m       ON (r.name_m = m.name_m)\nWHERE m.director = 'Frič M.';")

    h2("10.3  Correlated subquery")
    p("In a correlated subquery, the inner query **refers to a column of the outer query**. Imagine that the database takes the outer rows one by one, and for each row runs the inner query again with the current values.")
    example("Find the names and addresses of cinemas that show at least 4 different movies.",
            "SELECT C.name_c, C.address\nFROM cinema {{y|C}}\nWHERE (SELECT COUNT(DISTINCT name_m)\n       FROM performance P\n       WHERE P.name_c = {{y|C.name_c}}) >= 4;")
    p("`C.name_c` inside the subquery is the cinema the outer query is just looking at. What happens:")
    result("SELECT C.name_c, (SELECT COUNT(DISTINCT name_m) FROM performance P WHERE P.name_c = C.name_c) AS subquery_returns FROM cinema C ORDER BY C.name_c;",
           caption="For each outer row, the subquery returns …", rowfill_fn=lambda r: "g" if int(r["subquery_returns"]) >= 4 else "r",
           strike_fn=lambda r: int(r["subquery_returns"]) < 4)
    callout("warning", "COUNT(name_m) vs. COUNT(DISTINCT name_m)",
            "Mir shows Kristián on two days, so it has 5 performances but only 4 different movies. `COUNT(name_m)` would count performances, not movies. Always ask yourself: \"What exactly am I counting?\"")
    p("Correlated subqueries are usually more demanding for the database than non-correlated ones (the inner query is evaluated many times). The same task can often be written with `GROUP BY` and `HAVING`:")
    code("SELECT C.name_c, C.address\nFROM cinema C JOIN performance P ON (C.name_c = P.name_c)\nGROUP BY C.name_c, C.address\nHAVING COUNT(DISTINCT P.name_m) >= 4;")
    example("Find cinemas that show at least as many different movies as the cinema Mir (Mir itself not included).",
            "SELECT C.name_c, C.address\nFROM cinema C\nWHERE C.name_c <> 'Mir'\n  AND (SELECT COUNT(DISTINCT P1.name_m)\n       FROM performance P1\n       WHERE P1.name_c = C.name_c)        -- correlated: this cinema\n      >=\n      (SELECT COUNT(DISTINCT P2.name_m)\n       FROM performance P2\n       WHERE P2.name_c = 'Mir');           -- non-correlated: Mir");

    h2("10.4  Subquery in the SELECT clause")
    p("A subquery in `SELECT` computes one extra value for every row of the result. It must return exactly one value (one row, one column).")
    example("List all movies and for each one show the number of its copies.",
            "SELECT M.name_m,\n       {{b|(SELECT COUNT(copy_n)\n        FROM copy C\n        WHERE C.name_m = M.name_m)}} AS copies_number\nFROM movie M\nORDER BY M.name_m;",
            res_kw={"rowfill_fn": lambda r: "y" if r["copies_number"] == "0" else None})
    p("Movies without copies have 0 – `COUNT` of an empty set is 0. It is the same result as the LEFT JOIN + GROUP BY solution in Chapter 9.6.")

    h2("10.5  Subquery in the FROM clause")
    p("The result of a query is a table, so it can be used in `FROM` like any other table. It must have an alias.")
    example("What is the average number of copies of a movie (counting only movies that have at least one copy)?",
            "SELECT ROUND(AVG(cnt), 2) AS avg_copies\nFROM (SELECT name_m, COUNT(*) AS cnt\n      FROM copy\n      GROUP BY name_m) {{y|AS t}};")
    p("The inner query creates a small table `t` (movie, number of copies); the outer query computes the average of the column `cnt`. Such queries are often easier to read with `WITH` – Chapter 14.")

    h2("10.6  Subqueries and the empty set")
    task("Find customers who spent less than 130 CZK on rentals in total. Customers who rented nothing (spent 0) should be included too.")
    p("A first attempt:")
    code("SELECT C.customer_n, C.name\nFROM customer C\nWHERE (SELECT SUM(R.price)\n       FROM rental R\n       WHERE R.customer_n = C.customer_n) < 130;")
    result("SELECT C.customer_n, C.name FROM customer C WHERE (SELECT SUM(R.price) FROM rental R WHERE R.customer_n = C.customer_n) < 130 ORDER BY 1;",
           caption="Result – Kučera R. is missing")
    p("Kučera R. (106) rented nothing. The subquery for him sums an empty set, which gives **NULL**, and `NULL < 130` is UNKNOWN. The fix: turn NULL into 0 with `COALESCE`:")
    code("SELECT C.customer_n, C.name\nFROM customer C\nWHERE {{y|COALESCE(}}(SELECT SUM(R.price)\n                 FROM rental R\n                 WHERE R.customer_n = C.customer_n){{y|, 0)}} < 130;")
    result("SELECT C.customer_n, C.name FROM customer C WHERE COALESCE((SELECT SUM(R.price) FROM rental R WHERE R.customer_n = C.customer_n), 0) < 130 ORDER BY 1;",
           rowfill_fn=lambda r: "y" if r["customer_n"] == "106" else None)

    exercises(10, "Subqueries", [
        ("Find movies made in the same year as the movie Noční motýl.",
         "SELECT name_m, year\nFROM movie\nWHERE year = (SELECT year FROM movie WHERE name_m = 'Noční motýl');"),
        ("Find employees who earn more than the average salary.",
         "SELECT name, salary\nFROM employee\nWHERE salary > (SELECT AVG(salary) FROM employee);"),
        ("Find the names of customers who have rented a copy of the movie Eva tropí hlouposti (use IN).",
         "SELECT name\nFROM customer\nWHERE customer_n IN (SELECT r.customer_n\n                     FROM rental r JOIN copy c ON (r.copy_n = c.copy_n)\n                     WHERE c.name_m = 'Eva tropí hlouposti');"),
        ("For every cinema show its name and the number of its performances (also 0) – use a subquery in SELECT.",
         "SELECT c.name_c,\n       (SELECT COUNT(*) FROM performance p WHERE p.name_c = c.name_c) AS performances\nFROM cinema c\nORDER BY c.name_c;"),
        ("Find the newest movie (or movies) – the movie with the largest year.",
         "SELECT name_m, year\nFROM movie\nWHERE year = (SELECT MAX(year) FROM movie);"),
    ])
