from lib import *


def after(changes, select, caption="Table after the command", **kw):
    """run DML (rolled back afterwards) and show the resulting table"""
    t = qtable(changes + "\n" + select, caption=caption, **kw)
    add(t)
    return t


def build():
    h1("15  Changing Data: INSERT, UPDATE, DELETE")
    p("Until now we only **read** data. Now we will **change** it. There are three basic commands (all part of DML):")
    table(["Command", "What it does"], [
        ["INSERT", "adds new rows"],
        ["UPDATE", "changes values in existing rows"],
        ["DELETE", "removes rows"],
    ], caption="Data modification commands")
    callout("remember", "Changes and transactions",
            ["Changes are not final until they are **confirmed** with `COMMIT` (or cancelled with `ROLLBACK`) – see Chapter 18.",
             "Many tools (pgAdmin, psql, DBeaver) work in **autocommit** mode by default: every command is committed automatically right after it runs.",
             "During every INSERT, UPDATE and DELETE the database checks all **integrity constraints** (primary keys, foreign keys, NOT NULL, CHECK …). If a constraint would be broken, the command fails and nothing is changed."])

    h2("15.1  INSERT – adding rows")
    code("""INSERT INTO table [(column1, column2, ...)]
VALUES (value1, value2, ...) [, (value1, value2, ...) ...];

INSERT INTO table [(columns)]
SELECT ...;""", title="INSERT – syntax")
    example("Add a new customer.",
            "INSERT INTO customer (customer_n, name, address)\nVALUES (107, 'Nováková E.', 'Praha 10, Ruská 8');",
            show_result=False)
    after("INSERT INTO customer (customer_n, name, address) VALUES (107, 'Nováková E.', 'Praha 10, Ruská 8');",
          "SELECT * FROM customer ORDER BY customer_n;",
          rowfill_fn=lambda r: "y" if r["customer_n"] == "107" else None)
    bullets([
        "The list of columns after the table name is optional, but **always write it**. Then the order of the values is clear, and the command still works when a column is added to the table later.",
        "Columns that are not listed get their **DEFAULT** value, or NULL.",
        "One INSERT can add more rows: `VALUES (...), (...), (...)`.",
    ])
    example("Add a customer with only the required columns (the address will be NULL).",
            "INSERT INTO customer (customer_n, name)\nVALUES (108, 'Horák P.');", show_result=False)
    after("INSERT INTO customer (customer_n, name) VALUES (108, 'Horák P.');",
          "SELECT * FROM customer WHERE customer_n = 108;", caption="The new row")
    h3("When an INSERT fails")
    p("The database refuses rows that break an integrity constraint. A customer with an existing number:")
    code("INSERT INTO customer (customer_n, name) VALUES (101, 'Duplicate D.');")
    error_box("INSERT INTO customer (customer_n, name) VALUES (101, 'Duplicate D.');")
    p("A copy of a movie that does not exist in the table `movie` (a foreign key violation):")
    code("INSERT INTO copy (copy_n, name_m) VALUES (9, 'Kolja');")
    error_box("INSERT INTO copy (copy_n, name_m) VALUES (9, 'Kolja');")

    h3("INSERT … SELECT – inserting the result of a query")
    p("Instead of `VALUES` we can write a `SELECT`. All rows it returns are inserted. First we create a table for the result (CREATE TABLE is explained in Chapter 17), then we fill it:")
    code("""CREATE TABLE copies_count (
    name_m  VARCHAR(40),
    cnt     INTEGER
);

INSERT INTO copies_count (name_m, cnt)
SELECT name_m, COUNT(*)
FROM copy
GROUP BY name_m;""")
    after("CREATE TABLE copies_count (name_m VARCHAR(40), cnt INTEGER); INSERT INTO copies_count (name_m, cnt) SELECT name_m, COUNT(*) FROM copy GROUP BY name_m;",
          "SELECT * FROM copies_count ORDER BY name_m;", caption="Table copies_count")
    p("Both steps can be done with one command – `CREATE TABLE … AS SELECT` creates the table and fills it at once (the column names and types are taken from the query):")
    code("CREATE TABLE copies_count AS\nSELECT name_m, COUNT(*) AS cnt\nFROM copy\nGROUP BY name_m;")
    callout("warning", None, "Such a table is a **copy** of the data at this moment. When new copies are added later, `copies_count` does not change. If you want an always up-to-date result, use a **view** (Chapter 16).")

    h2("15.2  UPDATE – changing values")
    code("""UPDATE table
SET column1 = expression1 [, column2 = expression2 ...]
[WHERE condition];""", title="UPDATE – syntax")
    example("The customer Černá M. got married and is now called Gotzová M. Change her name.",
            "UPDATE customer\nSET name = 'Gotzová M.'\nWHERE {{g|customer_n = 104}};", show_result=False)
    after("UPDATE customer SET name = 'Gotzová M.' WHERE customer_n = 104;", "SELECT * FROM customer ORDER BY customer_n;",
          cellfill_fn=lambda r, c: "y" if r["customer_n"] == "104" and c == "name" else None)
    callout("tip", "Identify the row by its key",
            "We used the **primary key** (`customer_n = 104`) in WHERE, not the name. There could be two customers called Černá M. – a condition on the key always hits exactly the one row we want.")
    example("Raise all rental prices by 10 %.",
            "UPDATE rental\nSET price = price * 1.1;", show_result=False)
    after("UPDATE rental SET price = price * 1.1;", "SELECT copy_n, customer_n, price FROM rental ORDER BY copy_n;",
          cellfill_fn=lambda r, c: "y" if c == "price" else None)
    p("The new value can be computed from the old one (`price * 1.1`). Without WHERE, **all rows** are changed. NULL stays NULL (NULL × 1.1 = NULL).")

    h3("UPDATE with a subquery")
    task("Add a column number_of_rentals to the table customer and fill it once with the correct values.")
    code("ALTER TABLE customer ADD number_of_rentals INTEGER;  -- new empty column\n\nUPDATE customer C\nSET number_of_rentals = (SELECT COUNT(*)\n                         FROM rental R\n                         WHERE R.customer_n = C.customer_n);")
    after("ALTER TABLE customer ADD number_of_rentals INTEGER; UPDATE customer C SET number_of_rentals = (SELECT COUNT(*) FROM rental R WHERE R.customer_n = C.customer_n);",
          "SELECT * FROM customer ORDER BY customer_n;", cellfill_fn=lambda r, c: "y" if c == "number_of_rentals" else None)
    callout("warning", "Redundant data",
            "`number_of_rentals` can always be computed from the table `rental` – it is **redundant**. After the next rental the stored number will be wrong. If you store such values, you must keep them up to date (e.g. with **triggers**). Usually it is better to compute them in a query or a view.")

    h2("15.3  DELETE – removing rows")
    code("DELETE FROM table\n[WHERE condition];", title="DELETE – syntax")
    example("Delete the reservations of the customer 102.",
            "DELETE FROM reservation\nWHERE customer_n = 102;", show_result=False,
            source="SELECT * FROM reservation ORDER BY customer_n, name_m;", src_caption="Before",
            src_kw=keep_drop(lambda r: r["customer_n"] != "102"))
    p("The crossed-out rows are deleted.")
    callout("warning", "DELETE without WHERE deletes everything",
            ["`DELETE FROM reservation;` deletes **all rows** of the table (the empty table stays).",
             "Before running UPDATE or DELETE, run a `SELECT` with **the same WHERE** and check which rows it returns. Then replace `SELECT *` by `DELETE`.",
             "Rows that are referenced by a foreign key cannot be deleted (unless the foreign key says `ON DELETE CASCADE` – Chapter 17):"])
    code("DELETE FROM movie WHERE name_m = 'Kristián';")
    error_box("DELETE FROM movie WHERE name_m = 'Kristián';")
    p("Kristián has copies and reservations, so the database refuses to delete it – otherwise those rows would point to a movie that does not exist.")
    callout("tip", "RETURNING (PostgreSQL)",
            "In PostgreSQL, INSERT, UPDATE and DELETE can return the changed rows: `DELETE FROM reservation WHERE customer_n = 102 RETURNING *;` – handy to see what really happened.")

    h2("15.4  INSERT or UPDATE? (MERGE / ON CONFLICT)")
    p("Sometimes we want: \"if the row exists, update it; otherwise insert it\". The standard command is `MERGE` (PostgreSQL 15+, Oracle). PostgreSQL also has a shorter form:")
    code("INSERT INTO customer (customer_n, name, address)\nVALUES (105, 'Procházka T.', 'Kolín, Husova 5')\nON CONFLICT (customer_n)\nDO UPDATE SET address = EXCLUDED.address;  -- EXCLUDED = the new row")
    after("INSERT INTO customer (customer_n, name, address) VALUES (105, 'Procházka T.', 'Kolín, Husova 5') ON CONFLICT (customer_n) DO UPDATE SET address = EXCLUDED.address;",
          "SELECT * FROM customer WHERE customer_n = 105;", caption="Customer 105 already existed, so his address was updated",
          cellfill_fn=lambda r, c: "y" if c == "address" else None)

    exercises(15, "Changing Data", [
        ("Insert a new movie 'Hej rup!' directed by 'Frič M.' in 1934. Then show all movies by Frič M.",
         "INSERT INTO movie (name_m, director, year)\nVALUES ('Hej rup!', 'Frič M.', 1934);\n\nSELECT * FROM movie WHERE director = 'Frič M.' ORDER BY year;"),
        ("The employee Bílá S. got a raise of 1500 CZK. Change her salary (use her personal number 5). Show her row.",
         "UPDATE employee\nSET salary = salary + 1500\nWHERE personal_n = 5;\n\nSELECT * FROM employee WHERE personal_n = 5;"),
        ("All rentals without a price should have the price 50. Change them and show the table rental.",
         "UPDATE rental\nSET price = 50\nWHERE price IS NULL;\n\nSELECT * FROM rental ORDER BY copy_n;"),
        ("Delete all performances in the cinema Aero. Then count the remaining performances.",
         "DELETE FROM performance\nWHERE name_c = 'Aero';\n\nSELECT COUNT(*) AS remaining FROM performance;"),
    ])
