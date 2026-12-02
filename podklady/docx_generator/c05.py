from lib import *


def build():
    h1("5  NULL – The Missing Value")
    p("Sometimes we do not know a value: an employee has no salary entered yet, a rental has no return date, a foreign employee has no Czech birth number. In SQL such an empty cell contains the special marker **NULL**.")
    callout("remember", "NULL is not zero and not an empty text",
            ["NULL means **unknown**, **missing** or **not applicable**.",
             "`NULL` ≠ `0`, `NULL` ≠ `''` (empty text), `NULL` ≠ `' '` (a space).",
             "Every data type can contain NULL (unless the column is declared `NOT NULL`)."])

    h2("5.1  Three-valued logic: TRUE, FALSE, UNKNOWN")
    p("What is the result of `salary > 30000` when salary is NULL? We do not know the salary, so we cannot say yes or no. The answer is **UNKNOWN** (in SQL it is also written as NULL). So SQL has three logical values instead of two:")
    cols = ["A", "B", "A AND B", "A OR B", "NOT A"]
    vals = ["TRUE", "FALSE", "NULL"]
    def AND(a, b):
        if a == "FALSE" or b == "FALSE": return "FALSE"
        if a == "TRUE" and b == "TRUE": return "TRUE"
        return "NULL"
    def OR(a, b):
        if a == "TRUE" or b == "TRUE": return "TRUE"
        if a == "FALSE" and b == "FALSE": return "FALSE"
        return "NULL"
    NOT = {"TRUE": "FALSE", "FALSE": "TRUE", "NULL": "NULL"}
    rows, cf = [], {}
    for a in vals:
        for b in vals:
            rows.append([a, b, AND(a, b), OR(a, b), NOT[a]])
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            cf[(i, j)] = {"TRUE": "g", "FALSE": "r", "NULL": "gr"}[v]
    # verify with the database
    chk = run("SELECT a, b, a AND b, a OR b, NOT a FROM (VALUES (TRUE),(FALSE),(NULL::boolean)) x(a) CROSS JOIN (VALUES (TRUE),(FALSE),(NULL::boolean)) y(b);")[1]
    assert sorted([[x if x else "NULL" for x in r] for r in chk]) == sorted([[x if x != "NULL" else "NULL" for x in r] for r in rows]), chk
    rows = [[("UNKNOWN" if v == "NULL" else v) for v in r] for r in rows]
    table(cols, rows, cellfill=cf, caption="Truth table of three-valued logic (UNKNOWN = NULL)")
    p("An easy way to remember it: think of UNKNOWN as \"maybe\".")
    bullets([
        "`FALSE AND maybe` = FALSE (one false part is enough for AND to be false).",
        "`TRUE OR maybe` = TRUE (one true part is enough for OR to be true).",
        "In all other cases with \"maybe\", the result is \"maybe\".",
    ])
    callout("remember", "WHERE keeps only TRUE",
            "A row goes to the result only if the WHERE condition is **TRUE**. Rows where the condition is FALSE **or UNKNOWN** are thrown away.")

    h2("5.2  Comparisons and calculations with NULL")
    bullets([
        "If one side of a comparison (`=`, `<>`, `<`, `>`, `<=`, `>=`) is NULL, the result is UNKNOWN.",
        "If one part of an arithmetic expression is NULL, the result is NULL: `NULL + 5` = NULL, `NULL * 0` = NULL.",
        "Even `NULL = NULL` is UNKNOWN, not TRUE! (Two unknown salaries are not necessarily the same.)",
    ])
    example("Try comparisons and calculations with NULL.",
            "SELECT NULL = NULL   AS null_equals_null,\n       NULL + 5      AS null_plus_5,\n       'A' || NULL || 'B' AS text_with_null;",
            res_kw={"cellfill_fn": lambda r, c: "gr"})
    callout("oracle", "Joining texts with NULL",
            ["By the standard, `'A' || NULL || 'B'` is NULL – and PostgreSQL follows it.",
             "Oracle treats NULL in text as an empty text, so in Oracle the result is `'AB'`. (In Oracle, an empty text `''` even **is** NULL.)",
             "In PostgreSQL you can get `'AB'` with `CONCAT('A', NULL, 'B')` – this function skips NULL values."])

    h2("5.3  How to test for NULL: IS NULL")
    p("Because `= NULL` never gives TRUE, there is a special operator: `IS NULL` and `IS NOT NULL`.")
    task("Find foreign employees (they do not have a Czech birth number).")
    p("A typical mistake:")
    code("SELECT name FROM employee WHERE birth_number = NULL;   -- WRONG: always empty")
    result("SELECT name FROM employee WHERE birth_number = NULL;", caption="Result of the wrong query")
    p("The correct query:")
    example("Find foreign employees (correct).",
            "SELECT name, birth_number\nFROM employee\nWHERE birth_number {{g|IS NULL}};",
            source="SELECT name, birth_number FROM employee ORDER BY personal_n;", src_caption="Source: employee",
            src_kw=keep_drop(lambda r: r["birth_number"] is None))
    p("Other tests: `IS NOT NULL`, and for logical values `IS TRUE`, `IS NOT TRUE`, `IS FALSE`, `IS NOT FALSE`, `IS UNKNOWN`. These tests never return UNKNOWN – they always return TRUE or FALSE.")
    example("List copies that have not been returned yet (the return date is missing).",
            "SELECT copy_n, customer_n, date_r\nFROM rental\nWHERE date_r IS NULL;")

    h2("5.4  Replacing NULL with a value: COALESCE")
    p("`COALESCE(a, b, c, …)` returns the **first value that is not NULL**. The most common use is `COALESCE(column, 0)` – \"if the value is missing, use 0\".")
    example("Show the salaries of foreign employees in euros. An employee without a salary should have 0.",
            "SELECT name,\n       salary / 25              AS salary_eur,\n       {{y|COALESCE(salary, 0)}} / 25 AS salary_eur_0\nFROM employee\nWHERE birth_number IS NULL;   -- foreigners",
            res_kw={"cellfill_fn": lambda r, c: "y" if c == "salary_eur_0" else None})
    callout("tip", "Practical advice",
            ["Think about NULL in every query: \"What happens if this column is empty?\"",
             "Use `IS NULL` / `IS NOT NULL` for testing and `COALESCE` for replacing.",
             "When designing tables, use `NOT NULL` for columns that must always be filled (Chapter 17)."])

    exercises(5, "NULL", [
        ("Find employees whose salary is not known.",
         "SELECT personal_n, name\nFROM employee\nWHERE salary IS NULL;"),
        ("Find rentals whose price is known and lower than 100 CZK.",
         "SELECT *\nFROM rental\nWHERE price < 100;",
         "`price IS NOT NULL` is not needed: for a NULL price the condition `price < 100` is UNKNOWN, and the row is not returned anyway."),
        ("List all rentals; instead of a missing price show 0 in a column called `price_0`.",
         "SELECT copy_n, customer_n, COALESCE(price, 0) AS price_0\nFROM rental;"),
        ("Find employees whose salary is NOT 32000. Will Müller H. (salary NULL) be in the result? Why?",
         "SELECT name, salary\nFROM employee\nWHERE salary <> 32000;",
         "Müller H. is not in the result: `NULL <> 32000` is UNKNOWN, and WHERE keeps only TRUE. If you want him too, add `OR salary IS NULL`."),
    ])
