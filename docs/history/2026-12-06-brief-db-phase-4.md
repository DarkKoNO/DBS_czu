# Zadání pro další chat

**Stav (6. 12. 2026, verze 0.3.0):** fáze 2 + 3 z `docs/DB_PLAN.md` jsou hotové. Lokálně běží **přibalený
PostgreSQL 19** (`database.engine = "bundled"`, `app/db/bundled.py`), záloha na SQLite s oznámením (E7001–E7012),
přechod na novou hlavní verzi kopií schémat v Pythonu (`app/db/pg_transfer.py`; balíček zonky nemá `pg_dump`).
Fáze 1 je ověřená na PostgreSQL (celý `pytest`, STATUS bod 18 zavřený). Předchozí zadání:
`docs/history/2026-12-06-brief-db-phase-2-3.md`.

Nejdřív přečti `CLAUDE.md`, `docs/DB_PLAN.md` (kap. 2–4 a 6), `docs/STATUS.md` (kap. 3, body 17–21),
`docs/ARCHITECTURE.md` (kap. 4.1, 10) a `docs/OPERATIONS.md` (kap. 2, 3).

## Úkol: fáze 4 z `docs/DB_PLAN.md` – PostgreSQL na NAS

- Služba `postgres` (oficiální image **stejné hlavní verze jako přibalená, tj. 19**) v `docker-compose.yml`
  a `portainer-stack.yml`, svazek s daty, aplikace `SQLTRAINER_DATABASE_ENGINE=postgres` (+ `PG_HOST`, databáze,
  uživatel, heslo z proměnné stacku). Dnes má `Dockerfile` `SQLTRAINER_DATABASE_ENGINE=sqlite` – rozhodnout,
  zda výchozí image zůstane na SQLite a PostgreSQL zapne až stack.
- Uživatel databáze pro aplikaci: vlastník databáze nebo `GRANT CREATE ON DATABASE` (aplikace zakládá schémata).
- Návod v `docs/OPERATIONS.md` a `README.md`: první nasazení, zálohy (`pg_dump` z kontejneru), přechod na novou
  hlavní verzi PostgreSQL na NAS (tady `pg_dump` v kontejneru je), co dělat se stávajícími daty SQLite na NAS.
- Ověřit `docker compose up` lokálně, pokud je Docker k dispozici; jinak aspoň `docker compose config`
  a CI build.
- Před začátkem krátce shrň návrh (služby, proměnné, svazky, migrace dat ze SQLite) a nech ho schválit.

## Rozhodnutí už schválená (neotevírat znovu)
- kopie trvalé pro uživatele a příklad, líně při prvním Spustit; „Zkontrolovat“ nad původními daty;
- úklid časovačem v aplikaci, admin nastaví dny (web 7, lokálně 0); vše v adresáři aplikace; OneDrive jen varováním;
- hlášky PostgreSQL anglicky; externí PostgreSQL beze změny („pokročilé“);
- přibalený PostgreSQL: stahuje aplikace, heslo generované (scram), port 54329 + 54330–54339, záloha na SQLite
  vždy s oznámením; programy v `runtime/`, v cestě s diakritikou v `%LOCALAPPDATA%\SQLTrainer\runtime`;
- přechod na novou hlavní verzi přibaleného PostgreSQL kopií v Pythonu, nepodporované objekty → zůstane stará verze;
- PostgreSQL je hlavní databáze; červená upozornění u příkladů na SQLite (fáze 5); na konci fáze 6 vše znovu
  ověřit na SQLite, přibaleném i „externím“ PostgreSQL.

## Pomůcky
- `python tools/pg_server.py start | stop | env` – přibalený server ručně, vypíše `SQLTRAINER_TEST_PG_*`.
- `SQLTRAINER_TEST_BUNDLED=1 pytest tests/test_bundled.py` – testy se skutečným serverem (stáhne ~50 MB).
- Na tomto PC drží port 8090 jiná instance aplikace; náhled pak přes `sql-trainer-alt` (port 8091).

## Postup
- Po fázi: `pytest` (před commitem; i s PostgreSQL), kontrola, `docs/STATUS.md`, podle změny `ARCHITECTURE.md` /
  `OPERATIONS.md` / `README.md`.
- Mění-li se něco, co uživatel uvidí: nová verze (`app/__init__.py` + `CHANGELOG.md`, `CHANGELOG.en.md`).
- Commit a push na `origin master`.
- Na konci napiš zadání pro fázi 5 do tohoto souboru (staré přesuň do `docs/history/`).
