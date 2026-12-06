# Zadání pro další chat

**Stav (6. 12. 2026, verze 0.5.0):** fáze 1–6 z `docs/DB_PLAN.md` jsou hotové (fáze 6 v automatické části).
- **PostgreSQL je hlavní databáze.** Příklady, scénáře transakcí a plány dotazů platí pro PostgreSQL. Na SQLite
  (záloha) má každý rozdílný příklad / cvičení **červený rámeček** (blok `sqlite:` v YAML, `docs/CONTENT.md`).
- Scénáře A/B na PostgreSQL opravdu čekají na zámek (časová osa: „čekal, dokončeno po kroku n“), konzole A/B
  čeká až 30 s.
- Testy běží na **SQLite, přibaleném i externím PostgreSQL** (`any_engine` v `tests/conftest.py`,
  `tests/test_engines.py`).

Předchozí zadání: `docs/history/2026-12-06-brief-db-phase-5.md`.

Nejdřív přečti:
- `CLAUDE.md`;
- `docs/STATUS.md`, kap. 2 (poslední dvě položky) a kap. 3;
- `docs/DB_PLAN.md`, kap. 6.

## Úkol: podle výsledku závěrečného testování vyučujícího

Vyučující sám nasadí aplikaci na NAS (Portainer, `portainer-stack.yml`) a projde ji. Další chat zpracuje jeho
nálezy. Co ještě nikdo neověřil:
- **externí PostgreSQL v prohlížeči** (Nastavení → Databáze → externí PostgreSQL → Otestovat, Inicializovat,
  Použít; pak zpět na přibalený). Automaticky pokryto v `test_engines.py`;
- **NAS:** start image, přihlášení, více uživatelů, učitel a studenti, záloha (`python -m app.backup`), konzole
  A/B s čekáním na zámek přes síť (reverse proxy nesmí websocket utnout dřív než za 30 s);
- otevřené body v `docs/STATUS.md`, kap. 3: 7 (mobil), 8 (IP za proxy), 22 (`pg_transfer` jako superuser),
  26 (rozpoznání čekajícího kroku podle času).

## Rozhodnutí už schválená (neotevírat znovu)
- Kopie příkladů trvalé pro uživatele a příklad; „Zkontrolovat“ nad původními daty; úklid časovačem.
- PostgreSQL je hlavní databáze, přibalený lokálně i v Dockeru; SQLite jen záloha na Windows, vždy s oznámením
  a červenými rámečky; externí PostgreSQL je „pokročilé“.
- Jeden uživatel výchozí, více uživatelů přepínačem; učitel zakládá své studenty.

## Rozhodnutí z fáze 5 udělaná bez předchozího schválení (vyučující je může změnit)
- formát bloku `sqlite:` (`diff` povinné, jinak volitelné náhrady SQL / kroků / řešení / textů);
- vzhled: červený rámeček jen na SQLite, na PostgreSQL neutrální poznámka u příkladů „jen SQLite“;
- scénáře: hlavní kroky jsou PostgreSQL, kroky SQLite v `sqlite.steps`; skutečné čekání na zámek;
- `ANALYZE` po nahrání dat (stabilní plány) a `SET enable_seqscan = off` ve dvou ukázkách indexů (malá tabulka).

## Pomůcky
- `python tools/pg_server.py start | stop | env`: přibalený server; `env` vypíše `SQLTRAINER_TEST_PG_*`.
- `pytest` s `SQLTRAINER_TEST_PG_*` = všechny tři databáze (asi 5 minut), bez nich jen SQLite.
- Náhledy v `.claude/launch.json`: `sql-trainer` (přibalený PG, 8090), `sql-trainer-web` (8092),
  `sql-trainer-sqlite` (SQLite, 8093 – červené rámečky).

## Postup
1. `pytest` na SQLite i na PG, a to před commitem.
2. Kontrola v prohlížeči (světlý i tmavý režim, > 1440 px).
3. Aktualizuj `docs/STATUS.md`; při viditelné změně nová verze + `CHANGELOG.md`, `CHANGELOG.en.md`.
4. Commit a push na `origin master`.
5. Na konci napiš další zadání sem a toto přesuň do `docs/history/`.
