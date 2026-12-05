# Zadání pro další chat – fáze 2: kvíz a stránky Úvodu

Pokračuj v projektu SQL Trainer v tomto adresáři. Obsah se doplňuje po fázích, každá v novém chatu.
Celý plán, soupis prezentací a rozhodnutí s vyučujícím je v `docs/CONTENT_PLAN.md`.

## Nejdřív si přečti
1. `CLAUDE.md`: pravidla projektu a spolupráce.
2. `docs/CONTENT_PLAN.md`: kap. 1–3, kap. 4 „Společné pro všechny fáze“ a „Fáze 2“.
3. `docs/STATUS.md`, `docs/CONTENT.md`; `docs/ARCHITECTURE.md` podle potřeby (jak se vykresluje cvičení,
   ukládá pokrok, staví „Všechna cvičení“ a „Smíšený test“).

Pak spusť `python tools/extract_slides.py "Lecture -1"` (a podobně Lecture 2, Lecture 11) a prohlédni si
obrázky slidů v `data/slides/`.

## Cíl
1. **Nový typ cvičení `quiz`** (rozhodnuto s vyučujícím: kvíz s vysvětlením):
   - nejdřív ukaž návrh formátu YAML a vzhledu a nech ho schválit;
   - jedna i více správných odpovědí, vysvětlení k celé otázce i k jednotlivým možnostem, dvojjazyčně;
   - validace v loaderu, vykreslení, pokrok, zařazení do *Všechna cvičení* a *Smíšený test*, testy;
   - `docs/CONTENT.md` doplň o popis formátu.
2. **Stránky `what-is-dbs` a `dbs-architecture`** podle `docs/CONTENT_PLAN.md`, fáze 2. Slidy jsou heslovité:
   výklad dopiš vlastními slovy a s příklady, každá stránka aspoň 3–5 otázek kvízu.

## Na konci
- `pytest`, kontrola v prohlížeči (světlý i tmavý režim, > 1440 px, úzké okno);
- `docs/STATUS.md` (souhrn + tabulka z `tools/content_report.py`), případně `docs/ARCHITECTURE.md`;
- commit a push;
- přepiš tento soubor na zadání **fáze 3** podle `docs/CONTENT_PLAN.md` (staré zadání přesuň do
  `docs/history/`).
