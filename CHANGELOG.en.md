# Changelog

Every new version of the application gets a short entry here (newest first). The version number is also shown in
*Settings → About*. Česká verze: [CHANGELOG.md](CHANGELOG.md).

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
