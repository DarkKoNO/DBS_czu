from lib import *

AB = """WITH a AS (SELECT name_m, year FROM movie
           WHERE director IN ('Frič M.', 'Bínovec V.') AND year <= 1940),
     b AS (SELECT name_m, customer_n FROM reservation)
"""


def jfill(r):
    l = r.get("a_movie") is not None
    rr = r.get("b_movie") is not None
    if l and rr:
        return "g"
    if l:
        return "b"
    if rr:
        return "o"
    return None


def build():
    h1("6  Joining Tables (JOIN)")
    p("In a relational database, data about one thing is often spread over several tables. The table `copy` knows only the **name** of a movie, the director is stored in `movie`. To answer a question like \"Which directors have their movies reserved?\" we must **join** the tables.")
    callout("idea", None, "A join puts rows of two tables side by side. A row of the first table is connected with those rows of the second table that \"belong\" to it – usually where the foreign key equals the primary key (e.g. `reservation.name_m = movie.name_m`).")

    h2("6.1  Syntax of the FROM clause")
    code("""-- join by any condition
FROM table1 [INNER] JOIN table2 ON (condition)
-- join by columns with the same name
FROM table1 [INNER] JOIN table2 USING (column, ...)
-- join by ALL columns with the same name
FROM table1 NATURAL JOIN table2
-- outer joins (Section 6.9)
FROM table1 {LEFT | RIGHT | FULL} [OUTER] JOIN table2 ON (condition)
-- every row with every row
FROM table1 CROSS JOIN table2
-- old style (= CROSS JOIN, condition goes to WHERE)
FROM table1, table2""", title="FROM – how to specify the source")

    h2("6.2  Step 0: The Cartesian product (CROSS JOIN)")
    p("The simplest \"join\" connects **every row** of the first table with **every row** of the second table. This is called the **Cartesian product** (`CROSS JOIN`). If the first table has 3 rows and the second 6 rows, the result has 3 × 6 = 18 rows.")
    example("Combine Frič's movies with all reservations (every row with every row).",
            "SELECT m.name_m AS movie_name_m, m.director,\n       r.name_m AS reservation_name_m, r.customer_n\nFROM movie m CROSS JOIN reservation r\nWHERE m.director = 'Frič M.';",
            res_kw={"rowfill_fn": lambda r: "g" if r["movie_name_m"] == r["reservation_name_m"] else None})
    p("Most of these combinations make no sense (Kristián's director combined with a reservation of Rozina sebranec). Only the [g]green[/g] rows are useful – those where **the movie name is the same in both tables**. A join is exactly this: the Cartesian product + a condition that keeps only the matching rows.")

    h2("6.3  JOIN … ON")
    p("`JOIN … ON (condition)` connects only the rows that satisfy the condition. It is also called an **inner join** (`INNER JOIN` – the word INNER may be omitted).")
    example("Show reservations together with information about the movie.",
            "SELECT *\nFROM movie JOIN reservation\n     ON ({{g|movie.name_m = reservation.name_m}});",
            res_kw={"cellfill_fn": lambda r, c: None})
    p("The column `name_m` is there twice – once from each table. Now we can answer the question from the lecture:")
    example("Find directors whose movies are reserved.",
            "SELECT DISTINCT director\nFROM movie JOIN reservation\n     ON (movie.name_m = reservation.name_m);")
    p("`DISTINCT` is needed because a director may have more reserved movies (Frič M. has two reservations of Kristián and one of Eva).")

    h2("6.4  Other ways to write the same join")
    p("All four commands below return the same result:")
    code("""-- 1) JOIN ... ON
SELECT DISTINCT director\nFROM movie JOIN reservation ON (movie.name_m = reservation.name_m);

-- 2) JOIN ... USING – the joining columns have the same name in both tables
SELECT DISTINCT director\nFROM movie JOIN reservation USING (name_m);

-- 3) NATURAL JOIN – joins on ALL columns with the same name
SELECT DISTINCT director\nFROM movie NATURAL JOIN reservation;

-- 4) old style (SQL-86): a list of tables + the condition in WHERE
SELECT DISTINCT director\nFROM movie, reservation\nWHERE movie.name_m = reservation.name_m;""")
    bullets([
        "`USING (name_m)` – the column `name_m` appears in the result only **once**.",
        "`NATURAL JOIN` finds the same-named columns automatically. It is short, but **dangerous** (see below).",
        "The old style with a comma is still valid, but it is easy to forget the condition in WHERE – then you get a Cartesian product. The JOIN syntax keeps the join condition separate from the other conditions, so it is easier to read. In relational algebra this old style corresponds to `{movie × reservation}(movie.name_m = reservation.name_m)[director]`.",
    ])
    callout("warning", "NATURAL JOIN joins on every column with the same name",
            "Tables `customer` and `employee` both have columns `name` and `address`. `customer NATURAL JOIN employee` would join on **both** – it would look for customers who have the same name **and** the same address as an employee. Somebody adds a column `note` to both tables, and your old query suddenly returns something else. Prefer `USING` or `ON`.")

    h2("6.5  Qualifiers and table aliases")
    p("When both tables have a column with the same name, we must say which table we mean: `table.column`. This is called a **qualifier**. To save typing we give tables short names – **aliases**:")
    example("Show which cinema shows which movie, with the director (sorted by cinema).",
            "SELECT {{b|p}}.name_c, {{o|m}}.name_m, {{o|m}}.director\nFROM movie {{o|m}} JOIN performance {{b|p}} ON ({{o|m}}.name_m = {{b|p}}.name_m)\nORDER BY {{b|p}}.name_c, {{o|m}}.name_m;")
    bullets([
        "`movie m` – inside this query the table `movie` is called `m` (you can also write `movie AS m`).",
        "`m.*` means all columns of table m.",
        "Once you give a table an alias, use the alias everywhere in the query.",
    ])

    h2("6.6  Joining more than two tables")
    p("Joins can be chained. Each `JOIN` adds one more table.")
    example("For each rental show the customer's name and the name of the rented movie.",
            "SELECT c.name AS customer, cp.name_m AS movie, r.price\nFROM rental r\n     JOIN customer c  ON (r.customer_n = c.customer_n)\n     JOIN copy cp     ON (r.copy_n = cp.copy_n)\nORDER BY c.name;")
    callout("tip", None, "Follow the arrows of foreign keys: `rental.customer_n → customer`, `rental.copy_n → copy`. Every foreign key you follow is one `JOIN`.")

    h2("6.7  Joining a table with itself (self-join)")
    p("Sometimes we need to compare rows of **the same table**. Then the table appears in FROM twice, under two different aliases – as if we had two copies of it.")
    task("Select pairs of customers who have the same address (neighbours).")
    p("First attempt – join customer with customer on the address:")
    code("SELECT n1.name AS first, n2.name AS second, address\nFROM customer n1 JOIN customer n2 USING (address);")
    result("SELECT n1.name AS first, n2.name AS second, address FROM customer n1 JOIN customer n2 USING (address) ORDER BY address, n1.name, n2.name;",
           caption="Result (too many rows)",
           rowfill_fn=lambda r: "r" if r["first"] == r["second"] else "y")
    p("Every customer is a \"neighbour\" of himself ([r]red[/r]) and every pair appears twice in both orders ([y]yellow[/y]). The trick: keep only pairs where the first number is smaller than the second:")
    example("Select pairs of neighbours (correct).",
            "SELECT n1.name AS first, n2.name AS second, address\nFROM customer n1 JOIN customer n2 USING (address)\nWHERE {{g|n1.customer_n < n2.customer_n}};")

    h2("6.8  Join together with a condition")
    example("Find cinemas that show movies made in 1939 or 1940 whose director is neither Frič M. nor Bínovec V.",
            "SELECT p.name_c, m.name_m, m.director\nFROM movie m JOIN performance p ON (m.name_m = p.name_m)\nWHERE (m.year = 1939 OR m.year = 1940)\n  AND NOT (m.director = 'Frič M.' OR m.director = 'Bínovec V.');")
    p("The year condition could also be written in the `ON` part: `ON (m.name_m = p.name_m AND m.year IN (1939, 1940))`. For an inner join the result is the same, and a good optimizer creates the same ~execution plan~ for both. The first version is easier to read: **ON = how the tables are connected, WHERE = which rows we want**.")
    callout("warning", "Compare values exactly",
            "The director is stored as `'Frič M.'`, so `WHERE director = 'Frič'` finds nothing. Always check how the data is really written.")

    h2("6.9  Types of joins – all in one picture")
    p("So far we used the **inner join**: only rows that have a partner in the other table. Sometimes we also need the rows **without** a partner – for example \"all movies, also those nobody reserved\". This is what **outer joins** do. Missing values are filled with NULL.")
    p("To see the differences clearly, we take two small tables: **A** = movies by Frič M. and Bínovec V. made up to 1940, **B** = all reservations. (The `WITH` part creates these two small tables; `WITH` is explained in Chapter 14.)")
    cA = qtable(AB + "SELECT * FROM a ORDER BY name_m;", caption="Table A (movies)")
    cB = qtable(AB + "SELECT * FROM b ORDER BY name_m;", caption="Table B (reservations)")
    side_by_side(cA, cB)
    sel = "SELECT a.name_m AS a_movie, a.year, b.name_m AS b_movie, b.customer_n\n"
    p("Colours in the results: [g]green[/g] = the row has a partner in both tables, [b]blue[/b] = row only from A (B part is NULL), [o]orange[/o] = row only from B (A part is NULL).")
    for title, j, expl in [
        ("INNER JOIN – only rows with a partner", "a JOIN b ON (a.name_m = b.name_m)",
         "Movies without a reservation (Nevinná, …) and reservations of movies not in A (Noční motýl, Rozina sebranec) are missing."),
        ("LEFT OUTER JOIN – all rows from the left table A", "a LEFT JOIN b ON (a.name_m = b.name_m)",
         "Every movie from A is there. Movies without a reservation get NULL in the columns of B."),
        ("RIGHT OUTER JOIN – all rows from the right table B", "a RIGHT JOIN b ON (a.name_m = b.name_m)",
         "Every reservation is there. Reservations of movies that are not in A get NULL in the columns of A."),
        ("FULL OUTER JOIN – all rows from both tables", "a FULL JOIN b ON (a.name_m = b.name_m)",
         "LEFT + RIGHT together: everything from A and everything from B."),
        ("CROSS JOIN – every row with every row", "a CROSS JOIN b",
         None),
    ]:
        h3(title)
        sql = AB + sel + "FROM " + j + "\nORDER BY a.name_m, b.customer_n;"
        if "CROSS" in j:
            cols, rows = run(sql)
            p(f"No condition at all: 6 × 6 = **{len(rows)} rows**. We show only the SQL; the result would be too long. A CROSS JOIN is rarely what you want – usually it appears by mistake when the join condition is forgotten.")
            code(AB + sel + "FROM " + j + ";")
            continue
        code(AB + sel + "FROM {{y|" + j + "}};")
        result(sql, rowfill_fn=jfill)
        p(expl)
    table(["Join", "Rows from A without partner", "Rows from B without partner"], [
        ["INNER JOIN", "no", "no"], ["LEFT JOIN", "yes (B part = NULL)", "no"],
        ["RIGHT JOIN", "no", "yes (A part = NULL)"], ["FULL JOIN", "yes", "yes"],
    ], caption="Summary", cellfill={(1, 1): "b", (2, 2): "o", (3, 1): "b", (3, 2): "o"})
    callout("tip", None, ["`LEFT JOIN` is the same as `LEFT OUTER JOIN` – the word OUTER is optional.",
                          "`A RIGHT JOIN B` gives the same rows as `B LEFT JOIN A`. Most people use only LEFT JOIN and put the \"main\" table first."])
    callout("oracle", "Old Oracle syntax",
            "In old Oracle code you may see an outer join written with `(+)`: `WHERE a.name_m = b.name_m(+)`. It means LEFT JOIN. Do not use it in new code.")

    h2("6.10  Outer join vs. semi-join vs. anti-join")
    p("These three terms are often confused:")
    table(["Term", "Where", "What it does", "In SQL"], [
        ["outer join", "SQL", "a normal join + rows without a partner, missing columns filled with NULL", "LEFT / RIGHT / FULL JOIN"],
        ["semi-join", "relational algebra", "keeps rows of the first table that HAVE a partner in the second table; only the columns of the first table, no duplicates", "WHERE EXISTS (…) or WHERE … IN (…)"],
        ["anti-join", "relational algebra", "keeps rows of the first table that have NO partner in the second table", "WHERE NOT EXISTS (…) or LEFT JOIN … WHERE b.key IS NULL"],
    ], colw=[1500, 1700, 3900, 2600], caption="Three kinds of \"join\"")
    example("Anti-join: find movies that nobody reserved (with LEFT JOIN).",
            "SELECT m.name_m\nFROM movie m LEFT JOIN reservation r ON (m.name_m = r.name_m)\nWHERE {{g|r.name_m IS NULL}};")
    p("The LEFT JOIN keeps all movies; movies without a reservation have NULL in `r.name_m`, and exactly those are selected. Semi-joins and anti-joins written with `EXISTS` are in Chapter 11.")

    exercises(6, "Joining Tables", [
        ("For every copy show its number, the movie name and the director.",
         "SELECT c.copy_n, m.name_m, m.director\nFROM copy c JOIN movie m ON (c.name_m = m.name_m)\nORDER BY c.copy_n;"),
        ("Find the names of customers who have reserved the movie Kristián.",
         "SELECT c.name\nFROM customer c JOIN reservation r ON (c.customer_n = r.customer_n)\nWHERE r.name_m = 'Kristián';"),
        ("Find the addresses of cinemas that show some movie directed by Čáp F. (no duplicates).",
         "SELECT DISTINCT c.name_c, c.address\nFROM cinema c\n     JOIN performance p ON (c.name_c = p.name_c)\n     JOIN movie m       ON (p.name_m = m.name_m)\nWHERE m.director = 'Čáp F.';"),
        ("For every rental show the name of the employee who made it and the name of the customer.",
         "SELECT e.name AS employee, c.name AS customer, r.price\nFROM rental r\n     JOIN employee e ON (r.personal_n = e.personal_n)\n     JOIN customer c ON (r.customer_n = c.customer_n)\nORDER BY e.name;"),
        ("List all cinemas and the movies they show. Cinemas that show nothing must be in the result too.",
         "SELECT c.name_c, p.name_m, p.perf_date\nFROM cinema c LEFT JOIN performance p ON (c.name_c = p.name_c)\nORDER BY c.name_c, p.perf_date;"),
        ("Find pairs of movies made by the same director (each pair only once).",
         "SELECT m1.name_m AS movie1, m2.name_m AS movie2, m1.director\nFROM movie m1 JOIN movie m2 ON (m1.director = m2.director)\nWHERE m1.name_m < m2.name_m\nORDER BY m1.director, m1.name_m, m2.name_m;"),
    ])
