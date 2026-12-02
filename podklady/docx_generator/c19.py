from lib import *

SETUP = """CREATE ROLE cinema_readers NOLOGIN;
CREATE ROLE cinema_staff NOLOGIN;
CREATE USER novak WITH PASSWORD 'Change.Me.123';
CREATE USER svoboda WITH PASSWORD 'Change.Me.456';
GRANT cinema_readers TO novak;
GRANT cinema_staff TO svoboda;
GRANT CONNECT ON DATABASE cinema TO cinema_readers, cinema_staff;
GRANT USAGE ON SCHEMA public TO cinema_readers, cinema_staff;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO cinema_readers, cinema_staff;
GRANT INSERT, UPDATE, DELETE ON rental, reservation TO cinema_staff;
"""


def build():
    h1("19  Users, Roles and Permissions (DCL)")
    p("A database is used by many people and applications. Not everybody should be allowed to do everything: a student may read the movies, a cashier may add rentals, only the administrator may create tables. **DCL** (Data Control Language) manages these permissions with two commands: `GRANT` (give) and `REVOKE` (take away).")

    h2("19.1  Basic terms")
    table(["Term", "Meaning"], [
        ["user", "an account that can log in to the database server (in PostgreSQL: a role with the LOGIN attribute)"],
        ["role", "a named group of permissions. Roles are given to users – instead of giving 20 permissions to 50 users, you give them to one role and the role to the users"],
        ["owner", "the user who created an object (table, view, …). The owner can do anything with it and can give permissions to others"],
        ["privilege (permission)", "the right to do one action with one object, e.g. SELECT on the table movie"],
        ["schema", "a \"folder\" for objects inside a database. In PostgreSQL every database has the schema `public`"],
        ["PUBLIC", "a special group that means \"all users\""],
    ], colw=[2400, 7300], caption="Users and permissions – terms")
    p("Privileges that can be granted on objects (depending on the object type):")
    table(["Privilege", "Allows"], [
        ["SELECT", "reading rows"], ["INSERT", "adding rows"], ["UPDATE", "changing rows (can be limited to some columns)"],
        ["DELETE", "deleting rows"], ["REFERENCES", "creating a foreign key that points to the table"],
        ["TRIGGER", "creating triggers on the table"], ["EXECUTE", "running a function or procedure"],
        ["USAGE", "using a schema, a sequence, …"], ["CONNECT", "connecting to a database"],
        ["CREATE", "creating objects in a database or schema"], ["ALL PRIVILEGES", "everything above that applies to the object"],
    ], colw=[2400, 7300], caption="Object privileges (PostgreSQL)")

    h2("19.2  GRANT and REVOKE")
    code("""GRANT privilege [, ...] ON object TO user_or_role [, ...] [WITH GRANT OPTION];
REVOKE privilege [, ...] ON object FROM user_or_role [, ...];""", title="Syntax")
    code("""GRANT SELECT ON movie TO novak;               -- novak may read movies
GRANT SELECT, INSERT ON rental TO svoboda;     -- svoboda may read and add rentals
GRANT UPDATE (price) ON rental TO svoboda;     -- may change only the column price
GRANT SELECT ON movie TO PUBLIC;               -- everybody may read movies
GRANT ALL PRIVILEGES ON movie TO admin_user;   -- everything
REVOKE INSERT ON rental FROM svoboda;          -- take back the right to insert""")
    p("`WITH GRANT OPTION` allows the user to pass the privilege on to other users.")

    h2("19.3  Example: setting up a database for a team (step by step)")
    p("A typical task: we have the database `cinema` and we want **two kinds of users** – **readers** (may only read everything) and **staff** (may read everything and also work with rentals and reservations). Nobody except the administrator may change the structure of tables. All commands below are run by the administrator (the superuser `postgres`, or the owner of the database).")
    p("**Step 1 – create the database** (if it does not exist yet). The owner gets full rights to it:")
    code("CREATE DATABASE cinema;\n-- optionally with an owner:  CREATE DATABASE cinema OWNER cinema_admin;")
    p("**Step 2 – create roles for groups of users.** `NOLOGIN` means the role is only a group – nobody can log in as \"cinema_readers\":")
    code("CREATE ROLE cinema_readers NOLOGIN;\nCREATE ROLE cinema_staff   NOLOGIN;")
    p("**Step 3 – create users** (roles that can log in) and put them into the groups:")
    code("-- CREATE USER = CREATE ROLE ... LOGIN\nCREATE USER novak   WITH PASSWORD 'Change.Me.123';\nCREATE USER svoboda WITH PASSWORD 'Change.Me.456';\n\nGRANT cinema_readers TO novak;      -- novak is a reader\nGRANT cinema_staff   TO svoboda;    -- svoboda is staff")
    p("**Step 4 – allow the groups to connect to the database and to use the schema.** Without these two privileges the user cannot reach any table, even if he has SELECT on it:")
    code("GRANT CONNECT ON DATABASE cinema    TO cinema_readers, cinema_staff;\nGRANT USAGE   ON SCHEMA public       TO cinema_readers, cinema_staff;")
    p("**Step 5 – give privileges on tables:**")
    code("GRANT SELECT ON ALL TABLES IN SCHEMA public TO cinema_readers, cinema_staff;\nGRANT INSERT, UPDATE, DELETE ON rental, reservation TO cinema_staff;")
    p("**Step 6 – privileges for tables created in the future.** `ON ALL TABLES` affects only tables that exist **now**. For new tables we set default privileges:")
    code("ALTER DEFAULT PRIVILEGES IN SCHEMA public\n    GRANT SELECT ON TABLES TO cinema_readers, cinema_staff;")
    p("**Step 7 – test it.** The administrator can temporarily act as another user with `SET ROLE`:")
    code("SET ROLE novak;\nSELECT COUNT(*) FROM movie;                                -- works")
    result(SETUP + "SET ROLE novak; SELECT COUNT(*) FROM movie;", caption="Result")
    code("INSERT INTO reservation VALUES ('Nevinná', 101);  -- novak is only a reader")
    error_box(SETUP + "SET ROLE novak; INSERT INTO reservation VALUES ('Nevinná', 101);")
    code("SET ROLE svoboda;\nINSERT INTO reservation VALUES ('Nevinná', 101);  -- works, svoboda is staff\nDELETE FROM movie WHERE name_m = 'Nevinná';  -- staff may not delete movies")
    error_box(SETUP + "SET ROLE svoboda; INSERT INTO reservation VALUES ('Nevinná', 101); DELETE FROM movie WHERE name_m = 'Nevinná';")
    code("RESET ROLE;    -- back to the administrator")
    p("**Step 8 – check who has which privileges:**")
    code("SELECT grantee, table_name, privilege_type\nFROM information_schema.role_table_grants\nWHERE grantee = 'cinema_staff' AND table_name IN ('rental', 'movie')\nORDER BY table_name, privilege_type;")
    result(SETUP + "SELECT grantee, table_name, privilege_type FROM information_schema.role_table_grants WHERE grantee = 'cinema_staff' AND table_name IN ('rental', 'movie') ORDER BY table_name, privilege_type;")
    p("In the `psql` console you can also use `\\dp table_name` (privileges) and `\\du` (users and roles).")
    p("**Step 9 – taking privileges away and removing a user:**")
    code("REVOKE DELETE ON rental FROM cinema_staff;      -- staff may no longer delete rentals\nREVOKE cinema_staff FROM svoboda;               -- svoboda is no longer staff\nDROP USER svoboda;                              -- remove the user")
    callout("remember", "Good practice",
            ["**Least privilege** – give each user only what he really needs.",
             "Give privileges to **roles**, not to individual users. A new colleague then needs only one command: `GRANT cinema_staff TO new_user;`.",
             "Applications should log in with their own user that has only DML privileges – never as the superuser or the owner of the tables.",
             "Hide sensitive columns (salaries, birth numbers) with a **view** and grant SELECT on the view instead of the table (Chapter 16).",
             "Never put real passwords into scripts that you share."])
    callout("oracle", "Users and schemas in Oracle",
            ["In Oracle a **user is also a schema**: the user `NOVAK` owns the schema `NOVAK`, and his tables are `NOVAK.MOVIE`, … Other users must write the schema name: `SELECT * FROM novak.movie`.",
             "Creating a user: `CREATE USER novak IDENTIFIED BY \"Change.Me.123\";` and to be able to log in he needs a system privilege: `GRANT CREATE SESSION TO novak;`.",
             "Oracle distinguishes **system privileges** (CREATE TABLE, CREATE SESSION, …) and **object privileges** (SELECT ON …).",
             "Granting: `GRANT SELECT ON l_movie TO xnovakj3;`, `GRANT ALL PRIVILEGES ON l_movie TO PUBLIC;`, `REVOKE INSERT ON movie FROM xnovakj3;`."])
    callout("warning", "PostgreSQL 15 and newer",
            "Since PostgreSQL 15, ordinary users may **not create tables** in the schema `public` by default. If students should create their own tables, give them their own schema: `CREATE SCHEMA novak AUTHORIZATION novak;`.")

    h2("19.4  The whole setup as one script")
    code("""-- run as the administrator (e.g. postgres)
CREATE DATABASE cinema;
\\c cinema                                   -- psql: connect to the new database
-- (create the tables here – Appendix A)

CREATE ROLE cinema_readers NOLOGIN;
CREATE ROLE cinema_staff   NOLOGIN;

CREATE USER novak   WITH PASSWORD 'Change.Me.123';
CREATE USER svoboda WITH PASSWORD 'Change.Me.456';
GRANT cinema_readers TO novak;
GRANT cinema_staff   TO svoboda;

GRANT CONNECT ON DATABASE cinema TO cinema_readers, cinema_staff;
GRANT USAGE   ON SCHEMA public   TO cinema_readers, cinema_staff;

GRANT SELECT ON ALL TABLES IN SCHEMA public TO cinema_readers, cinema_staff;
GRANT INSERT, UPDATE, DELETE ON rental, reservation TO cinema_staff;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT ON TABLES TO cinema_readers, cinema_staff;""", title="Basic setup of users and permissions (PostgreSQL)")
