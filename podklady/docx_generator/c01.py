from lib import *


def chapter_legend():
    h1("1  How to Read This Document")
    p("This document explains the SQL language step by step, from the very first query to creating tables, users and permissions. It follows Lectures 6, 7 and 8 and adds a few topics that help you understand the rest.")
    p("Every topic is explained in the same way:")
    bullets([
        "a short explanation in plain words,",
        "a **task** – what we want to find out,",
        "the **source table** (the data we start with),",
        "the **SQL command** that solves the task,",
        "the **result table** that the database returns.",
    ], numbered=True)
    p("All result tables in this document were produced by really running the commands in **PostgreSQL** on the sample database described in Chapter 3. You can create the same database on your computer with the script in **Appendix A** and try everything yourself.")

    h2("Colours used in the tables")
    p("Colours connect the SQL command with the rows in the tables, so you can see what each part of the command does:")
    table(["Colour", "Meaning"], [
        ["green", "row that passes the condition (it will be in the result)"],
        ["red, crossed out", "row that does not pass the condition (it is removed)"],
        ["yellow", "a value that is new, changed or important"],
        ["blue / orange / purple / teal", "rows that belong to the same group (GROUP BY) or the same duplicate"],
        ["NULL (grey italics)", "missing value – the cell is empty"],
    ], rowfill=["g", "r", "y", "b", None], strike=[1], caption="Legend")
    p("The same colour can also appear inside a SQL command: for example, the part of the command highlighted in [g]green[/g] is the condition that selects the green rows.")

    h2("Coloured boxes")
    callout("remember", None, "The most important rule of the section. Learn this.")
    callout("warning", None, "A typical mistake that students (and programmers) make.")
    callout("oracle", None, "Where Oracle Database works differently from PostgreSQL.")
    callout("tip", None, "Practical advice that makes your work easier.")

    h2("How SQL commands are written here")
    bullets([
        "SQL **keywords** (`SELECT`, `FROM`, `WHERE` …) are written in capital letters. This is only a habit – SQL does not care about upper or lower case in keywords and names.",
        "Names of tables and columns are written in lower case, e.g. `movie`, `name_m`.",
        "Every command ends with a semicolon `;`.",
        "Text values are written in single quotes: `'Frič M.'`. Numbers are written without quotes: `1939`.",
        "A comment starts with two dashes `--` (no space between them) and continues to the end of the line. The database ignores it.",
    ])


def chapter_sql():
    h1("2  What Is SQL?")
    p("**SQL** (Structured Query Language) is the language we use to talk to a relational database. With SQL we can ask questions (\"Which movies were made in 1939?\"), add and change data, create tables and decide who may do what.")
    h2("SQL says WHAT, not HOW")
    p("SQL is a **declarative** language. You describe **what** result you want, not **how** the computer should find it. The database itself (its ~optimizer~) decides the fastest way to get the result.")
    callout("idea", None,
            "Imagine a library. In SQL you say: \"Bring me all books by Karel Čapek.\" You do not say: \"Go to shelf 3, start from the left, look at every book …\". The librarian (the database) knows the best way.")
    p("SQL commands look like simple English sentences:")
    code("SELECT name_m FROM movie WHERE year = 1939;")
    p("Read it as: \"**Select** the movie names **from** the table movie **where** the year is 1939.\"")

    h2("Basic properties of SQL")
    bullets([
        "**Easy to read** – a command can be split into several lines and indented. Spaces and new lines do not change the meaning.",
        "**Keywords and names are not case-sensitive** – `SELECT`, `select` and `Select` are the same; `MOVIE` and `movie` are the same table.",
        "**Text values ARE case-sensitive** – `'Praha'` is not the same as `'PRAHA'` (in PostgreSQL and Oracle; MySQL ignores the case by default).",
        "**SQL is a standard** – ISO/ANSI standards from 1986, 1989, 1992, 1999, 2003, 2006, 2008, 2011, 2016 and 2023. Each new standard adds features (objects, XML, JSON, …). SQL-92 was the last \"purely relational\" standard.",
        "**Every database product has its own dialect** – PostgreSQL, Oracle, MySQL, Microsoft SQL Server all follow the standard, but each has small differences. In this document we use PostgreSQL and show Oracle differences in purple boxes.",
    ])

    h2("The parts (sublanguages) of SQL")
    p("SQL commands are divided into groups according to what they do:")
    table(["Part", "Full name", "What it does", "Commands"], [
        ["DQL / DML", "Data Query / Manipulation Language", "reads and changes data in tables", "SELECT, INSERT, UPDATE, DELETE, MERGE"],
        ["DDL", "Data Definition Language", "creates and changes database objects (tables, views, indexes, …) and integrity constraints", "CREATE, ALTER, DROP"],
        ["DCL", "Data Control Language", "manages users, roles and permissions", "GRANT, REVOKE"],
        ["TCL", "Transaction Control Language", "confirms or cancels groups of changes", "COMMIT, ROLLBACK, SAVEPOINT"],
    ], colw=[1300, 2500, 3300, 2600], caption="SQL sublanguages")
    p("Sometimes `SELECT` alone is called **DQL** (Data Query Language), because it only reads data. In this course we simply count it as a part of DML.")
    p("Besides these, databases have a **data dictionary** (system catalog – Chapter 20) and a procedural language for stored procedures, functions and triggers (PL/pgSQL in PostgreSQL, PL/SQL in Oracle).")


def chapter_db():
    h1("3  Our Sample Database")
    p("All examples use one small database of a **cinema and video rental** business. It is the same schema that is used in the lectures. Underlined attributes in the lecture form the primary key – here they are marked with **PK**, and foreign keys with **FK**.")
    table(["Table", "Columns", "Meaning"], [
        ["cinema", "name_c (PK), address, manager_name", "cinemas"],
        ["movie", "name_m (PK), director, year", "movies"],
        ["customer", "customer_n (PK), name, address", "customers of the video rental"],
        ["employee", "personal_n (PK), birth_number, address, name, salary", "employees; foreign employees have no Czech birth number (NULL)"],
        ["actor", "actor_n (PK), name, address, specialization", "actors"],
        ["copy", "copy_n (PK), name_m (FK → movie)", "physical copies (DVDs) of movies"],
        ["rental", "copy_n (FK), personal_n (FK), customer_n (FK), price, date_r", "rentals: which copy, which employee rented it, to which customer, for what price; date_r = return date (NULL = not returned yet)"],
        ["reservation", "name_m (FK), customer_n (FK)", "customers' reservations of movies"],
        ["performance", "name_c (FK), name_m (FK), perf_date", "which cinema shows which movie on which day"],
        ["movie_cast", "name_m (FK), actor_n (FK), role", "which actor plays in which movie"],
    ], colw=[1500, 4500, 3700], caption="Tables of the sample database")
    callout("remember", "Small changes against the lecture",
            ["The table `Cast` is called `movie_cast`, because `CAST` is an SQL keyword (a function that converts data types).",
             "The column `date` in Performance is called `perf_date` – `DATE` is a data type, and using type names as column names only causes confusion.",
             "The rest of the lecture schema is unchanged. The data in the tables is invented for practice."])

    h2("The data")
    p("Here are all the tables with all their rows. Come back to this page whenever you want to check a result \"by hand\".")
    for t, order in [("movie", "year, name_m"), ("cinema", "name_c"), ("performance", "name_c, perf_date, name_m"),
                     ("copy", "copy_n"), ("rental", "copy_n"), ("customer", "customer_n"), ("reservation", "customer_n, name_m"),
                     ("employee", "personal_n"), ("actor", "actor_n"), ("movie_cast", "name_m, actor_n")]:
        result(f"SELECT * FROM {t} ORDER BY {order};", caption=f"Table {t}")
