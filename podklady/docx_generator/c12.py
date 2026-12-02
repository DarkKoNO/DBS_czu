from lib import *


def build():
    h1("12  Useful Expressions: CASE, COALESCE, Row Values")

    h2("12.1  CASE – \"if … then … else\" inside a query")
    p("`CASE` chooses a value according to a condition – like IF in Excel or in programming. It has two forms.")
    code("""CASE
    WHEN condition1 THEN value1
    WHEN condition2 THEN value2
    ...
    [ELSE valueN]
END""", title="Searched CASE (general form)")
    code("""CASE expression
    WHEN value1 THEN result1
    WHEN value2 THEN result2
    ...
    [ELSE resultN]
END""", title="Simple CASE (compares one expression with values)")
    bullets([
        "The conditions are checked **from top to bottom**; the first one that is TRUE wins.",
        "If no condition is TRUE and there is no `ELSE`, the result is **NULL**.",
        "`CASE` is an expression – it can be used in SELECT, WHERE, ORDER BY, GROUP BY, inside aggregate functions …",
    ])
    example("Complete the list of rentals with the category cheap / expensive.",
            "SELECT copy_n, price,\n       CASE\n         WHEN price < 100  THEN {{g|'cheap'}}\n         WHEN price >= 100 THEN {{o|'expensive'}}\n         ELSE                   {{gr|'unknown'}}\n       END AS category\nFROM rental\nORDER BY copy_n;",
            res_kw={"cellfill_fn": lambda r, c: {"cheap": "g", "expensive": "o", "unknown": "gr"}[r["category"]] if c == "category" else None})
    callout("warning", "Do not forget ELSE",
            "Without `ELSE 'unknown'` the rental with a NULL price would get NULL as its category. Also check that the conditions cover all values: `price < 10` and `price > 100` would leave all prices between 10 and 100 without a category.")
    example("Is the movie Rozina sebranec shown anywhere? Answer with a sentence.",
            "SELECT 'Movie Rozina sebranec is ' ||\n       CASE COUNT(*)\n         WHEN 0 THEN 'not '\n         ELSE ''\n       END || 'shown.' AS answer\nFROM performance\nWHERE name_m = 'Rozina sebranec';")
    p("Watch the spaces in the texts: `'not '` must end with a space, otherwise the result would be ~notshown~.")
    example("CASE inside an aggregate: count cheap and expensive rentals in one query.",
            "SELECT COUNT(CASE WHEN price < 100 THEN 1 END)  AS cheap,\n       COUNT(CASE WHEN price >= 100 THEN 1 END) AS expensive\nFROM rental;")
    p("`CASE` without ELSE returns NULL for the other rows, and `COUNT` ignores NULLs – so each COUNT counts only \"its\" rows.")

    h2("12.2  COALESCE")
    p("We already know `COALESCE(v1, v2, …, vn)` from Chapter 5: it returns the first value that is not NULL. It is just a short way of writing this CASE:")
    code("CASE\n  WHEN v1 IS NOT NULL THEN v1\n  WHEN v2 IS NOT NULL THEN v2\n  ...\n  WHEN vn IS NOT NULL THEN vn\n  ELSE NULL\nEND")
    example("Some employees do not have a salary. List all employees; instead of NULL show 0.",
            "SELECT personal_n, name,\n       COALESCE(salary, 0) AS month_salary\nFROM employee;",
            res_kw={"cellfill_fn": lambda r, c: "y" if r["name"] == "Müller H." and c == "month_salary" else None})
    example("Show a contact for each employee: the birth number, and if it is missing, the text 'foreigner'.",
            "SELECT name, COALESCE(birth_number, 'foreigner') AS id_or_note\nFROM employee;")
    callout("oracle", None, "Oracle also has `NVL(a, b)` – the same as `COALESCE(a, b)` with two arguments. `COALESCE` works everywhere, so prefer it.")
    p("A related function: `NULLIF(a, b)` returns NULL if a = b, otherwise a. Typical use – avoid division by zero: `total / NULLIF(count, 0)`.")

    h2("12.3  Converting data types: CAST")
    p("Sometimes a value must be converted to another type. Many conversions happen automatically (~implicitly~), others must be written ~explicitly~ with `CAST`:")
    example("Convert text to a date and a number to text.",
            "SELECT CAST('2026-12-24' AS DATE)  AS christmas,\n       CAST(1939 AS VARCHAR(4))     AS year_text,\n       '2026-12-24'::date + 7       AS week_later;   -- :: is PostgreSQL shorthand")

    h2("12.4  Row value expressions")
    p("SQL can compare several values at once, written in parentheses as a \"row\":")
    table(["Row expression", "Means the same as"], [
        ["(a, b) = (x, y)", "a = x AND b = y"],
        ["(a, b) <> (x, y)", "a <> x OR b <> y"],
        ["(a, b) > (x, y)", "a > x OR (a = x AND b > y)   – like sorting in a dictionary"],
    ], caption="Comparing rows", colw=[3000, 6700])
    example("Find movies that come after the movie Madla zpívá Evropě when sorted by year and name.",
            "SELECT year, name_m\nFROM movie\nWHERE (year, name_m) > (1940, 'Madla zpívá Evropě')\nORDER BY year, name_m;")
    example("Row values with IN: find performances of the pairs (Mir, Kristián) and (Aero, Noční motýl).",
            "SELECT *\nFROM performance\nWHERE (name_c, name_m) IN (('Mir', 'Kristián'), ('Aero', 'Noční motýl'));")

    exercises(12, "Useful Expressions", [
        ("For every movie show its name and the text 'old' if it was made before 1940, otherwise 'new'.",
         "SELECT name_m, year,\n       CASE WHEN year < 1940 THEN 'old' ELSE 'new' END AS age\nFROM movie\nORDER BY year;"),
        ("For every rental show the copy number and the state: 'returned' if the return date is known, otherwise 'still out'.",
         "SELECT copy_n, date_r,\n       CASE WHEN date_r IS NULL THEN 'still out' ELSE 'returned' END AS state\nFROM rental\nORDER BY copy_n;"),
        ("Count how many employees are Czech (they have a birth number) and how many are foreigners – in one row.",
         "SELECT COUNT(birth_number) AS czech,\n       COUNT(CASE WHEN birth_number IS NULL THEN 1 END) AS foreign_employees\nFROM employee;"),
    ])
