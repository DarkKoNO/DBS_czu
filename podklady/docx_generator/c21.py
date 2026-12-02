from lib import *


def build():
    solutions()
    h1("Appendix A: Script to Create the Sample Database")
    p("Run this script in PostgreSQL (e.g. in pgAdmin → Query Tool, or `psql -d cinema -f cinema.sql`) to create the sample database and try all the examples yourself. To get the same sorting of Czech names as in this document, create the database with Czech collation:")
    code("CREATE DATABASE cinema\n    LOCALE_PROVIDER icu ICU_LOCALE 'cs-CZ'\n    LOCALE 'C.UTF-8' TEMPLATE template0;")
    sql = open("cinema.sql", encoding="utf-8").read()
    for part in sql.split("\n\n"):
        if part.strip():
            code(part.strip())

    h1("Appendix B: SQL Cheat Sheet")
    code("""SELECT [DISTINCT] columns, expressions, aggregates [AS alias]
FROM table1 [alias]
     [INNER | LEFT | RIGHT | FULL] JOIN table2 [alias] ON (condition)
[WHERE condition on rows]
[GROUP BY columns]
[HAVING condition on groups]
[ORDER BY columns [ASC | DESC]];""", title="SELECT – full form (in the order you write it)")
    table(["Order", "Clause", "Remember"], [
        ["1", "FROM / JOIN", "which tables and how they are connected"],
        ["2", "WHERE", "filters rows; no aggregate functions here"],
        ["3", "GROUP BY", "one result row per group"],
        ["4", "HAVING", "filters groups; aggregate functions allowed"],
        ["5", "SELECT", "only GROUP BY columns + aggregates when grouping"],
        ["6", "DISTINCT", "removes duplicate rows"],
        ["7", "ORDER BY", "the only way to get a guaranteed order"],
    ], caption="Processing order")
    table(["I want …", "Use"], [
        ["rows that satisfy a condition", "WHERE"],
        ["remove duplicates", "DISTINCT"],
        ["test for a missing value", "IS NULL / IS NOT NULL (never = NULL)"],
        ["replace a missing value", "COALESCE(column, value)"],
        ["data from more tables", "JOIN … ON"],
        ["also rows without a partner", "LEFT / RIGHT / FULL JOIN"],
        ["one number for the whole table", "COUNT, SUM, AVG, MIN, MAX"],
        ["one number per group", "GROUP BY"],
        ["a condition with COUNT/SUM/…", "HAVING"],
        ["compare with a value computed by a query", "subquery: WHERE x = (SELECT …)"],
        ["\"is in the list\"", "IN (…) – beware NOT IN with NULL"],
        ["\"there is some …\"", "EXISTS (…)"],
        ["\"there is no …\"", "NOT EXISTS (…)"],
        ["\"for all …\"", "NOT EXISTS (… NOT EXISTS (…))"],
        ["combine results of two queries", "UNION / INTERSECT / EXCEPT"],
        ["if-then-else", "CASE WHEN … THEN … ELSE … END"],
        ["split a long query into steps", "WITH name AS (…)"],
        ["add / change / remove rows", "INSERT / UPDATE / DELETE"],
        ["confirm / cancel changes", "COMMIT / ROLLBACK"],
        ["create / change / remove a table", "CREATE / ALTER / DROP TABLE"],
        ["give / take a permission", "GRANT / REVOKE"],
    ], colw=[4800, 4900], caption="Which tool for which question")
    table(["PostgreSQL", "Oracle"], [
        ["EXCEPT", "MINUS (EXCEPT since 21c)"],
        ["VARCHAR(n), NUMERIC(p,s)", "VARCHAR2(n), NUMBER(p,s)"],
        ["'A' || NULL = NULL", "'A' || NULL = 'A'"],
        ["'' (empty text) is not NULL", "'' is NULL"],
        ["DDL is transactional", "DDL makes an implicit COMMIT"],
        ["DROP TABLE t CASCADE", "DROP TABLE t CASCADE CONSTRAINTS"],
        ["LIMIT n / FETCH FIRST n ROWS ONLY", "FETCH FIRST n ROWS ONLY (12c+), ROWNUM"],
        ["information_schema, pg_catalog", "USER_ / ALL_ / DBA_ views"],
        ["autocommit on (psql, pgAdmin)", "autocommit off (SQL Developer)"],
    ], colw=[4850, 4850], caption="PostgreSQL vs. Oracle – the most common differences")
