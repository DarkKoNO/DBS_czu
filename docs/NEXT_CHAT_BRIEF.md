# Zadání pro další chat

**Stav (6. 12. 2026, verze 0.4.0):** fáze 1–4 z `docs/DB_PLAN.md` jsou hotové.
- Lokálně i v Dockeru běží **přibalený PostgreSQL 19**. V Dockeru je to jediná databáze (programy jsou v image,
  bez SQLite). Image je ověřený lokálně v Docker Desktop, na NAS zatím nenasazený.
- **Více uživatelů** se zapíná přepínačem v Nastavení. Kdo ho zapne, stane se administrátorem. Na NAS je vynucené
  přes `mode = web`.
- Účet má e-mail, roli student / učitel / admin a přiřazeného učitele. Učitel vidí menu **Moji studenti**.
- **Oddělení uživatelů v PostgreSQL:** každý uživatel má vlastní přihlašovací roli.

Předchozí zadání: `docs/history/2026-12-06-brief-db-phase-4.md`.

Nejdřív přečti:
- `CLAUDE.md`;
- `docs/DB_PLAN.md`, kap. 5 a 6;
- `docs/STATUS.md`, kap. 3, body 17, 19, 22–25;
- `docs/ARCHITECTURE.md`, kap. 4.1: oddělení rolí. Příklady na PG běží pod rolí uživatele, ne jako administrátor.

## Úkol: fáze 5 z `docs/DB_PLAN.md` – obsah pro PostgreSQL

- `tests/test_examples.py::test_postgres_examples` dnes padá na transakčních scénářích (`prep.result` je `None`).
  Scénáře (`ex.steps` → `prep.timeline`) přeskoč nebo ověř zvlášť.
- Scénáře, které se na PG chovají jinak:
  - `lock-immediate`: `BEGIN IMMEDIATE` je jen v SQLite;
  - `sch-interleaved`: PG zamyká řádky, SQLite celou DB;
  - `tx-ddl`: DDL se v PG vrací ROLLBACKem.

  Doplň variantu pro PG, nebo použij `engines` a uprav text.
- Projdi příklady `[sqlite]` (EXPLAIN QUERY PLAN, ROWID…) a tam, kde to dává smysl, doplň variantu pro PG. Projdi
  i příklady `[postgres]`.
- **Červený rámeček na SQLite:** příklad nebo cvičení, které se na SQLite chová jinak než na PostgreSQL, dostane
  výrazné upozornění, co se liší. Upozornění je dvojjazyčné, v novém poli YAML. Test hlídá, že každý příklad
  omezený na jeden engine má rozdíl popsaný.
- Pozor na oddělení rolí: příklady DCL (`users-roles`, `grant-revoke`, `dcl-setup`) a `catalog` běží na PG pod
  rolí bez CREATEROLE. Ověř, co v kopii projde, a podle toho uprav text nebo `engines`.
- Před začátkem krátce shrň návrh (formát pole v YAML, vzhled rámečku, seznam dotčených stránek) a nech ho schválit.

## Rozhodnutí už schválená (neotevírat znovu)
- **Kopie příkladů:**
  - trvalé pro uživatele a příklad, vznikají líně při prvním Spustit;
  - „Zkontrolovat“ běží nad původními daty;
  - úklid časovačem; výchozí počet dní je 7 s více uživateli a 0 s jedním.
- **PostgreSQL je hlavní databáze:**
  - hlášky PostgreSQL jsou anglicky;
  - přibalený server lokálně i v Dockeru;
  - SQLite jen jako záloha na Windows, vždy s oznámením;
  - externí PostgreSQL je „pokročilé“.
- **Jeden uživatel je výchozí, více uživatelů přepínačem:**
  - e-mail je povinný;
  - učitel zakládá své studenty;
  - Docker pro sebe = jeden uživatel, port jen na 127.0.0.1.
- Na konci fáze 6 vše znovu ověřit na SQLite, přibaleném i „externím“ PostgreSQL.

## Pomůcky
- `python tools/pg_server.py start | stop | env`: ruční start a stop přibaleného serveru. `env` vypíše
  `SQLTRAINER_TEST_PG_*` pro testy.
- `pytest` s `SQLTRAINER_TEST_PG_*` spustí testy i na PostgreSQL, včetně `tests/test_pg_isolation.py`.
- `docker compose up -d --build`: lokální test image (Docker Desktop).

## Postup
1. Spusť `pytest` na SQLite i na PG, a to před commitem.
2. Zkontroluj aplikaci v prohlížeči.
3. Aktualizuj `docs/STATUS.md`.
4. Mění-li se něco, co uživatel uvidí: nová verze (`app/__init__.py` + `CHANGELOG.md`, `CHANGELOG.en.md`).
5. Commit a push na `origin master`.
6. Na konci napiš zadání pro fázi 6 do tohoto souboru a staré přesuň do `docs/history/`.
