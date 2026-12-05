# Zadání pro další chat – fáze 5: převod E-R modelu na relace

Pokračuj v projektu SQL Trainer v tomto adresáři. Obsah se doplňuje po fázích, každá v novém chatu.
Celý plán, soupis prezentací a rozhodnutí s vyučujícím je v `docs/CONTENT_PLAN.md`.

## Nejdřív si přečti
1. `CLAUDE.md`: pravidla projektu a spolupráce.
2. `docs/CONTENT_PLAN.md`: kap. 1–3, kap. 4 „Společné pro všechny fáze“ a „Fáze 5“, kap. 5 (nálezy).
3. `docs/STATUS.md`, `docs/CONTENT.md` – kap. 3 (SQL příklady, `engines`, `stored_result`), kap. 4a (diagramy),
   formát kvízu.
4. Vzorové stránky: `content/topics/modeling/er-cardinality.yaml` a `er-weak-isa.yaml` (diagramy, na které má
   převod navázat: 1:1, 1:N, M:N, rekurze, slabá entita, ISA s obloukem XOR, smyčky) a SQL stránky
   `content/topics/ddl/create-table.yaml`, `constraints.yaml`, `foreign-keys.yaml` (jak se píšou spustitelné DDL
   příklady).

Pak spusť `python tools/extract_slides.py "Lecture 5"`, `"Lab 5"`, `"LAB 7"` a `"MidTermTest"` a prohlédni si
obrázky slidů v `data/slides/`.

## Cíl
1. **`er-to-relational`** (L5 slide 10–26, Lab 5, MidTerm slide 3, Lab 7 slide 2):
   - postup převodu; zápis `R(a, b, c)` s podtrženým klíčem a `R[a] ⊆ S[b]` pro cizí klíč;
   - každý případ s diagramem **před** (`{{er:…}}`) a relacemi + SQL **po**: silná entita, 1:1 (3 varianty
     parciality), 1:N (2 varianty), rekurzivní vztah, M:N (silná / slabá entita), slabá entita, ISA (varianty
     a jejich výhody), migrace složeného klíče, smyčky;
   - DDL příklady **spustitelné** (SQL karty `CREATE TABLE`, výsledek ověřitelný v katalogu), odkazy na
     `create-table`, `constraints`, `foreign-keys`;
   - Lab 5 (Person, Driver–Car, Zoo, Cinema–Program, Badge–Name–Testing, Hotels, Bank) jako řešené příklady,
     MidTerm slide 3 (Region–Place–Rabbit), praktické rady z Lab 7 (rezervovaná slova, krátké názvy klíčů);
   - „V kostce“, výklad vlastními slovy, boxy, aspoň 5 otázek kvízu.
2. Pokud je stránka moc dlouhá, **navrhni rozdělení na dvě** a nech schválit (menu `content/menu.yaml`).
3. Pokud by se hodilo kreslit diagram relačního schématu přímo v obsahu (tabulky s `P`/`F`), zvaž využití
   stávajícího ERD (`app/ui/erd.py`) nebo rozšíření `app/static/cm.js` – nejdřív navrhni.

## Na konci
- `pytest`, kontrola v prohlížeči (světlý i tmavý režim, > 1440 px, úzké okno);
- `docs/STATUS.md` (souhrn + tabulka z `tools/content_report.py`), případně `docs/CONTENT.md`;
- věcné chyby ve slidech: v obsahu aplikace je rovnou oprav, zapiš do `docs/CONTENT_PLAN.md`, kap. 5, a doplň
  je do dokumentu pro autora slidů [Nesrovnalosti v prezentacích](https://claude.ai/artifact/48uZhPz5FZgw55JHapx3Zj)
  (tabulka: snímek, co je na snímku, problém, návrh opravy, závažnost; aktualizuj úvodní větu a souhrn);
  vyučujícímu je vypiš;
- nová tlačítka na stránce jen přes `app/ui/buttons.py` (`st_button`);
- commit a push;
- přepiš tento soubor na zadání **fáze 6** podle `docs/CONTENT_PLAN.md` (staré zadání přesuň do `docs/history/`).
