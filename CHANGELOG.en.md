# Changelog

Every new version of the application gets a short entry here (newest first). The version number is also shown in
*Settings → About*. Česká verze: [CHANGELOG.md](CHANGELOG.md).

## 0.5.7 – 7 Dec 2026

- **Run in the browser with GitHub Codespaces**, no installation: the link in the README creates the environment,
  installs the packages and PostgreSQL, then starts the application and opens it in a new tab.

## 0.5.6 – 7 Dec 2026

- After the start the command line window explains in English and Czech that it must stay open and how the
  application ends.

## 0.5.5 – 7 Dec 2026

- **Closing the browser window ends the application** (within about 15 seconds) and closes the black command line
  window too. Reloading a page or moving between pages does not. Applies to the application on your own computer
  with one user; it can be switched off in `config.toml` (`exit_on_browser_close = false`).

## 0.5.4 – 7 Dec 2026

- The watchdog that stops PostgreSQL after the application closes no longer opens its own empty window.

## 0.5.3 – 7 Dec 2026

- **PostgreSQL always stops** together with the application, also when you close the console window or end the
  application in another way. Before, it could keep running in the background.
- `config.toml` is your own settings: it is made on the first start from the template `config.example.toml` and
  updates do not change it. The wrong settings of versions 0.3.0–0.5.1 are fixed automatically. With one of these
  versions run `start.bat --update` once (they do not look for updates themselves).

## 0.5.2 – 7 Dec 2026

- Fixed: the **browser window opens** again after the start, the application runs on `http://localhost:8080` and
  the start **checks for updates** again. Since version 0.3.0 the shipped `config.toml` switched this off by mistake.

## 0.5.1 – 6 Dec 2026

- Next to **Run** there is a **Reset database** button (your copy gets the original data back); the note that you
  work in your own copy appears when you hover over it.
- The **Run again** button of examples is gone: it only ran the original query on unchanging data, so it showed
  nothing new.

## 0.5.0 – 6 Dec 2026

- **Examples are for PostgreSQL:** query plans show PostgreSQL `EXPLAIN` (highlighted Index Scan), the physical row
  address is `ctid`, the system catalog is read through `information_schema` and `pg_indexes`.
- **Transactions as in PostgreSQL:** in the timeline and in the A/B console a command really **waits for the lock**
  of the other session and finishes after its COMMIT. New demos: a real deadlock, `SELECT … FOR UPDATE`,
  READ COMMITTED vs REPEATABLE READ.
- **Red frame on SQLite:** when the application runs on the fallback SQLite, every example or exercise that behaves
  differently there says what exactly differs.

## 0.4.0 – 6 Dec 2026

- **More users:** in *Settings → More users* the administrator can switch on logins. Whoever switches it on becomes
  the administrator and keeps their progress and databases. Works on Windows and in Docker.
- Every account has a login, an **e-mail** and a password; you can log in with the login or the e-mail. Every
  student has a teacher.
- New role **teacher**: the **My students** menu shows their students and their progress, and lets them add students.
- **Security:** on PostgreSQL the SQL of each user runs under their own role; they cannot change other users' data
  or the teaching database.
- **Docker** runs with PostgreSQL only (inside the image) and also works for yourself (`docker compose up`).
  Backup: `python -m app.backup`.

## 0.3.0 – 6 Dec 2026

- **The application now runs on PostgreSQL**, like the course and the exam. PostgreSQL comes with the
  application: it downloads itself on the first start (about 25 MB) and runs only for the application, on this
  computer. Nothing is installed and your own PostgreSQL installation is not affected. Database messages are in
  English.
- When PostgreSQL cannot start (e.g. offline on the first start), the application runs on SQLite and always says
  why (error code). *Settings → Database* shows the state and has a **Try again** button.
- A new PostgreSQL version in a future update moves your data (My database, example copies) by itself; the
  previous data stay as a backup.

## 0.2.0 – 6 Dec 2026

- **Your own copy of the database for each example and exercise:** what you run in the editor stays between runs
  (the same INSERT run twice fails with a duplicate key, COMMIT really holds). **Reset data** brings the original
  data back.
- **Check** always compares on the original data.
- The session console A/B works in the copy of the example; floating table windows show your copy.
- Settings: overview and deletion of your own copies; the administrator sets the automatic cleanup of unused copies.
- A warning when the application runs from a OneDrive folder.
- New page **About the application** with the authors, contacts and this changelog.

## 0.1.0 – 2–5 Dec 2026 (first version)

- Explanations, examples and exercises: conceptual modelling, relational algebra, SQL (queries, data changes,
  tables, transactions, permissions), normalization, transaction theory and the physical layer.
- SQL and relational algebra editor, exercise checking, translation between SQL and relational algebra, data model
  (ERD) and floating table windows.
- Practice (all exercises, mixed test), Playground, search, favourite pages.
- Local mode for Windows (`start.bat`, updates from GitHub) and web mode with accounts (Docker, NAS).
- SQLite database, PostgreSQL optional; Czech and English; light and dark mode.
