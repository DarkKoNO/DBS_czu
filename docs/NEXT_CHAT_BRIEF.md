# Zadání pro další chat – fáze 7: transakce

Pokračuj v projektu SQL Trainer v tomto adresáři. Obsah se doplňuje po fázích, každá v novém chatu.
Celý plán, soupis prezentací a rozhodnutí s vyučujícím je v `docs/CONTENT_PLAN.md`.

## Nejdřív si přečti
1. `CLAUDE.md`: pravidla projektu a spolupráce.
2. `docs/CONTENT_PLAN.md`: kap. 1–3, kap. 4 „Společné pro všechny fáze“ a „Fáze 7“, kap. 5 (nálezy).
3. `docs/STATUS.md`, `docs/CONTENT.md` – kap. 3 (SQL příklady, **`steps` = scénář dvou relací**, `expect_error`),
   kap. 4 (kvíz).
4. Vzorové stránky: `content/topics/tcl/commit-rollback.yaml` a `savepoint.yaml` (konzole dvou relací, `steps`),
   `content/topics/normalization/functional-dependencies.yaml` (teorie s tabulkami, boxy, kvíz s vysvětlením).
5. Jak funguje konzole dvou relací (`docs/ARCHITECTURE.md`, hledej TCL / `steps`): běží na **dočasné kopii**
   databáze; v SQLite se zamyká celá databáze, takže některé anomálie (dirty read, neopakovatelné čtení) v SQLite
   předvést nejdou. Zjisti, co konzole umí, a kde to nejde, ukaž anomálii **tabulkou rozvrhu** (čas × T1 × T2)
   a napiš, jak se chová PostgreSQL / Oracle.

Pak spusť `python tools/extract_slides.py "Lecture 10"` a prohlédni si obrázky slidů v `data/slides/`
(stavový diagram transakce, rozvrhy a grafy jsou jen jako obrázky).

## Cíl
1. Stránky ve skupině „Teorie transakcí“ (menu už je, stav „připravuje se“):
   - **`acid`**: požadavky na zpracování dat, transakce a její hranice, **stavový diagram transakce**
     (aktivní, částečně potvrzená, potvrzená, chybná, zrušená), vlastnosti ACID každá s příkladem (převod peněz);
     odkaz na stránky TCL (`commit-rollback`, `savepoint`, `autocommit`);
   - **`schedules`**: rozvrh, sériový a **uspořádatelný (serializovatelný)** rozvrh, konfliktní operace,
     **precedenční graf** a test cyklu, ztráta aktualizace, dirty read; řešené příklady rozvrhů ze slidů;
   - **`locking`**: zámky S/X a jejich kompatibilita, legální rozvrh, **2PL a striktní 2PL**, **uváznutí
     (deadlock)**, čekací graf a jeho řešení; ukázka v konzoli dvou relací, kde to jde (`database is locked`,
     `SELECT … FOR UPDATE` v PostgreSQL jen popisem);
   - **`recovery`**: žurnál (log), zápis napřed (WAL), **checkpoint**, obnova po chybě – **REDO / UNDO** na
     časové ose s checkpointem (které transakce se opakují, které ruší);
   - **návrh nové stránky `isolation-levels`** (L10, slide 13–16; **nech schválit**, pak přidej do `menu.yaml`):
     anomálie (dirty read, neopakovatelné čtení, fantom, ztráta aktualizace), úrovně izolace podle SQL standardu
     × PostgreSQL × Oracle × SQLite (tabulka), `SET TRANSACTION ISOLATION LEVEL`.
2. Rozvrhy piš čitelně: tabulka (řádek = krok, sloupce T1, T2, případně hodnota v DB), ne souvislý text.
   Kde pomůže obrázek (stavový diagram, precedenční graf), navrhni, jak ho nakreslit (existující kreslení
   diagramů je pro E-R; nový typ diagramu jen navrhni, nebo použij tabulku / text).
3. „V kostce“, výklad vlastními slovy (slidy jsou heslovité), boxy, u každé stránky **aspoň 5 otázek kvízu**
   (typické: je rozvrh uspořádatelný?, dodržuje T 2PL?, které transakce se při obnově opakují / ruší?,
   která anomálie nastane při dané úrovni izolace?).
4. Pokud by se hodil nový typ cvičení (např. test uspořádatelnosti rozvrhu s automatickou kontrolou), jen ho
   **navrhni** do `docs/CONTENT_PLAN.md` (podobně jako návrh typu `fd` z fáze 6).

## Na konci
- `pytest` (před commitem), kontrola v prohlížeči (světlý i tmavý režim aplikace – přepíná se v Nastavení,
  > 1440 px, úzké okno);
- `docs/STATUS.md` (souhrn + tabulka z `tools/content_report.py`), `docs/CONTENT_PLAN.md` (fáze 7 hotovo),
  případně `docs/CONTENT.md`;
- věcné chyby ve slidech: v obsahu aplikace je rovnou oprav, zapiš do `docs/CONTENT_PLAN.md`, kap. 5, a doplň
  je do dokumentu pro autora slidů [Nesrovnalosti v prezentacích](https://claude.ai/artifact/48uZhPz5FZgw55JHapx3Zj)
  (Claude Doc – upravuje se nástroji pro dokumenty; nová sekce s tabulkou: snímek, co je na snímku, problém,
  návrh opravy, závažnost; aktualizuj úvodní větu a souhrn, nyní 54 nálezů v 11 prezentacích);
  vyučujícímu je vypiš;
- nová tlačítka na stránce jen přes `app/ui/buttons.py` (`st_button`);
- commit a push;
- přepiš tento soubor na zadání **fáze 8** podle `docs/CONTENT_PLAN.md` (staré zadání přesuň do
  `docs/history/2026-12-brief-phase-7.md`).
