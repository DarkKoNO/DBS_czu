from lib import *


def build():
    h1("16  Views")
    p("A **view** is a saved query that behaves like a table. The view does not store any data – the database stores only its `SELECT`. Every time you read from the view, the query runs again, so the view always shows **current** data. That is why a view is called a ~virtual table~.")
    code("""CREATE [OR REPLACE] VIEW view_name [(column1, column2, ...)] AS
SELECT ...
[WITH [LOCAL | CASCADED] CHECK OPTION];

DROP VIEW view_name;""", title="CREATE VIEW – syntax")

    h2("16.1  A simple view")
    example("Create a view that contains only customers living in Prague.",
            "CREATE VIEW prague_customers AS\nSELECT customer_n, name, address\nFROM customer\nWHERE address LIKE 'Praha%';",
            show_result=False)
    p("Now we can use the view like a table:")
    code("SELECT * FROM prague_customers;")
    add(qtable("CREATE VIEW prague_customers AS SELECT customer_n, name, address FROM customer WHERE address LIKE 'Praha%'; SELECT * FROM prague_customers;", caption="Result"))
    p("Remove the view with `DROP VIEW prague_customers;` – the data in `customer` is not touched.")

    h2("16.2  A view with grouping")
    example("Create a view with the number of rentals of each customer and use it to find customers with more than one rental.",
            "CREATE VIEW customer_rentals (customer_n, rentals_count) AS\nSELECT customer_n, COUNT(*)\nFROM rental\nGROUP BY customer_n;\n\nSELECT * FROM customer_rentals\nWHERE rentals_count > 1;")
    p("The column names of the view are given in parentheses after its name. The second query is very simple – the complicated part is hidden in the view.")

    h2("16.3  Changing data through a view")
    p("INSERT, UPDATE and DELETE can also be used on a view – but only on a **simple (updatable) view**: one table, no `GROUP BY`, no aggregate functions, no `DISTINCT`, no joins, no computed columns. The change is then made in the underlying table.")
    code("-- OK: changes the row in the table customer\nUPDATE prague_customers SET address = 'Praha 4, Na Pankráci 7'\nWHERE customer_n = 102;\n\n-- ERROR: the view uses GROUP BY\nUPDATE customer_rentals SET rentals_count = 5;")
    p("A problem: through `prague_customers` we could insert a customer from Brno – the row would be saved in `customer`, but it would **disappear from the view**. `WITH CHECK OPTION` prevents this: rows changed through the view must still satisfy its WHERE condition.")
    code("CREATE VIEW prague_customers AS\nSELECT customer_n, name, address\nFROM customer\nWHERE address LIKE 'Praha%'\nWITH CHECK OPTION;\n\nINSERT INTO prague_customers VALUES (109, 'Brňák B.', 'Brno, Jánská 1');")
    error_box("CREATE VIEW prague_customers AS SELECT customer_n, name, address FROM customer WHERE address LIKE 'Praha%' WITH CHECK OPTION; INSERT INTO prague_customers VALUES (109, 'Brňák B.', 'Brno, Jánská 1');")
    callout("oracle", None, ["Oracle also offers `WITH READ ONLY` – no changes at all are allowed through the view. (In PostgreSQL you achieve this by granting only SELECT on the view.)",
                             "Changes through complex views can be implemented with **INSTEAD OF triggers** (both Oracle and PostgreSQL)."])

    h2("16.4  Why use views?")
    bullets([
        "**Security** – a user can get access to a view that shows only some columns or rows (e.g. employees without salaries), not to the whole table.",
        "**Simplicity** – a complicated query is written once and then used like a simple table.",
        "**Stability for applications** – the application reads from the view; when the tables change, only the view must be updated.",
    ])
    callout("warning", "Views are not faster",
            "A normal view does not store results, so it is not faster than the query itself. If you need stored (pre-computed) results, use a **materialized view**: `CREATE MATERIALIZED VIEW … AS SELECT …;` and refresh it with `REFRESH MATERIALIZED VIEW name;`. Its data is only as fresh as its last refresh.")

    exercises(16, "Views", [
        ("Create a view movie_info with the movie name, director, year and number of copies (also 0). Then select from it the movies with no copies.",
         "CREATE VIEW movie_info AS\nSELECT m.name_m, m.director, m.year, COUNT(c.copy_n) AS copies\nFROM movie m LEFT JOIN copy c ON (m.name_m = c.name_m)\nGROUP BY m.name_m, m.director, m.year;\n\nSELECT name_m FROM movie_info WHERE copies = 0 ORDER BY name_m;"),
        ("Create a view public_employee that shows employees without the birth number and salary. Show all its rows.",
         "CREATE VIEW public_employee AS\nSELECT personal_n, name, address\nFROM employee;\n\nSELECT * FROM public_employee;"),
    ])
