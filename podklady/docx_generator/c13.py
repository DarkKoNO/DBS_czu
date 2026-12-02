from lib import *

RES = "SELECT name_m FROM reservation"
REN = "SELECT name_m FROM rental JOIN copy USING (copy_n)"


def build():
    h1("13  Set Operations: UNION, INTERSECT, EXCEPT")
    p("Set operations combine the **results of two queries** into one result – like the operations with sets you know from mathematics.")
    table(["SQL", "Set operation", "Result contains rows that are …"], [
        ["A UNION B", "union  A ∪ B", "in A **or** in B (duplicates removed)"],
        ["A UNION ALL B", "union with duplicates", "in A or in B – all rows of both, duplicates kept"],
        ["A INTERSECT B", "intersection  A ∩ B", "in A **and** also in B"],
        ["A EXCEPT B", "difference  A − B", "in A but **not** in B"],
    ], caption="Set operations", colw=[2300, 2700, 4700])
    callout("remember", "The two queries must be compatible",
            ["The same **number of columns**.",
             "Columns at the same position must have **compatible data types** (number with number, text with text).",
             "Column **names** do not have to be the same – the result takes the names from the first query."])
    callout("oracle", None, "Oracle uses `MINUS` instead of `EXCEPT` (since version 21c it accepts `EXCEPT` too).")

    h2("13.1  Two input sets")
    p("We will combine two lists of movie names: movies that are **reserved** and movies that are **rented** (a rented copy → its movie).")
    a = qtable(RES + " ORDER BY name_m;", caption="A = reserved movies", group_by="name_m", only_dups=True)
    b = qtable(REN + " ORDER BY name_m;", caption="B = rented movies", group_by="name_m", only_dups=True)
    side_by_side(a, b)
    p("Both lists contain duplicates (coloured), because a movie can be reserved or rented more times.")

    h2("13.2  UNION – reserved OR rented")
    example("Find movies that are reserved or rented.",
            f"({RES})\n{{{{y|UNION}}}}\n({REN});",
            res_kw={})
    p("`UNION` removes duplicates, so every movie appears only once. If we want all rows, including duplicates, we use `UNION ALL`:")
    code(f"({RES})\nUNION ALL\n({REN});")
    cols, rows = run(f"({RES}) UNION ALL ({REN});")
    p(f"The result has **{len(rows)} rows** (6 reservations + 7 rentals).")
    callout("tip", "UNION ALL is faster",
            "`UNION` must find and remove duplicates (it sorts or hashes the rows). `UNION ALL` just puts the results one after another. If you know there are no duplicates, or you want them, use `UNION ALL`. Neither of them guarantees any order – use `ORDER BY`.")

    h2("13.3  INTERSECT – reserved AND rented")
    example("Find movies that are reserved and also rented.",
            f"({RES})\n{{{{y|INTERSECT}}}}\n({REN});")

    h2("13.4  EXCEPT – reserved but NOT rented")
    example("Find movies that are reserved but not rented.",
            f"({RES})\n{{{{y|EXCEPT}}}}\n({REN});")
    p("Be careful: `A EXCEPT B` is not the same as `B EXCEPT A`. The order matters:")
    result(f"({REN}) EXCEPT ({RES}) ORDER BY 1;", caption="B EXCEPT A = rented but not reserved")

    h2("13.5  More examples")
    example("Find cinemas that show nothing.",
            "(SELECT name_c FROM cinema)\nEXCEPT\n(SELECT name_c FROM performance);")
    p("Compare with the NOT EXISTS solution in Chapter 11.3 – the same result.")
    example("List the names and addresses of all customers and employees together (who is who).",
            "SELECT name, address, 'customer' AS person_type FROM customer\nUNION\nSELECT name, address, 'employee' FROM employee\nORDER BY name;")
    bullets([
        "The column names of the result come from the first query (`name, address, person_type`).",
        "`ORDER BY` is written **once, at the very end**, and sorts the whole result.",
        "We added a constant column `person_type` so we know where each row came from.",
    ])
    callout("warning", "CORRESPONDING",
            "Standard SQL allows `UNION CORRESPONDING`, which matches the columns by **name** instead of by position (e.g. `SELECT * FROM customer UNION CORRESPONDING SELECT * FROM employee` would use only the common columns `name, address`). PostgreSQL and Oracle do **not** support it – list the columns yourself.")

    exercises(13, "Set Operations", [
        ("Find the numbers of customers who have a reservation or a rental.",
         "SELECT customer_n FROM reservation\nUNION\nSELECT customer_n FROM rental\nORDER BY 1;"),
        ("Find the numbers of customers who have a rental but no reservation.",
         "SELECT customer_n FROM rental\nEXCEPT\nSELECT customer_n FROM reservation;"),
        ("Find the movies that are shown in a cinema and also have at least one copy.",
         "SELECT name_m FROM performance\nINTERSECT\nSELECT name_m FROM copy\nORDER BY 1;"),
        ("Find the movies that are neither shown in a cinema nor have a copy.",
         "SELECT name_m FROM movie\nEXCEPT\n(SELECT name_m FROM performance\n UNION\n SELECT name_m FROM copy)\nORDER BY 1;"),
    ])
