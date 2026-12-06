# Zadání pro další chat

**Stav (6. 12. 2026, verze 0.2.0):** fáze 1 z `docs/DB_PLAN.md` je hotová (vlastní trvalé kopie DB pro příklady
a cvičení, úklid, kódy E6001–E6007) a ověřená na **SQLite**. Na PostgreSQL je kód napsaný, ale **neověřený**
(`tests/test_copies.py` se bez serveru přeskočí, STATUS bod 18). Přibyla stránka *O aplikaci* a seznam změn
(`CHANGELOG.md`, `CHANGELOG.en.md`). Předchozí zadání: `docs/history/2026-12-06-brief-db-phase-1.md`.

Nejdřív přečti `CLAUDE.md`, `docs/DB_PLAN.md` (hlavně kap. 2 a 3, kap. 6), `docs/STATUS.md` (kap. 3)
a `docs/ARCHITECTURE.md` (kap. 4.1).

## Úkol: fáze 2 + 3 z `docs/DB_PLAN.md`

Přibalený PostgreSQL lokálně (zonky embedded-postgres-binaries z Maven Central, `runtime/` + `data/postgres/`,
port 54329 s náhradními 54330–54339, záloha na SQLite vždy s oznámením) a přechod na novou verzi PostgreSQL.
- Před začátkem krátce shrň technický návrh (nový režim `database.engine`, kdo stahuje – `start.py` nebo aplikace,
  změny rozhraní, nová nastavení, nové chybové kódy) a nech ho schválit.
- **Stažení balíčku z Maven Central je schválené** (pro tuto fázi, včetně ověření SHA-1).
- **Jako první krok po zprovoznění serveru ověř fázi 1 na PostgreSQL:** celý `pytest` s `SQLTRAINER_TEST_PG_*`
  namířenými na přibalený server, hlavně `tests/test_copies.py`; nalezené chyby oprav a zavři STATUS bod 18.
- Ověř cestu s diakritikou a mezerami (tento projekt je v `…\OneDrive - CZU v Praze\…\Databáze_SQL`).

## Rozhodnutí už schválená (neotevírat znovu)
- kopie trvalé pro uživatele a příklad, líně při prvním Spustit; „Zkontrolovat“ nad původními daty;
- úklid časovačem v aplikaci, admin nastaví dny (web 7, lokálně 0); vše v adresáři aplikace
  (`data/` = uživatelská data, `runtime/` = programy); OneDrive jen varováním;
- hlášky PostgreSQL anglicky; port 54329 s náhradními 54330–54339 a záloha na SQLite vždy s oznámením;
- externí PostgreSQL beze změny („pokročilé“);
- PostgreSQL je hlavní databáze; na SQLite dostanou příklady, které se chovají jinak, výrazné červené upozornění
  s popisem rozdílu (fáze 5); na konci fáze 6 vše znovu ověřit na SQLite, přibaleném i „externím“ PostgreSQL.

## Postup
- Po fázi: `pytest` (před commitem; i s PostgreSQL), kontrola v prohlížeči (světlý i tmavý režim, > 1440 px),
  `docs/STATUS.md`, podle změny `ARCHITECTURE.md` / `OPERATIONS.md` / `README.md`.
- Nová verze **0.3.0**: `app/__init__.py` + záznam v `CHANGELOG.md` a `CHANGELOG.en.md` (krátce, pro studenty).
- Commit a push na `origin master`.
- Na konci napiš zadání pro fázi 4 do tohoto souboru (staré přesuň do `docs/history/`).
