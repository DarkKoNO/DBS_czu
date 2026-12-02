from lib import *
import psycopg2, subprocess


def two_sessions(steps):
    """steps: list of (session 'A'/'B', sql, show) – executed on a scratch copy of the DB with two real connections.
    Returns rows for the timeline table."""
    subprocess.run(["psql", "-q", "-d", "postgres", "-c", "DROP DATABASE IF EXISTS cinema_tx;"], check=True)
    subprocess.run(["psql", "-q", "-d", "postgres", "-c", "CREATE DATABASE cinema_tx LOCALE_PROVIDER icu ICU_LOCALE 'cs-CZ' LOCALE 'C.UTF-8' TEMPLATE template0;"], check=True)
    subprocess.run(["psql", "-q", "-d", "cinema_tx", "-v", "ON_ERROR_STOP=1", "-f", "cinema.sql"], check=True, capture_output=True)
    con = {"A": psycopg2.connect(dbname="cinema_tx"), "B": psycopg2.connect(dbname="cinema_tx")}
    out = []
    for i, (s, sql, desc) in enumerate(steps, 1):
        c = con[s]
        if sql.strip().upper() == "COMMIT;":
            c.commit(); res = "COMMIT"
        elif sql.strip().upper() == "ROLLBACK;":
            c.rollback(); res = "ROLLBACK"
        else:
            cur = c.cursor()
            cur.execute(sql)
            if cur.description:
                rows = cur.fetchall()
                res = "; ".join(" ".join(fmt(x) if x is not None else "NULL" for x in r) for r in rows)
                res = "→ " + res
            else:
                res = f"→ {cur.rowcount} row(s) affected" if cur.rowcount >= 0 else "→ OK"
        out.append([str(i), s, sql, res, desc])
    for c in con.values():
        c.close()
    subprocess.run(["psql", "-q", "-d", "postgres", "-c", "DROP DATABASE cinema_tx;"], check=True)
    return out


def build():
    h1("18  Transactions: COMMIT, ROLLBACK, SAVEPOINT")
    p("A **transaction** is a group of commands that belong together and must be done **completely or not at all**.")
    callout("idea", None,
            "A bank transfer of 1000 CZK from account X to account Y has two steps: (1) subtract 1000 from X, (2) add 1000 to Y. If the computer crashes after step 1, the money would disappear. In a transaction, either **both** steps are saved, or **neither** of them.")
    p("The commands of TCL (Transaction Control Language):")
    table(["Command", "Meaning"], [
        ["BEGIN (or START TRANSACTION)", "starts a transaction (PostgreSQL); in Oracle a transaction starts automatically with the first DML command"],
        ["COMMIT", "confirms all changes of the transaction: they are saved permanently and from now on other sessions can see them"],
        ["ROLLBACK", "cancels all changes of the transaction – the data looks as before the transaction"],
        ["SAVEPOINT name", "marks a point inside the transaction"],
        ["ROLLBACK TO SAVEPOINT name", "cancels only the changes made after the savepoint; the transaction continues"],
    ], colw=[3400, 6300], caption="Transaction commands")
    bullets([
        "It does not matter how many commands or rows the transaction contains – COMMIT and ROLLBACK always apply to **all** changes of the transaction.",
        "Until COMMIT, **other sessions see the old values**. The session that made the changes already sees the new ones.",
        "When two sessions want to change **the same row**, the second one has to **wait** until the first one finishes (COMMIT or ROLLBACK).",
    ])
    callout("remember", "Autocommit",
            ["Whether you must write COMMIT depends on the client setting **autocommit on/off**.",
             "**autocommit on** (default in psql, pgAdmin, DBeaver): every single command is committed immediately – unless you start a transaction yourself with `BEGIN`.",
             "**autocommit off** (default in Oracle SQL Developer and SQL*Plus): changes wait until you write COMMIT or ROLLBACK.",
             "The examples below assume that a transaction is open (BEGIN in PostgreSQL)."])

    h2("18.1  Scenario 1: COMMIT – when do others see my changes?")
    p("Two people work with the database at the same time – two **sessions**, A and B (e.g. two pgAdmin windows). Both start a transaction. Session A changes the price of the rental of copy 2 from 80 to 100. The table below was produced by really running these steps with two connections:")
    steps = [
        ("A", "UPDATE rental SET price = 100 WHERE copy_n = 2;", "A changes the price (not committed yet)"),
        ("A", "SELECT price FROM rental WHERE copy_n = 2;", "A sees its own new value"),
        ("B", "SELECT price FROM rental WHERE copy_n = 2;", "B still sees the OLD value"),
        ("A", "COMMIT;", "A confirms the change"),
        ("B", "SELECT price FROM rental WHERE copy_n = 2;", "now B sees the new value"),
    ]
    rows = two_sessions(steps)
    cf = {(i, 1): ("b" if r[1] == "A" else "o") for i, r in enumerate(rows)}
    cf.update({(2, 3): "y", (4, 3): "g", (1, 3): "g"})
    table(["Step", "Session", "Command", "Result", "Explanation"], rows, colw=[750, 1050, 3750, 1550, 2600],
          caption="Timeline (blue = session A, orange = session B)", cellfill=cf, mono=[2])

    h2("18.2  Scenario 2: ROLLBACK – undo everything")
    steps = [
        ("A", "SELECT COUNT(*) FROM reservation;", "6 reservations"),
        ("A", "DELETE FROM reservation;", "oops – forgot WHERE!"),
        ("A", "SELECT COUNT(*) FROM reservation;", "all gone …"),
        ("A", "ROLLBACK;", "cancel the transaction"),
        ("A", "SELECT COUNT(*) FROM reservation;", "everything is back"),
    ]
    rows = two_sessions(steps)
    rows = [[r[0], r[2], r[3], r[4]] for r in rows]
    table(["Step", "Command (session A)", "Result", "Explanation"], rows, colw=[750, 4300, 2100, 2550], caption="Timeline",
          cellfill={(2, 2): "r", (4, 2): "g"}, mono=[1])
    p("This is why it is a good habit to run dangerous commands (UPDATE / DELETE) inside a transaction and look at the result **before** COMMIT.")

    h2("18.3  Scenario 3: SAVEPOINT – undo only a part")
    steps = [
        ("A", "INSERT INTO movie VALUES ('Hej rup!', 'Frič M.', 1934);", "a new movie"),
        ("A", "SAVEPOINT before_update;", "mark a point"),
        ("A", "UPDATE movie SET year = 2000 WHERE director = 'Frič M.';", "a wrong change"),
        ("A", "SELECT COUNT(*) FROM movie WHERE year = 2000;", "4 movies changed"),
        ("A", "ROLLBACK TO SAVEPOINT before_update;", "undo only the UPDATE"),
        ("A", "COMMIT;", "save the rest"),
        ("A", "SELECT name_m, year FROM movie WHERE director = 'Frič M.' ORDER BY year, name_m;", "the INSERT stayed, the UPDATE is gone"),
    ]
    rows = two_sessions(steps)
    rows = [[r[0], r[2], r[3], r[4]] for r in rows]
    table(["Step", "Command (session A)", "Result", "Explanation"], rows, colw=[750, 4100, 2600, 2250], caption="Timeline",
          cellfill={(4, 1): "y", (6, 2): "g"}, mono=[1])

    h2("18.4  Transactions and DDL")
    bullets([
        "**Oracle:** every DDL command (CREATE, ALTER, DROP) and DCL command (GRANT, REVOKE) performs an **implicit COMMIT** – before and after itself. Everything you did before in the transaction is committed too and cannot be rolled back.",
        "**PostgreSQL:** DDL is transactional – `BEGIN; DROP TABLE x; ROLLBACK;` brings the table back. (A few commands, e.g. `CREATE DATABASE`, cannot run inside a transaction.)",
    ])
    callout("tip", None, "Transactions are covered systematically (ACID properties, isolation levels, locking) in a later lecture.")

    exercises(18, "Transactions", [
        ("Write a transaction that moves the reservation of customer 102 for the movie Kristián to customer 103 and adds a new reservation of Kristián for customer 101. Show the reservations of Kristián at the end. (In PostgreSQL start with BEGIN and end with COMMIT.)",
         "BEGIN;\nUPDATE reservation SET customer_n = 103\nWHERE name_m = 'Kristián' AND customer_n = 102;\nINSERT INTO reservation VALUES ('Kristián', 101);\nCOMMIT;\n\nSELECT * FROM reservation WHERE name_m = 'Kristián' ORDER BY customer_n;",
         "Note: in this document all solutions are rolled back afterwards, so the sample data stays unchanged."),
    ])
