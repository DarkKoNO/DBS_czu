from lib import *

DEMO = """CREATE TABLE orders (
    order_id  INTEGER PRIMARY KEY,
    customer  VARCHAR(40)
);
CREATE TABLE order_items (
    order_id  INTEGER REFERENCES orders ON DELETE CASCADE,
    item      VARCHAR(20),
    PRIMARY KEY (order_id, item)
);
INSERT INTO orders VALUES (1, 'Novák J.'), (2, 'Černá M.');
INSERT INTO order_items VALUES (1, 'DVD'), (1, 'popcorn'), (2, 'DVD');
"""


def build():
    h1("17  Creating Tables: DDL and Integrity Constraints")
    p("**DDL** (Data Definition Language) creates, changes and deletes the database objects themselves – tables, views, indexes, sequences, … The three main commands are `CREATE`, `ALTER` and `DROP`.")

    h2("17.1  CREATE TABLE")
    code("""CREATE TABLE table_name (
    column1  data_type  [column constraints],
    column2  data_type  [column constraints],
    ...
    [table constraints]
);""", title="CREATE TABLE – syntax")
    p("For every column we give a **name**, a **data type** and optionally **constraints** (rules the data must follow). An example – the table of performances from our database, with all its constraints:")
    code("""CREATE TABLE performance (
    name_c     VARCHAR(30) NOT NULL,
    name_m     VARCHAR(40) NOT NULL,
    perf_date  DATE        NOT NULL,
    CONSTRAINT performance_pk
        PRIMARY KEY (name_c, name_m, perf_date),
    CONSTRAINT performance_cinema_fk
        FOREIGN KEY (name_c) REFERENCES cinema (name_c),
    CONSTRAINT performance_movie_fk
        FOREIGN KEY (name_m) REFERENCES movie (name_m)
);""")
    bullets([
        "The primary key contains all three columns – a cinema can show the same movie on several days.",
        "`FOREIGN KEY (name_c) REFERENCES cinema (name_c)` – every value of `name_c` must exist in the table `cinema`. If the referenced column is the primary key, it can be left out: `REFERENCES cinema`.",
        "Constraint names (`performance_pk`, …) are not required, but **recommended** – the error messages then tell you exactly which rule was broken, and you can easily drop or disable the constraint by its name.",
    ])

    h2("17.2  Data types")
    table(["Group", "Types", "Notes"], [
        ["exact numbers", "INTEGER, SMALLINT, BIGINT, NUMERIC(p,s), DECIMAL(p,s)", "p = precision (total digits), s = scale (digits after the decimal point). DECIMAL(5,2): from −999.99 to 999.99. Use for money."],
        ["approximate numbers", "REAL, DOUBLE PRECISION, FLOAT", "floating point – fast, but not exact (0.1 + 0.2 ≠ 0.3). Not for money."],
        ["text", "CHAR(n), VARCHAR(n), TEXT", "CHAR(n) has a fixed length n (filled with spaces from the right), VARCHAR(n) has at most n characters. TEXT (PostgreSQL) – unlimited."],
        ["date and time", "DATE, TIME, TIMESTAMP, INTERVAL", "DATE '2026-12-24', TIMESTAMP '2026-12-24 18:00', INTERVAL '7 days'"],
        ["logical", "BOOLEAN", "TRUE, FALSE (or NULL)"],
        ["large objects", "CLOB / TEXT, BLOB / BYTEA", "long texts and binary data (pictures, files)"],
    ], colw=[1900, 3300, 4500], caption="The most common SQL data types")
    bullets([
        "Every type also allows **NULL**, unless the column is `NOT NULL`.",
        "Values are converted between types automatically (implicitly) where it is clear, otherwise explicitly with `CAST` (Chapter 12.3).",
    ])
    callout("oracle", "Data types in Oracle",
            ["Oracle uses `NUMBER(p,s)` for all numbers and `VARCHAR2(n)` for text.",
             "Oracle `DATE` also contains the time of day.",
             "PostgreSQL does not know `NUMBER` or `VARCHAR2` – use `NUMERIC` and `VARCHAR`."])

    h2("17.3  Integrity constraints")
    p("Integrity constraints (IC) are rules that the database checks on **every** INSERT, UPDATE and DELETE. They keep the data correct – no matter which application or user changes it.")
    table(["Constraint", "Meaning", "Example"], [
        ["NOT NULL", "the value must be filled", "name VARCHAR(40) NOT NULL"],
        ["DEFAULT", "value used when none is given (strictly speaking not a constraint, but written the same way)", "price DECIMAL(6,2) DEFAULT 0"],
        ["UNIQUE", "no two rows may have the same value (NULLs are allowed)", "birth_number CHAR(10) UNIQUE"],
        ["PRIMARY KEY", "identifies the row: UNIQUE + NOT NULL; only one per table", "customer_n INTEGER PRIMARY KEY"],
        ["FOREIGN KEY / REFERENCES", "the value must exist in another table (or be NULL)", "name_m VARCHAR(40) REFERENCES movie"],
        ["CHECK", "the value must satisfy a condition", "CHECK (year BETWEEN 1890 AND 2100)"],
    ], colw=[2300, 4000, 3400], caption="Integrity constraints")
    p("A constraint can be written in two places:")
    bullets([
        "**column constraint** – right after the column: `customer_n INTEGER PRIMARY KEY`,",
        "**table constraint** – after all columns: `PRIMARY KEY (copy_n, personal_n, customer_n)`. Constraints on **more columns** (composite keys, CHECK comparing two columns) must be written as table constraints.",
    ])
    p("`NOT NULL` is in fact a special case of CHECK: `CHECK (name IS NOT NULL)`.")
    example("A complete example with all kinds of constraints.",
            """CREATE TABLE ticket (
    ticket_id   INTEGER      CONSTRAINT ticket_pk PRIMARY KEY,
    name_c      VARCHAR(30)  NOT NULL REFERENCES cinema,
    seat        VARCHAR(5)   NOT NULL,
    perf_date   DATE         NOT NULL,
    price       DECIMAL(6,2) DEFAULT 150
                             CONSTRAINT ticket_price_ck CHECK (price >= 0),
    CONSTRAINT ticket_seat_uq UNIQUE (name_c, perf_date, seat)  -- one seat sold once
);""", show_result=False)
    p("Let us test the rules (each command alone):")
    tests = [
        ("INSERT INTO ticket (ticket_id, name_c, seat, perf_date)\nVALUES (1, 'Mir', 'A1', '2026-12-01');", None, "OK – the price gets the DEFAULT value 150."),
        ("INSERT INTO ticket VALUES (2, 'Mir', 'A2', '2026-12-01', -20);", True, "The CHECK constraint `ticket_price_ck` refused a negative price."),
        ("INSERT INTO ticket VALUES (3, 'Mir', 'A1', '2026-12-01', 150);", True, "The seat A1 is already sold for this performance (UNIQUE)."),
        ("INSERT INTO ticket VALUES (4, 'Kino Neexistuje', 'B1', '2026-12-01', 150);", True, "The cinema does not exist (FOREIGN KEY)."),
    ]
    ddl = "CREATE TABLE ticket (ticket_id INTEGER CONSTRAINT ticket_pk PRIMARY KEY, name_c VARCHAR(30) NOT NULL REFERENCES cinema, seat VARCHAR(5) NOT NULL, perf_date DATE NOT NULL, price DECIMAL(6,2) DEFAULT 150 CONSTRAINT ticket_price_ck CHECK (price >= 0), CONSTRAINT ticket_seat_uq UNIQUE (name_c, perf_date, seat));"
    first = tests[0][0]
    for sql, bad, expl in tests:
        code(sql)
        if bad:
            error_box(ddl + first + sql)
        else:
            add(qtable(ddl + sql + " SELECT * FROM ticket;", caption="Table ticket"))
        p(expl)

    h2("17.4  Referential integrity: what happens to the children?")
    p("A foreign key connects a **child** row (e.g. a copy) with a **parent** row (its movie). What should happen to the children when somebody deletes or changes the parent? We decide it in the foreign key definition:")
    code("""[CONSTRAINT name] FOREIGN KEY (column, ...)
    REFERENCES parent_table [(column, ...)]
    [ON DELETE action] [ON UPDATE action]

action:  NO ACTION | RESTRICT | CASCADE | SET NULL | SET DEFAULT""", title="Foreign key – syntax")
    table(["Action", "What happens when the parent row is deleted (or its key changed)"], [
        ["NO ACTION (default)", "the command fails if child rows exist (checked at the end of the command, or at COMMIT if the constraint is deferred)"],
        ["RESTRICT", "the command fails if child rows exist (checked immediately)"],
        ["CASCADE", "the child rows are deleted too (or their foreign key is changed too)"],
        ["SET NULL", "the foreign key in the child rows is set to NULL"],
        ["SET DEFAULT", "the foreign key in the child rows is set to its DEFAULT value"],
    ], colw=[2600, 7100], caption="Referential actions")
    p("A demonstration with two small tables – orders and their items. Deleting an order should delete its items too (`ON DELETE CASCADE`):")
    code(DEMO.strip())
    t1 = qtable(DEMO + "SELECT * FROM order_items ORDER BY 1, 2;", caption="order_items before",
                rowfill_fn=lambda r: "r" if r["order_id"] == "1" else None, strike_fn=lambda r: r["order_id"] == "1")
    code("DELETE FROM orders WHERE order_id = 1;")
    t2 = qtable(DEMO + "DELETE FROM orders WHERE order_id = 1; SELECT * FROM order_items ORDER BY 1, 2;", caption="order_items after")
    side_by_side(t1, t2)
    p("The items of order 1 were deleted automatically. Without `ON DELETE CASCADE` the DELETE would fail – exactly as when we tried to delete the movie Kristián in Chapter 15.3.")
    callout("warning", None, "CASCADE is powerful and dangerous: one DELETE can remove rows from many tables. Use it only where the child really cannot exist without the parent (items of an order, yes; rentals of a customer, rather not).")

    h2("17.5  When are constraints checked?")
    bullets([
        "By default a constraint is checked **immediately** (`IMMEDIATE`) – after each command.",
        "A constraint can be declared `DEFERRABLE`; then it can be checked only **at the end of the transaction** (`DEFERRED`), at COMMIT. This helps when two rows refer to each other and must be inserted in two steps.",
        "In a session we can switch: `SET CONSTRAINTS ALL DEFERRED;` or `SET CONSTRAINTS name IMMEDIATE;`.",
    ])
    code("ALTER TABLE copy ADD CONSTRAINT copy_movie_fk2\n    FOREIGN KEY (name_m) REFERENCES movie\n    DEFERRABLE INITIALLY IMMEDIATE;")
    callout("oracle", "Temporarily turning constraints off",
            ["Oracle can disable a constraint and enable it again: `ALTER TABLE copy DISABLE CONSTRAINT copy_movie_fk;` … `ENABLE CONSTRAINT copy_movie_fk;` (optionally `ENABLE NOVALIDATE` – do not check the existing rows).",
             "PostgreSQL has no DISABLE CONSTRAINT; you drop the constraint and add it again (`ALTER TABLE … DROP CONSTRAINT … / ADD CONSTRAINT …`), or use deferred constraints."])

    h2("17.6  ALTER TABLE – changing a table")
    table(["Command", "Example"], [
        ["add a column", "ALTER TABLE cinema ADD COLUMN seats INTEGER;"],
        ["drop a column", "ALTER TABLE cinema DROP COLUMN seats;"],
        ["rename a column", "ALTER TABLE cinema RENAME COLUMN manager_name TO manager;"],
        ["change the data type", "ALTER TABLE cinema ALTER COLUMN address TYPE VARCHAR(100);"],
        ["set / remove NOT NULL", "ALTER TABLE cinema ALTER COLUMN manager_name SET NOT NULL;"],
        ["add a constraint", "ALTER TABLE cinema ADD CONSTRAINT cinema_seats_ck CHECK (seats > 0);"],
        ["drop a constraint", "ALTER TABLE cinema DROP CONSTRAINT cinema_seats_ck;"],
        ["rename the table", "ALTER TABLE cinema RENAME TO movie_theatre;"],
    ], colw=[2600, 7100], caption="ALTER TABLE (PostgreSQL syntax)")
    callout("oracle", None, "Oracle writes some of them differently, e.g. `ALTER TABLE cinema ADD seats INTEGER;` (no word COLUMN) and `ALTER TABLE cinema MODIFY address VARCHAR2(100);`.")

    h2("17.7  DROP TABLE – deleting a table")
    code("DROP TABLE table_name;              -- fails if other objects depend on the table\nDROP TABLE table_name CASCADE;      -- also drops dependent foreign keys, views\nDROP TABLE IF EXISTS table_name;    -- no error if the table does not exist")
    code("DROP TABLE cinema;")
    error_box("DROP TABLE cinema;")
    callout("oracle", None, "In Oracle: `DROP TABLE cinema CASCADE CONSTRAINTS;` (drops the foreign keys pointing to the table). Oracle also moves dropped tables to a recycle bin; `DROP TABLE … PURGE` deletes them for good.")
    callout("warning", None, "`DROP TABLE` deletes the table **including all its data**, and in autocommit mode there is no way back. `DELETE FROM t` removes only the rows; `DROP TABLE t` removes the table itself.")

    exercises(17, "DDL", [
        ("Create a table review for movie reviews: review_id (integer, primary key), name_m (reference to movie, required), customer_n (reference to customer), stars (1 – 5, required) and review_text (up to 500 characters). Insert one review and show it.",
         "CREATE TABLE review (\n    review_id   INTEGER PRIMARY KEY,\n    name_m      VARCHAR(40) NOT NULL REFERENCES movie,\n    customer_n  INTEGER REFERENCES customer,\n    stars       INTEGER NOT NULL CHECK (stars BETWEEN 1 AND 5),\n    review_text VARCHAR(500)\n);\n\nINSERT INTO review VALUES (1, 'Kristián', 102, 5, 'Great comedy!');\nSELECT * FROM review;"),
        ("Add to the table cinema a column seats (integer) with a check that the number is greater than 0. Set 350 seats for Lucerna and show the table.",
         "ALTER TABLE cinema ADD COLUMN seats INTEGER\n    CONSTRAINT cinema_seats_ck CHECK (seats > 0);\n\nUPDATE cinema SET seats = 350 WHERE name_c = 'Lucerna';\nSELECT * FROM cinema ORDER BY name_c;"),
    ])
