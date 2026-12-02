from lib import *


def build():
    h1("9  Grouping: GROUP BY and HAVING")
    p("In Chapter 8 an aggregate function summarised the **whole table** into one row. Often we want a summary **for each group** separately: the number of actors **for each movie**, the income **for each employee**, the number of movies **for each director**. This is what `GROUP BY` does.")
    code("""SELECT   grouping columns, aggregate functions
FROM     table(s)
[WHERE    condition for rows]
GROUP BY grouping columns
[HAVING   condition for groups]
[ORDER BY columns];""", title="SELECT with grouping – syntax")

    h2("9.1  How GROUP BY works")
    example("For each movie, find the number of actors who played in it.",
            "SELECT name_m, COUNT(actor_n) AS actors_count\nFROM movie_cast\n{{y|GROUP BY name_m}}\nORDER BY name_m;",
            source="SELECT name_m, actor_n FROM movie_cast ORDER BY name_m, actor_n;", src_caption="Source: movie_cast",
            src_kw={"group_by": "name_m"}, res_kw={"group_by": "name_m"}, side=True)
    p("The database does three steps:")
    bullets([
        "**Split** the rows into groups – rows with the same value of `name_m` form one group (one colour).",
        "**Compute** the aggregate function separately for each group.",
        "**Return one row for each group.**",
    ], numbered=True)
    callout("remember", "The golden rule of GROUP BY",
            "In `SELECT` you may only use: (1) the columns listed in `GROUP BY`, and (2) aggregate functions. Any other column causes an error – because one group has **one** row in the result, but the column may have **many** different values in the group.")
    code("SELECT name_m, actor_n, COUNT(*) FROM movie_cast GROUP BY name_m;")
    error_box("SELECT name_m, actor_n, COUNT(*) FROM movie_cast GROUP BY name_m;")

    h2("9.2  Grouping by more columns")
    example("For each director and year, count how many movies the director made in that year.",
            "SELECT director, year, COUNT(*) AS movies\nFROM movie\nGROUP BY director, year\nORDER BY director, year;",
            source="SELECT director, year, name_m FROM movie ORDER BY director, year;", src_caption="Source: movie",
            src_kw={"group_by": ["director", "year"]}, res_kw={"group_by": ["director", "year"]})
    p("A group is now made of rows that have the same director **and** the same year.")

    h2("9.3  Conditions for groups: HAVING")
    p("`WHERE` filters **rows** (before grouping). `HAVING` filters **groups** (after grouping) – so in `HAVING` we can use aggregate functions.")
    task("For each movie, find the number of actors. Show only movies where 2 or more actors played.")
    p("After grouping we have these groups – HAVING keeps only the green ones:")
    result("SELECT name_m, COUNT(actor_n) AS actors_count FROM movie_cast GROUP BY name_m ORDER BY name_m;",
           caption="Groups before HAVING", rowfill_fn=lambda r: "g" if int(r["actors_count"]) >= 2 else "r",
           strike_fn=lambda r: int(r["actors_count"]) < 2)
    code("SELECT name_m, COUNT(actor_n) AS actors_count\nFROM movie_cast\nGROUP BY name_m\n{{g|HAVING COUNT(actor_n) >= 2}};")
    result("SELECT name_m, COUNT(actor_n) AS actors_count FROM movie_cast GROUP BY name_m HAVING COUNT(actor_n) >= 2 ORDER BY name_m;")
    callout("warning", "WHERE cannot contain aggregate functions",
            "`WHERE COUNT(actor_n) >= 2` is an error. When WHERE is evaluated, the groups do not exist yet. Conditions with aggregates always go to `HAVING`.")

    h2("9.4  WHERE + GROUP BY + HAVING + ORDER BY together")
    task("For each movie made after 1939, find the number of actors. Show only movies with at least 2 actors. Sort the result by the number of actors, from the highest.")
    code("SELECT m.name_m, COUNT(c.actor_n) AS actors_count\nFROM movie_cast c JOIN movie m USING (name_m)   -- 1\nWHERE {{b|m.year > 1939}}                              -- 2\nGROUP BY m.name_m                                -- 3\nHAVING {{g|COUNT(c.actor_n) >= 2}}                      -- 4\nORDER BY actors_count DESC;                      -- 6",
         title="The query")
    p("Let us follow it step by step:")
    label("Step 1 – FROM … JOIN: join the tables")
    j = "SELECT m.name_m, m.year, c.actor_n FROM movie_cast c JOIN movie m USING (name_m) ORDER BY m.name_m, c.actor_n;"
    add(qtable(j, caption=None, **keep_drop(lambda r: int(r["year"]) > 1939)))
    p("Step 2 – **WHERE** `m.year > 1939` removes the crossed-out rows (Kristián and Eva tropí hlouposti are from 1939).")
    label("Step 3 – GROUP BY: make groups and count")
    add(qtable("SELECT m.name_m, COUNT(c.actor_n) AS actors_count FROM movie_cast c JOIN movie m USING (name_m) WHERE m.year > 1939 GROUP BY m.name_m ORDER BY m.name_m;",
               caption=None, rowfill_fn=lambda r: "g" if int(r["actors_count"]) >= 2 else "r", strike_fn=lambda r: int(r["actors_count"]) < 2))
    p("Step 4 – **HAVING** keeps only groups with at least 2 actors. Step 5 – **SELECT** chooses the columns. Step 6 – **ORDER BY** sorts:")
    result("SELECT m.name_m, COUNT(c.actor_n) AS actors_count FROM movie_cast c JOIN movie m USING (name_m) WHERE m.year > 1939 GROUP BY m.name_m HAVING COUNT(c.actor_n) >= 2 ORDER BY actors_count DESC;",
           caption="Final result")

    h2("9.5  The complete processing order of SELECT")
    table(["Step", "Clause", "What happens", "Can use aggregates?"], [
        ["1", "FROM / JOIN", "take and join the tables", "–"],
        ["2", "WHERE", "keep rows that satisfy the condition", "no"],
        ["3", "GROUP BY", "split rows into groups", "–"],
        ["4", "HAVING", "keep groups that satisfy the condition", "yes"],
        ["5", "SELECT", "compute the output columns and aliases", "yes"],
        ["6", "DISTINCT", "remove duplicate rows", "–"],
        ["7", "ORDER BY", "sort the result", "yes"],
    ], caption="Logical processing order", rowfill=[None, "b", None, "g", None, None, None])
    callout("remember", None, ["We **write**: SELECT – FROM – WHERE – GROUP BY – HAVING – ORDER BY.",
                               "The database **processes**: FROM – WHERE – GROUP BY – HAVING – SELECT – ORDER BY.",
                               "That is why an alias from SELECT (e.g. `actors_count`) can be used in ORDER BY, but not in WHERE (and, in standard SQL and PostgreSQL, not in HAVING)."])
    callout("warning", "GROUP BY does not sort",
            "Some databases happen to return the groups sorted, but it is not guaranteed (PostgreSQL often uses hashing and returns groups in a random-looking order). If you want a sorted result, always add `ORDER BY`.")

    h2("9.6  Counting with an outer join: groups with zero")
    task("List all movies and for each one show the number of its copies.")
    code("SELECT name_m, COUNT(copy_n) AS copies_number\nFROM copy\nGROUP BY name_m;")
    result("SELECT name_m, COUNT(copy_n) AS copies_number FROM copy GROUP BY name_m ORDER BY name_m;")
    p("Movies **without** any copy are missing – the table `copy` knows nothing about them. We must start from the table `movie` and use a **LEFT JOIN**, so that every movie stays in the result:")
    code("SELECT m.name_m, COUNT({{g|c.copy_n}}) AS copies_number\nFROM movie m {{y|LEFT JOIN}} copy c ON (m.name_m = c.name_m)\nGROUP BY m.name_m\nORDER BY m.name_m;")
    result("SELECT m.name_m, COUNT(c.copy_n) AS copies_number FROM movie m LEFT JOIN copy c ON (m.name_m = c.name_m) GROUP BY m.name_m ORDER BY m.name_m;",
           rowfill_fn=lambda r: "y" if r["copies_number"] == "0" else None)
    callout("warning", "COUNT(*) vs. COUNT(column) after a LEFT JOIN",
            "A movie without copies still has **one** row after the LEFT JOIN (with NULL in `c.copy_n`). `COUNT(*)` counts that row and returns **1** – wrong! `COUNT(c.copy_n)` ignores the NULL and returns the correct **0**.")
    result("SELECT m.name_m, COUNT(*) AS count_star, COUNT(c.copy_n) AS count_copy_n FROM movie m LEFT JOIN copy c ON (m.name_m = c.name_m) GROUP BY m.name_m HAVING COUNT(c.copy_n) = 0 ORDER BY m.name_m;",
           caption="Movies without copies: COUNT(*) vs. COUNT(c.copy_n)",
           cellfill_fn=lambda r, c: "r" if c == "count_star" else ("g" if c == "count_copy_n" else None))
    p("The same result can be obtained with a subquery in SELECT – see Chapter 10.")

    exercises(9, "Grouping", [
        ("For each director, show the number of his movies. Sort by the number of movies from the highest.",
         "SELECT director, COUNT(*) AS movies\nFROM movie\nGROUP BY director\nORDER BY movies DESC, director;"),
        ("For each cinema, show how many performances it has and how many different movies it shows.",
         "SELECT name_c, COUNT(*) AS performances, COUNT(DISTINCT name_m) AS different_movies\nFROM performance\nGROUP BY name_c\nORDER BY name_c;"),
        ("For each customer who rented something, show the customer number and the total price of his rentals.",
         "SELECT customer_n, SUM(price) AS total_price\nFROM rental\nGROUP BY customer_n\nORDER BY customer_n;"),
        ("Find the customers (number and name) who have more than one rental.",
         "SELECT c.customer_n, c.name, COUNT(*) AS rentals\nFROM customer c JOIN rental r ON (c.customer_n = r.customer_n)\nGROUP BY c.customer_n, c.name\nHAVING COUNT(*) > 1;"),
        ("For each employee (all of them, also those without rentals), show the number of rentals he made.",
         "SELECT e.name, COUNT(r.copy_n) AS rentals\nFROM employee e LEFT JOIN rental r ON (e.personal_n = r.personal_n)\nGROUP BY e.personal_n, e.name\nORDER BY e.name;"),
        ("Find directors whose movies have, together, at least 3 copies.",
         "SELECT m.director, COUNT(*) AS copies\nFROM movie m JOIN copy c ON (m.name_m = c.name_m)\nGROUP BY m.director\nHAVING COUNT(*) >= 3;"),
    ])
