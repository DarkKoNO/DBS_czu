from lib import *

FRIC_TRACE = """SELECT c.name_c, m.name_m,
       CASE WHEN EXISTS (SELECT 1 FROM performance p
                         WHERE p.name_c = c.name_c AND p.name_m = m.name_m)
            THEN 'yes' ELSE 'NO' END AS shown
FROM cinema c CROSS JOIN movie m
WHERE m.director = 'Frič M.'
ORDER BY c.name_c, m.name_m;"""


def build():
    h1("11  Quantifiers: IN, ANY / ALL, EXISTS and \"For All\" Queries")
    p("This chapter is about questions with words like **some**, **any**, **all**, **none**, **only**. These are the most difficult SQL queries for beginners – but they follow a few simple patterns.")

    h2("11.1  IN and NOT IN – and the NULL trap")
    bullets([
        "`x IN (subquery)` is TRUE if x is equal to **at least one** value of the subquery.",
        "`x IN (empty set)` is **FALSE**.",
        "If x is not found and the subquery contains a NULL, the result is **UNKNOWN** (x might be equal to the unknown value).",
    ])
    callout("warning", "NOT IN with NULL returns nothing",
            "Find employees whose salary is different from all salaries of employees from Ostrava. In Ostrava works only Müller H., whose salary is NULL:")
    code("SELECT name, salary\nFROM employee\nWHERE salary NOT IN (SELECT salary FROM employee WHERE address LIKE 'Ostrava%');")
    result("SELECT name, salary FROM employee WHERE salary NOT IN (SELECT salary FROM employee WHERE address LIKE 'Ostrava%');",
           caption="Result – empty!")
    p("`32000 NOT IN (NULL)` means `NOT (32000 = NULL)` = `NOT UNKNOWN` = UNKNOWN – for every employee. One NULL in the subquery makes the whole `NOT IN` useless. **Safe solutions:** add `WHERE salary IS NOT NULL` to the subquery, or use `NOT EXISTS` (section 11.3), which does not have this problem.")

    h2("11.2  ANY (SOME) and ALL")
    p("A comparison operator can be combined with a subquery that returns more values:")
    table(["Expression", "Is TRUE when …", "Example"], [
        ["x > ANY (subquery)", "x is greater than **at least one** value", "greater than the smallest value"],
        ["x > ALL (subquery)", "x is greater than **every** value", "greater than the largest value"],
        ["x = ANY (subquery)", "x is equal to at least one value", "the same as IN"],
        ["x <> ALL (subquery)", "x is different from every value", "the same as NOT IN"],
    ], caption="ANY and ALL", colw=[2600, 4100, 3000])
    p("`SOME` is just another name for `ANY`. Any operator can be used: `=, <>, <, >, <=, >=`.")
    example("Find employees who have a higher salary than ALL employees from Prague.",
            "SELECT personal_n, name, salary\nFROM employee\nWHERE salary {{y|> ALL}} (SELECT E.salary\n                     FROM employee E\n                     WHERE E.address LIKE 'Praha%');",
            source="SELECT name, address, salary FROM employee ORDER BY personal_n;", src_caption="Source: employee (Prague salaries are blue)",
            src_kw={"rowfill_fn": lambda r: "b" if r["address"].startswith("Praha") else None})
    p("The Prague salaries are 32000 and 41000, so we need a salary greater than 41000. The same can be written with `MAX`:")
    code("SELECT personal_n, name, salary\nFROM employee\nWHERE salary > (SELECT MAX(E.salary)\n                FROM employee E\n                WHERE E.address LIKE 'Praha%');")
    callout("warning", "> ALL and > MAX are not always the same",
            ["If the subquery is **empty** (e.g. nobody lives in Plzeň): `salary > ALL (empty)` is **TRUE** for every employee (\"greater than all of nobody\" is true), but `MAX` of an empty set is NULL, so `salary > NULL` gives nothing.",
             "If the subquery contains a **NULL**, `> ALL` cannot be TRUE (the unknown value could be bigger), while `MAX` simply ignores NULL.",
             "Think about which behaviour you want."])

    h2("11.3  EXISTS and NOT EXISTS")
    p("`EXISTS (subquery)` asks just one thing: **does the subquery return at least one row?** It does not matter what is in the row. `NOT EXISTS` is the opposite – the subquery returns no row.")
    table(["Expression", "Result"], [
        ["EXISTS (at least one row)", "TRUE"],
        ["EXISTS (no rows)", "FALSE"],
        ["EXISTS (a row containing only NULL values)", "TRUE – the row exists"],
        ["NOT EXISTS (no rows)", "TRUE"],
    ], caption="EXISTS never returns UNKNOWN", rowfill=["g", "r", "g", "g"])
    example("Find the names of customers who have reserved some movie.",
            "SELECT name\nFROM customer C\nWHERE EXISTS (SELECT 1\n              FROM reservation R\n              WHERE R.customer_n = {{y|C.customer_n}});")
    p("Because the result of the subquery does not matter, people write `SELECT 1`, `SELECT 'X'` or `SELECT *` inside `EXISTS` – all mean the same. The subquery is almost always **correlated** (here `C.customer_n`). This is the **semi-join** from Chapter 6.")
    example("Find cinemas that show nothing (anti-join).",
            "SELECT name_c\nFROM cinema C\nWHERE {{y|NOT EXISTS}} (SELECT 'X'\n                  FROM performance P\n                  WHERE P.name_c = C.name_c);")

    h2("11.4  UNIQUE – \"at most one\"")
    p("Standard SQL also defines the predicate `UNIQUE (subquery)`: TRUE if the subquery returns no duplicate rows (an empty result is also unique). The lecture example – customers with **at most one** rental:")
    code("SELECT C.name, C.address\nFROM customer C\nWHERE UNIQUE (SELECT R.customer_n FROM rental R WHERE R.customer_n = C.customer_n);")
    callout("warning", "UNIQUE is not supported in PostgreSQL or Oracle",
            "The command above is standard SQL, but PostgreSQL and Oracle do not implement this predicate. Use counting instead:")
    example("Find customers who have at most one rental (PostgreSQL).",
            "SELECT C.name, C.address\nFROM customer C\nWHERE (SELECT COUNT(*) FROM rental R WHERE R.customer_n = C.customer_n) <= 1;")

    h2("11.5  Quantifiers in logic and in SQL")
    bullets([
        "**Existential quantifier** ∃x P(x) – \"there exists x such that P(x)\". In SQL: `EXISTS`.",
        "**Universal quantifier** ∀x P(x) – \"for all x, P(x) holds\". SQL has **no** direct FOR ALL. We use the rule: **∀x P(x)  ≡  ¬∃x ¬P(x)**.",
    ])
    callout("idea", None,
            "\"Every movie has a director.\"  =  \"There is **no** movie that does **not** have a director.\"",
            "\"All students passed.\"  =  \"There is **no** student who did **not** pass.\"",
            "So \"for all\" is written in SQL with **two negations**: `NOT EXISTS … NOT EXISTS`.")

    h2("11.6  \"For all\" queries step by step (double NOT EXISTS)")
    task("Find cinemas that show ALL movies directed by Frič M.")
    p("**Step 1 – rewrite the sentence with two negations.** \"Cinema C shows all Frič's movies\" = \"There is **no** Frič movie M that cinema C does **not** show.\"")
    p("**Step 2 – look at all combinations** (cinema, Frič's movie) and ask: is the movie shown in the cinema?")
    result(FRIC_TRACE, caption="Every cinema × every Frič movie",
           cellfill_fn=lambda r, c: ("g" if r["shown"] == "yes" else "r") if c == "shown" else None)
    p("A cinema qualifies if it has **no** red NO. Only **Mir** has all three yes. Lucerna does not show Cesta do hlubin študákovy duše; Aero and Světozor show none of them.")
    p("**Step 3 – translate the sentence into SQL**, part by part:")
    code("""SELECT C.name_c
FROM cinema C
WHERE NOT EXISTS (                                -- there is no ...
        SELECT 1
        FROM movie M
        WHERE M.director = 'Frič M.'               -- ... Frič movie M ...
          AND {{r|NOT EXISTS (}}                         -- ... that is NOT ...
                {{r|SELECT 1
                FROM performance P
                WHERE P.name_c = C.name_c          -- ... shown in cinema C
                  AND P.name_m = M.name_m)}}
      );""", title="Cinemas showing ALL movies by Frič M.")
    result("SELECT C.name_c FROM cinema C WHERE NOT EXISTS (SELECT 1 FROM movie M WHERE M.director = 'Frič M.' AND NOT EXISTS (SELECT 1 FROM performance P WHERE P.name_c = C.name_c AND P.name_m = M.name_m));")
    p("The [r]red[/r] inner part finds a \"NO\" from the table above. The outer `NOT EXISTS` says: \"there must be no such NO\". In relational algebra this operation is called **division** (performance[name_c, name_m] ÷ Frič's movies).")
    h3("Another way: counting")
    p("A cinema shows all Frič's movies if the number of **different** Frič movies it shows equals the number of **all** Frič movies:")
    code("SELECT P.name_c\nFROM performance P JOIN movie M ON (P.name_m = M.name_m)\nWHERE M.director = 'Frič M.'\nGROUP BY P.name_c\nHAVING COUNT(DISTINCT P.name_m) = (SELECT COUNT(*)\n                                   FROM movie\n                                   WHERE director = 'Frič M.');")
    result("SELECT P.name_c FROM performance P JOIN movie M ON (P.name_m = M.name_m) WHERE M.director = 'Frič M.' GROUP BY P.name_c HAVING COUNT(DISTINCT P.name_m) = (SELECT COUNT(*) FROM movie WHERE director = 'Frič M.');")
    callout("warning", "Empty divisor",
            "If the director had no movies at all, the double NOT EXISTS version returns **all** cinemas (\"there is no movie the cinema does not show\" is trivially true), while the counting version returns **none**. Logic says the first is correct, but think about what makes sense for your question.")

    h2("11.7  Patterns: some, none, only, all")
    p("Most questions with quantifiers follow one of these patterns. Example: customers and the movies they reserved.")
    table(["Question", "Pattern", "Customers in our data"], [
        ["reserved **some** Frič movie", "EXISTS (Frič movie reserved by C)", "Svobodová A., Procházka T."],
        ["reserved **no** Frič movie", "NOT EXISTS (Frič movie reserved by C)", "everybody else"],
        ["reserved **only** Frič movies", "EXISTS (a reservation) AND NOT EXISTS (non-Frič movie reserved by C)", "Svobodová A., Procházka T."],
        ["reserved **all** Frič movies", "NOT EXISTS (Frič movie NOT EXISTS (reserved by C))", "nobody"],
    ], colw=[2700, 4400, 2600], caption="Quantifier patterns")
    example("Find customers who reserved ONLY movies by Frič M. (and at least one movie).",
            "SELECT C.name\nFROM customer C\nWHERE EXISTS (SELECT 1 FROM reservation R          -- has some reservation\n              WHERE R.customer_n = C.customer_n)\n  AND NOT EXISTS (SELECT 1                          -- but none of another director\n                  FROM reservation R JOIN movie M ON (R.name_m = M.name_m)\n                  WHERE R.customer_n = C.customer_n\n                    AND M.director <> 'Frič M.');")
    callout("tip", "\"Only\" without the first EXISTS",
            "Without the `EXISTS` part, customers with **no** reservations would also be returned (they have no reservation of another director – trivially). Whether you want them depends on the question.")

    exercises(11, "Quantifiers", [
        ("Find movies that have at least one copy (use EXISTS).",
         "SELECT name_m\nFROM movie M\nWHERE EXISTS (SELECT 1 FROM copy C WHERE C.name_m = M.name_m);"),
        ("Find actors who do not play in any movie.",
         "SELECT A.name\nFROM actor A\nWHERE NOT EXISTS (SELECT 1 FROM movie_cast MC WHERE MC.actor_n = A.actor_n);"),
        ("Find employees who have a lower salary than at least one employee from Prague (use ANY).",
         "SELECT name, salary\nFROM employee\nWHERE salary < ANY (SELECT salary FROM employee WHERE address LIKE 'Praha%');"),
        ("Find cinemas that show ALL movies in which the actor Nový O. plays.",
         "SELECT C.name_c\nFROM cinema C\nWHERE NOT EXISTS (\n        SELECT 1\n        FROM movie_cast MC JOIN actor A ON (MC.actor_n = A.actor_n)\n        WHERE A.name = 'Nový O.'\n          AND NOT EXISTS (SELECT 1\n                          FROM performance P\n                          WHERE P.name_c = C.name_c\n                            AND P.name_m = MC.name_m));"),
        ("Find cinemas that show ONLY movies made in 1939 (and show at least one movie).",
         "SELECT C.name_c\nFROM cinema C\nWHERE EXISTS (SELECT 1 FROM performance P WHERE P.name_c = C.name_c)\n  AND NOT EXISTS (SELECT 1\n                  FROM performance P JOIN movie M ON (P.name_m = M.name_m)\n                  WHERE P.name_c = C.name_c AND M.year <> 1939);"),
    ])
