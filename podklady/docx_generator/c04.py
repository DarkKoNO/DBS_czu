from lib import *

SRC_MOVIE = "SELECT name_m, director, year FROM movie ORDER BY year, name_m;"


def build():
    h1("4  Simple Queries: SELECT, FROM, WHERE, ORDER BY")
    p("A **query** is a question we ask the database. The answer is always a **table** (it may have one row, many rows or no rows at all). Every query starts with the word `SELECT`.")

    h2("4.1  The structure of SELECT")
    code("""SELECT  which columns       -- what we want to see
FROM    which table(s)      -- where the data is
WHERE   condition           -- which rows (optional)
ORDER BY columns;           -- in which order (optional)""", title="SELECT – basic syntax")
    table(["Clause", "Question it answers", "Required?"], [
        ["SELECT", "Which columns do I want to see?", "yes"],
        ["FROM", "From which table(s)?", "yes"],
        ["WHERE", "Which rows do I want? (a condition)", "no"],
        ["ORDER BY", "How should the rows be sorted?", "no"],
    ], caption="The four basic clauses")
    p("The clauses must be written in exactly this order. Everything in square brackets in a syntax description is optional, e.g. `[WHERE condition]`.")

    h2("4.2  All columns: SELECT *")
    p("The star `*` means \"all columns\". It is handy for a quick look at a table.")
    example("Show the whole table of movies.", "SELECT * FROM movie;")
    callout("tip", None, "In real applications, write the column names instead of `*`. The query is easier to read, and it does not break when somebody adds a new column to the table.")

    h2("4.3  Choosing columns (projection)")
    p("After `SELECT` we list the columns we want, separated by commas. In relational algebra this operation is called **projection**.")
    example("Select names of directors and years in which they directed some movie.",
            "SELECT director, year FROM movie;",
            source="SELECT name_m, director, year FROM movie;", src_caption="Source: movie",
            res_kw={"group_by": ["director", "year"], "only_dups": True}, side=True)
    p("Look at the coloured rows: **Frič M. 1939** appears three times and **Bínovec V. 1940** twice. SQL **keeps duplicate rows**. This is a big difference from relational algebra, where a relation is a set and duplicates disappear automatically.")
    callout("remember", None, "An SQL table is not a set, it is a ~multiset~ (a \"bag\"): the same row can appear more than once. If you do not want duplicates, you must say so with `DISTINCT`.")

    h2("4.4  Removing duplicates: DISTINCT")
    example("Select unique pairs (director, year).",
            "SELECT DISTINCT director, year FROM movie;",
            source="SELECT director, year FROM movie;", src_caption="Before DISTINCT",
            src_kw={"group_by": ["director", "year"], "only_dups": True}, side=True,
            res_caption="After DISTINCT")
    bullets([
        "`DISTINCT` is written right after `SELECT` and applies to the **whole row** (all selected columns together), not to one column. `Bínovec V. 1939` and `Bínovec V. 1940` are different rows, so both stay.",
        "The opposite is `ALL` – keep duplicates. It is the default, so nobody writes it.",
        "The order of rows after `DISTINCT` is **not guaranteed**. Some databases return the rows sorted, some do not. If you need an order, use `ORDER BY`.",
    ])

    h2("4.5  Sorting: ORDER BY")
    p("`ORDER BY` sorts the result. `ASC` means ascending (A → Z, 1 → 9) and is the default. `DESC` means descending (Z → A, 9 → 1).")
    example("Select directors and years, sorted by director and then by year.",
            "SELECT director, year\nFROM movie\n{{b|ORDER BY director, year}};",
            res_kw={"group_by": "director"})
    p("The rows are first sorted by `director`. Rows with the same director (same colour) are then sorted by `year`.")
    example("Show the newest movies first; movies from the same year alphabetically.",
            "SELECT name_m, year\nFROM movie\nORDER BY year DESC, name_m ASC;")
    callout("warning", "No ORDER BY = no order",
            "Without `ORDER BY` the database may return the rows in **any** order, and the order may change next time (after an update, with more data, in another database). Never rely on the \"natural\" order of rows.")
    callout("tip", None, ["`ORDER BY 2` sorts by the 2nd column of the result. It works, but column names are clearer.",
                          "In PostgreSQL, NULL values are placed **last** when sorting ASC and **first** when sorting DESC. You can change it: `ORDER BY salary NULLS FIRST`."])

    h2("4.6  Choosing rows: WHERE")
    p("`WHERE` contains a **condition**. The database checks the condition for every row. Rows for which the condition is **TRUE** go to the result; the others are thrown away. In relational algebra this is called **selection**.")
    example("Select all movies made before 1940.",
            "SELECT *\nFROM movie\nWHERE {{g|year < 1940}};",
            source=SRC_MOVIE, src_caption="Source: movie (green = condition is TRUE)",
            src_kw=keep_drop(lambda r: int(r["year"]) < 1940))
    callout("warning", "Do not mix up projection and selection",
            ["**Projection** (`SELECT column, column`) chooses **columns** – it makes the table narrower.",
             "**Selection** (`WHERE condition`) chooses **rows** – it makes the table shorter."])

    h2("4.7  Operators in the WHERE clause")
    table(["Operator", "Meaning", "Example"], [
        ["=", "is equal", "year = 1939"],
        ["<> or !=", "is not equal", "director <> 'Frič M.'"],
        ["<", "is less than", "year < 1940"],
        [">", "is greater than", "salary > 30000"],
        ["<=", "is less than or equal", "price <= 100"],
        [">=", "is greater than or equal", "year >= 1940"],
        ["BETWEEN a AND b", "is between a and b, including both ends", "year BETWEEN 1938 AND 1940"],
        ["IN (list)", "is equal to one of the values in the list", "director IN ('Frič M.', 'Čáp F.')"],
        ["LIKE", "matches a text pattern", "name_m LIKE 'K%'"],
        ["IS NULL", "the value is missing", "salary IS NULL"],
        ["EXISTS", "a subquery returns at least one row", "see Chapter 11"],
    ], caption="Comparison operators", colw=[2100, 3900, 3700])

    h2("4.8  Combining conditions: AND, OR, NOT")
    bullets([
        "`A AND B` – both conditions must be true.",
        "`A OR B` – at least one condition must be true.",
        "`NOT A` – reverses the condition.",
    ])
    p("The priority (what is evaluated first) is: **NOT**, then **AND**, then **OR** – just like in mathematics, where multiplication goes before addition. If you are not sure, **use parentheses**.")
    task("Find movies from 1939 or 1940 that were NOT directed by Frič M.")
    p("A first attempt without parentheses:")
    code("SELECT name_m, director, year\nFROM movie\nWHERE year = 1939 OR year = 1940 AND director <> 'Frič M.';")
    r1 = qtable("SELECT name_m, director, year FROM movie WHERE year = 1939 OR year = 1940 AND director <> 'Frič M.';",
                caption="Wrong result", rowfill_fn=lambda r: "r" if r["director"] == "Frič M." else None)
    add(r1)
    p("Frič's movies are still there! Because `AND` is evaluated first, the database understood the condition as `year = 1939 OR (year = 1940 AND director <> 'Frič M.')` – so **all** movies from 1939 passed. The correct version uses parentheses:")
    example("Find movies from 1939 or 1940 that were NOT directed by Frič M. (correct).",
            "SELECT name_m, director, year\nFROM movie\nWHERE {{b|(year = 1939 OR year = 1940)}}\n  AND {{o|NOT (director = 'Frič M.')}};")
    p("`NOT (director = 'Frič M.')` is the same as `director <> 'Frič M.'`. Both are correct.")

    h2("4.9  Ranges: BETWEEN")
    example("Select movies made in the years 1938 – 1940.",
            "SELECT *\nFROM movie\nWHERE {{g|year >= 1938 AND year <= 1940}};",
            source=SRC_MOVIE, src_caption="Source: movie",
            src_kw=keep_drop(lambda r: 1938 <= int(r["year"]) <= 1940))
    p("The same query is shorter with `BETWEEN`. **Both boundary values are included.**")
    code("SELECT * FROM movie WHERE year BETWEEN 1938 AND 1940;")
    p("And the opposite (the ~complement~) – movies made outside these years. These two commands are the same:")
    code("SELECT * FROM movie WHERE year NOT BETWEEN 1938 AND 1940;\nSELECT * FROM movie WHERE NOT (year BETWEEN 1938 AND 1940);")
    result("SELECT * FROM movie WHERE year NOT BETWEEN 1938 AND 1940;")
    callout("warning", None, "`BETWEEN 1940 AND 1938` (bigger number first) returns nothing. The smaller value must be first.")

    h2("4.10  A list of values: IN")
    example("Find movies directed by Frič M. or Čáp F.",
            "SELECT name_m, director\nFROM movie\nWHERE director IN ('Frič M.', 'Čáp F.');")
    p("`director IN ('Frič M.', 'Čáp F.')` is a short way to write `director = 'Frič M.' OR director = 'Čáp F.'`. The opposite is `NOT IN`. Later (Chapter 10) we will put a whole query inside `IN (…)`.")

    h2("4.11  Text patterns: LIKE")
    p("`LIKE` compares text with a **pattern**. Two special characters (~wildcards~) can be used in the pattern:")
    table(["Wildcard", "Meaning", "Example", "Matches"], [
        ["%", "any number of any characters (also zero)", "'K%'", "Kristián, Kolja, K"],
        ["_", "exactly one character", "'_va%'", "Eva…, Ivan…"],
    ], caption="Wildcards in LIKE")
    example("Find employees who live in Prague (the address contains 'Praha').",
            "SELECT name, address\nFROM employee\nWHERE address LIKE {{y|'%Praha%'}};",
            source="SELECT name, address FROM employee ORDER BY personal_n;", src_caption="Source: employee",
            src_kw=keep_drop(lambda r: "Praha" in r["address"]))
    p("If we need to search for the character `%` or `_` itself, we must \"escape\" it. We choose an escape character (for example `\\`) with the keyword `ESCAPE`:")
    code("-- texts containing  AAA%BBB\nWHERE note LIKE '%AAA\\%BBB%' ESCAPE '\\'")
    callout("warning", "LIKE is not a replacement for =",
            ["Use `=` when you know the exact value: `WHERE name_m = 'Kristián'`.",
             "Use `LIKE` only when you really need a pattern. A pattern starting with `%` cannot use an index, so on big tables it is slow.",
             "`LIKE` is case-sensitive in PostgreSQL. For case-insensitive search use `ILIKE` (PostgreSQL only) or `UPPER(address) LIKE '%PRAHA%'`."])

    h2("4.12  Expressions and column aliases")
    p("In `SELECT` we can compute new values: use `+ - * /`, functions, and join texts with `||`. With `AS` we give the new column a name (an ~alias~).")
    example("Show employees' salaries in euros (1 EUR = 25 CZK).",
            "SELECT name,\n       salary,\n       {{y|salary / 25}} AS salary_eur\nFROM employee;",
            res_kw={"cellfill_fn": lambda r, c: "y" if c == "salary_eur" else None})
    p("Müller H. has no salary (`NULL`), so his salary in euros is also `NULL` – every calculation with NULL gives NULL. More about this in Chapter 5.")
    example("Build one text column from two columns.",
            "SELECT name_m || ' (' || year || ')' AS movie_with_year\nFROM movie\nWHERE director = 'Čáp F.';")
    bullets([
        "`AS` is optional: `salary / 25 salary_eur` also works, but `AS` is clearer.",
        "An alias with spaces or capital letters must be in **double quotes**: `AS \"Salary in EUR\"`. Single quotes are only for text values.",
        "The usual priority of operations applies (`*` and `/` before `+` and `-`); use parentheses when needed.",
    ])

    h2("4.13  In which order does the database process a query?")
    p("We **write** the clauses in the order SELECT – FROM – WHERE – ORDER BY, but the database **processes** them in a different order:")
    table(["Step", "Clause", "What happens"], [
        ["1", "FROM", "take the table(s)"],
        ["2", "WHERE", "keep only rows that satisfy the condition"],
        ["3", "SELECT", "compute the columns (and their aliases)"],
        ["4", "DISTINCT", "remove duplicate rows"],
        ["5", "ORDER BY", "sort the result"],
    ], caption="Logical processing order (simple query)")
    p("This explains a common error: an alias created in `SELECT` **cannot** be used in `WHERE` (WHERE runs before SELECT), but it **can** be used in `ORDER BY`.")
    code("SELECT name, salary / 25 AS salary_eur FROM employee\nWHERE salary_eur > 1500;     -- ERROR: column \"salary_eur\" does not exist\n\nSELECT name, salary / 25 AS salary_eur FROM employee\nWHERE salary / 25 > 1500     -- OK\nORDER BY salary_eur;         -- OK")

    exercises(4, "Simple Queries", [
        ("List the names and addresses of all cinemas, sorted alphabetically by name.",
         "SELECT name_c, address\nFROM cinema\nORDER BY name_c;"),
        ("Which different years appear in the table `movie`? Sort them from the newest.",
         "SELECT DISTINCT year\nFROM movie\nORDER BY year DESC;"),
        ("Find all movies directed by Bínovec V. made after 1939.",
         "SELECT name_m, year\nFROM movie\nWHERE director = 'Bínovec V.' AND year > 1939;"),
        ("Find all rentals with a price from 70 to 130 CZK (including both values).",
         "SELECT *\nFROM rental\nWHERE price BETWEEN 70 AND 130;"),
        ("Find customers whose name starts with the letter S or N.",
         "SELECT customer_n, name\nFROM customer\nWHERE name LIKE 'S%' OR name LIKE 'N%';"),
        ("Show each employee's name and yearly salary (12 × monthly salary) in a column called `yearly_salary`. Sort from the highest yearly salary.",
         "SELECT name, salary * 12 AS yearly_salary\nFROM employee\nORDER BY yearly_salary DESC;",
         "Müller H. is first, because NULL values are sorted first with DESC in PostgreSQL. Add `NULLS LAST` after DESC if you want him at the end."),
    ])
