from lib import *


def build():
    h1("8  Aggregate Functions")
    p("Until now, one row of the source gave one row of the result. **Aggregate functions** work differently: they take **many rows** and calculate **one value** from them – a count, a sum, an average, the smallest or the largest value.")
    callout("idea", None, "Aggregation = \"summarise a column\". Like the row at the bottom of an Excel table where you write =SUM(…) or =AVERAGE(…).")

    h2("8.1  The five basic aggregate functions")
    table(["Function", "Returns", "NULL values"], [
        ["COUNT(*)", "number of rows", "rows with NULL are counted too"],
        ["COUNT(column)", "number of values that are not NULL", "ignored"],
        ["COUNT(DISTINCT column)", "number of different values (not NULL)", "ignored"],
        ["SUM(column)", "sum", "ignored"],
        ["AVG(column)", "average (sum / number of non-NULL values)", "ignored"],
        ["MIN(column)", "smallest value", "ignored"],
        ["MAX(column)", "largest value", "ignored"],
    ], caption="Aggregate functions")
    p("General syntax: `function([ALL | DISTINCT] column_or_expression)`. `ALL` (default) uses all values, `DISTINCT` uses every different value only once.")
    callout("remember", "All aggregate functions ignore NULL – except COUNT(*)",
            "`COUNT(*)` counts **rows**, so it does not care what is in them. All other functions look at the **values** in one column and simply skip the NULLs.")

    h2("8.2  All functions on one column")
    example("Compute all aggregate functions on the rental prices.",
            "SELECT COUNT(*)              AS count_rows,\n       COUNT(price)          AS count_prices,\n       COUNT(DISTINCT price) AS count_different,\n       SUM(price)            AS total,\n       ROUND(AVG(price), 2)  AS average,\n       MIN(price)            AS cheapest,\n       MAX(price)            AS most_expensive\nFROM rental;",
            source="SELECT copy_n, customer_n, price FROM rental ORDER BY copy_n;", src_caption="Source: rental",
            src_kw={"cellfill_fn": lambda r, c: ("y" if r["price"] is None else ("b" if r["price"] == "80" else ("o" if r["price"] == "150" else None))) if c == "price" else None})
    bullets([
        "`COUNT(*)` = 7 – there are 7 rows.",
        "`COUNT(price)` = 6 – one price is NULL ([y]yellow[/y]) and is not counted.",
        "`COUNT(DISTINCT price)` = 4 – the different prices are 60, 80, 120 and 150 (80 and 150 appear twice – [b]blue[/b] and [o]orange[/o]).",
        "`AVG(price)` = 640 / 6 = 106.67 – the sum is divided by **6** (the number of known prices), not by 7.",
        "`ROUND(x, 2)` rounds to 2 decimal places.",
    ])

    h2("8.3  Counting rows")
    example("How many movies were made in the years 1938 – 1940?",
            "SELECT COUNT(*) AS number_of_movies_38_40\nFROM movie\nWHERE year BETWEEN 1938 AND 1940;")
    p("Remember the order: first `WHERE` selects the rows, then `COUNT` counts them.")
    example("How many different movies are reserved?",
            "SELECT COUNT({{y|DISTINCT}} name_m) AS reserved_movies\nFROM reservation;",
            source="SELECT name_m, customer_n FROM reservation ORDER BY name_m;", src_caption="Source: reservation",
            src_kw={"group_by": "name_m", "only_dups": True})
    p("There are 6 reservations, but Kristián is reserved twice ([b]blue[/b]). Without `DISTINCT` the result would be 6.")
    example("How many rentals cost less than 100 CZK?",
            "SELECT COUNT(*) AS cheap_rentals\nFROM rental\nWHERE price < 100;")

    h2("8.4  Average and NULL values")
    task("What is the average rental price?")
    code("SELECT AVG(price) FROM rental;               -- rentals without a price are ignored\nSELECT AVG(COALESCE(price, 0)) FROM rental;  -- a missing price counts as 0")
    result("SELECT ROUND(AVG(price), 2) AS avg_ignore_null, ROUND(AVG(COALESCE(price, 0)), 2) AS avg_null_as_0 FROM rental;")
    p("Which one is correct? It depends on what NULL **means** in your data. If NULL means \"we forgot to write the price\", the first result is better. If NULL means \"the rental was free\", the second one is right. SQL cannot know it – you must decide.")

    h2("8.5  Calculations with aggregates")
    example("What is the total salary of foreign employees in euros (1 EUR = 25 CZK)?",
            "SELECT SUM(salary) / 25 AS euro_salary\nFROM employee\nWHERE birth_number IS NULL;")
    p("`SUM(salary / 25)` gives the same result. `SUM(salary) / 25` divides only once (after summing), while `SUM(salary / 25)` divides every value – with many rows the first one is slightly cheaper and has fewer rounding steps.")

    h2("8.6  Aggregation of an empty set")
    p("What if no row passes the `WHERE` condition?")
    example("Count and sum the salaries of employees from Plzeň (there are none).",
            "SELECT COUNT(*) AS cnt, COUNT(salary) AS cnt_salary,\n       SUM(salary) AS total, AVG(salary) AS average, MAX(salary) AS maximum\nFROM employee\nWHERE address LIKE 'Plzeň%';",
            res_kw={"cellfill_fn": lambda r, c: "y"})
    callout("remember", "Empty set",
            ["`COUNT` of an empty set is **0**.",
             "`SUM`, `AVG`, `MIN`, `MAX` of an empty set are **NULL** (not 0!).",
             "If you need 0, write `COALESCE(SUM(salary), 0)`."])

    h2("8.7  You cannot mix aggregates with normal columns")
    task("Find the highest rental price and show the rentals with this price.")
    p("A natural first idea:")
    code("SELECT copy_n, MAX(price)\nFROM rental;")
    p("PostgreSQL answers with an error:")
    error_box("SELECT copy_n, MAX(price) FROM rental;")
    p("Why? `MAX(price)` produces **one** value for the whole table, but `copy_n` has **seven** different values. The database does not know which `copy_n` to put next to the maximum. The correct solution uses a **subquery** (Chapter 10):")
    code("SELECT *\nFROM rental\nWHERE price = (SELECT MAX(price) FROM rental);")
    result("SELECT * FROM rental WHERE price = (SELECT MAX(price) FROM rental);")

    exercises(8, "Aggregate Functions", [
        ("How many customers are there?", "SELECT COUNT(*) AS customers\nFROM customer;"),
        ("What is the lowest, the highest and the average salary of employees?",
         "SELECT MIN(salary) AS lowest,\n       MAX(salary) AS highest,\n       ROUND(AVG(salary), 2) AS average\nFROM employee;"),
        ("In how many different cinemas is something shown?",
         "SELECT COUNT(DISTINCT name_c) AS cinemas_with_program\nFROM performance;"),
        ("How many copies are not returned yet (no return date)?",
         "SELECT COUNT(*) AS not_returned\nFROM rental\nWHERE date_r IS NULL;"),
        ("What is the total income from rentals made by the employee Malý P.?",
         "SELECT SUM(r.price) AS income\nFROM rental r JOIN employee e ON (r.personal_n = e.personal_n)\nWHERE e.name = 'Malý P.';"),
        ("In which year was the oldest movie made, and in which year the newest one?",
         "SELECT MIN(year) AS oldest, MAX(year) AS newest\nFROM movie;"),
    ])
