from lib import *


def build():
    h1("7  From Relational Algebra to SQL")
    p("In the previous lectures you wrote queries in **relational algebra** (RA). SQL is built on the same ideas, so every RA expression can be rewritten into SQL. This table shows how (notation from the lecture: `R(φ)` = selection with condition φ, `[A1, …, Aj]` = projection, `×` = Cartesian product, `*` = natural join):")
    table(["Relational algebra", "SQL"], [
        ["R(φ)[A1, A2, …, Aj]", "SELECT DISTINCT A1, A2, …, Aj FROM R WHERE φ"],
        ["(R1 × R2 × … × Rk)(φ)[A1, …, Aj]", "SELECT DISTINCT A1, …, Aj FROM R1, R2, …, Rk WHERE φ   (or FROM R1 CROSS JOIN R2 … CROSS JOIN Rk)"],
        ["(R1 * R2 * … * Rk)(φ)[A1, …, Aj]", "SELECT DISTINCT A1, …, Aj FROM R1 NATURAL JOIN R2 … NATURAL JOIN Rk WHERE φ"],
        ["R1[t1 Θ t2]R2 (φ)[A1, …, Aj]   (theta-join)", "SELECT DISTINCT A1, …, Aj FROM R1 JOIN R2 ON (R1.t1 Θ R2.t2) WHERE φ"],
        ["{R1 × R2}(R1.t1 Θ R2.t2 and φ)[A1, …, Aj]", "SELECT DISTINCT A1, …, Aj FROM R1 CROSS JOIN R2 WHERE R1.t1 Θ R2.t2 AND φ"],
        ["R1 ∪ R2,  R1 ∩ R2,  R1 − R2", "… UNION …,  … INTERSECT …,  … EXCEPT …   (Chapter 13)"],
        ["R1 ÷ R2  (division – \"for all\")", "double NOT EXISTS   (Chapter 11)"],
        ["semi-join, anti-join", "EXISTS, NOT EXISTS   (Chapter 11)"],
    ], colw=[4000, 5700], caption="Relational algebra → SQL")
    callout("remember", "Why DISTINCT?",
            "In relational algebra a relation is a **set** – duplicates are removed automatically. SQL keeps duplicates, so to get exactly the same result as in RA we write `DISTINCT`.")
    task("RA: movie(year = 1939)[director]   – directors who made a movie in 1939.")
    code("SELECT DISTINCT director\nFROM movie\nWHERE year = 1939;")
    result("SELECT DISTINCT director FROM movie WHERE year = 1939 ORDER BY director;")
    task("RA: {movie × reservation}(movie.name_m = reservation.name_m)[director]")
    code("SELECT DISTINCT director\nFROM movie CROSS JOIN reservation\nWHERE movie.name_m = reservation.name_m;")
    result("SELECT DISTINCT director FROM movie CROSS JOIN reservation WHERE movie.name_m = reservation.name_m ORDER BY director;")
    p("The same as the query \"directors whose movies are reserved\" from Chapter 6 – there written with `JOIN … ON`.")
