# Zadání pro další chat – fáze 4: kardinalita, slabé entity, ISA

Pokračuj v projektu SQL Trainer v tomto adresáři. Obsah se doplňuje po fázích, každá v novém chatu.
Celý plán, soupis prezentací a rozhodnutí s vyučujícím je v `docs/CONTENT_PLAN.md`.

## Nejdřív si přečti
1. `CLAUDE.md`: pravidla projektu a spolupráce.
2. `docs/CONTENT_PLAN.md`: kap. 1–3, kap. 4 „Společné pro všechny fáze“ a „Fáze 4“, kap. 5 (nálezy v Lecture 2).
3. `docs/STATUS.md`, `docs/CONTENT.md` – hlavně **kap. 4a Konceptuální diagram** (`diagrams:`, `{{er:id}}`,
   notace `barker` / `ie` / `uml` / `chen`, ISA, XOR, identifikační vztah) a formát kvízu.
4. Vzorová stránka: `content/topics/modeling/er-model.yaml` (diagramy, srovnání notací, kvíz s diagramem).

Pak spusť `python tools/extract_slides.py "Lecture 2"`, `"Lab 1"`, `"Lab2"` a `"MidTermTest"` a prohlédni si
obrázky slidů v `data/slides/` (notace je jen na obrázcích).

## Cíl
1. **`er-cardinality`** (L2 slide 13–18, 21–24; Lab 1 slide 10, 14–15; Lab 2 slide 6–7, 8–11): kardinalita 1:1,
   1:N, M:N, parcialita (povinné / nepovinné členství), čtení vztahu větou, různé notace (navázat na `er-model`),
   „jak inicializovat DB s povinným členstvím na obou stranách“, atributy vztahu, rozklad M:N (silná entita ×
   identifikační závislost), rekurzivní vztah. Zadání z labů (knihovna, autopůjčovna, DUNA, pacient–pokoj,
   videopůjčovna, rozvrh) jako řešené příklady s diagramem.
2. **`er-weak-isa`** (L2 slide 19–20, 25–27; Lab 2 slide 2–5; MidTerm slide 2): slabá entita (obě situace),
   ISA × role (Person–Teacher/Student), XOR, smyčky (Zebra, Shop) a dodatečná IO, ZOO z MidTermu.
3. U každé stránky „V kostce“, výklad vlastními slovy, boxy, aspoň 5 otázek kvízu (s diagramem v otázce, kde
   to dává smysl).
4. Pokud kreslení diagramu něco neumí (např. popisek ve dvou řádcích, víc vztahů mezi stejnými entitami
   s různým směrem), rozšiř `app/static/cm.js` a `app/content/diagram.py` + testy (`tests/test_diagram.py`).

## Na konci
- `pytest`, kontrola v prohlížeči (světlý i tmavý režim, > 1440 px, úzké okno);
- `docs/STATUS.md` (souhrn + tabulka z `tools/content_report.py`), případně `docs/CONTENT.md` (nové možnosti diagramu);
- věcné chyby ve slidech: v obsahu aplikace je rovnou oprav, zapiš do `docs/CONTENT_PLAN.md`, kap. 5, a doplň
  je do dokumentu pro autora slidů [Nesrovnalosti v prezentacích](https://claude.ai/artifact/48uZhPz5FZgw55JHapx3Zj)
  (tabulka: snímek, co je na snímku, problém, návrh opravy, závažnost; aktualizuj úvodní větu a souhrn);
  vyučujícímu je vypiš;
- nová tlačítka na stránce jen přes `app/ui/buttons.py` (`st_button`);
- commit a push;
- přepiš tento soubor na zadání **fáze 5** podle `docs/CONTENT_PLAN.md` (staré zadání přesuň do `docs/history/`).
