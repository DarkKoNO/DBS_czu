# Zadání pro další chat

**Stav (6. 12. 2026):** obsah (fáze 1–8) je hotový. Schválený další krok je **`docs/DB_PLAN.md`**: vlastní
trvalé kopie databáze pro příklady a cvičení, přibalený PostgreSQL lokálně (SQLite jen jako záloha),
přechod na nové verze PostgreSQL, PostgreSQL na NAS a úprava obsahu pro PostgreSQL. Předchozí zadání
jsou v `docs/history/` (nevyřízené náměty z minula: `2026-12-05-brief-after-content.md`).

Nejdřív přečti `CLAUDE.md`, `docs/DB_PLAN.md`, `docs/STATUS.md` (kap. 3) a `docs/ARCHITECTURE.md`
(kap. 4.1 Engine a sandboxy).

## Úkol

Postupuj po fázích z `docs/DB_PLAN.md`: **1 → 2 + 3 → 4 → 5 → 6** (6 = závěrečné ověření na SQLite, přibaleném i externím PostgreSQL). Začni fází 1.
- Před každou fází krátce shrň technický návrh (hlavně změny rozhraní `Engine`, nová nastavení, nové chybové
  kódy) a nech ho schválit; drobnosti rozhodni sám a napiš, co jsi zvolil.
- Rozhodnutí už schválená (neotevírat znovu): kopie trvalé pro uživatele a příklad, líně při prvním Spustit;
  „Zkontrolovat“ nad původními daty; úklid časovačem v aplikaci, admin nastaví dny (web 7, lokálně 0);
  vše v adresáři aplikace (`data/` = uživatelská data, `runtime/` = programy); OneDrive jen varováním;
  hlášky PostgreSQL anglicky; port 54329 s náhradními 54330–54339 a záloha na SQLite vždy s oznámením;
  externí PostgreSQL beze změny („pokročilé“).

## Postup
- Větší krok nejdřív navrhni a nech schválit.
- Po každé fázi: `pytest` (před commitem; s PostgreSQL přes `SQLTRAINER_TEST_PG_*`, jakmile bude přibalený
  server), kontrola v prohlížeči (světlý i tmavý režim, > 1440 px), `docs/STATUS.md` a podle změny
  `ARCHITECTURE.md` / `OPERATIONS.md` / `CONTENT.md`, commit a push na `origin master`.
