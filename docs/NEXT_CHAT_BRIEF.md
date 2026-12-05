# Zadání pro další chat – fáze 3: kreslení konceptuálního modelu a stránka E-R model

Pokračuj v projektu SQL Trainer v tomto adresáři. Obsah se doplňuje po fázích, každá v novém chatu.
Celý plán, soupis prezentací a rozhodnutí s vyučujícím je v `docs/CONTENT_PLAN.md`.

## Nejdřív si přečti
1. `CLAUDE.md`: pravidla projektu a spolupráce.
2. `docs/CONTENT_PLAN.md`: kap. 1–3, kap. 4 „Společné pro všechny fáze“ a „Fáze 3“.
3. `docs/STATUS.md`, `docs/CONTENT.md` (včetně formátu kvízu `type: quiz`, hotového ve fázi 2);
   `docs/ARCHITECTURE.md` hlavně kapitolu o datovém modelu (ERD): `app/ui/erd.py`, `app/static/erd.js`,
   rozmístění, esíčka, tmavý režim.

Pak spusť `python tools/extract_slides.py "Lecture 2"` a `python tools/extract_slides.py "Lab 1"` a prohlédni si
obrázky slidů v `data/slides/` (notace diagramů je jen na obrázcích).

## Cíl
1. **Konceptuální diagram v notaci Data Modeleru** (rozhodnuto s vyučujícím: vlastní kreslení, ne Mermaid
   ani statické obrázky):
   - nejdřív ukaž návrh zápisu v YAML a 1–2 vykreslené vzory a nech je schválit;
   - entity s atributy (`#` identifikátor, `*` povinný, `o` nepovinný, `U` unikátní), vztahy s názvem,
     kardinalitou a parcialitou na každé straně (plná / čárkovaná půlčára, vraní noha), identifikační vztah
     (příčka), ISA (podtypy uvnitř nadtypu), XOR oblouk;
   - kreslení v prohlížeči, inspirace stávajícím ERD; rozmístění souřadnicemi v YAML (případně automaticky);
   - světlý i tmavý režim, zvětšení, bez závislosti na databázi; validace v loaderu a testy.
2. **Stránka `er-model`** (L2 slide 2–12, 28; Lab 1 slide 9–10, 12): proč konceptuální model, entita × instance,
   atributy a jejich IO, vztah, slovní i grafický zápis, notace (Chen × Data Modeler × UML), rozdíl konceptuální ×
   relační schéma (v konceptu nejsou cizí klíče). Výklad vlastními slovy s diagramy, aspoň 3–5 otázek kvízu.

## Na konci
- `pytest`, kontrola v prohlížeči (světlý i tmavý režim, > 1440 px, úzké okno);
- `docs/STATUS.md` (souhrn + tabulka z `tools/content_report.py`), `docs/ARCHITECTURE.md` (nový diagram),
  `docs/CONTENT.md` (formát diagramu);
- věcné chyby ve slidech: v obsahu aplikace je rovnou oprav, zapiš do `docs/CONTENT_PLAN.md`, kap. 5, a doplň
  je do dokumentu pro autora slidů [Nesrovnalosti v prezentacích](https://claude.ai/artifact/48uZhPz5FZgw55JHapx3Zj)
  (tabulka: snímek, co je na snímku, problém, návrh opravy, závažnost; aktualizuj souhrn); vyučujícímu je vypiš;
- nová tlačítka na stránce jen přes `app/ui/buttons.py` (`st_button`), ať mají jednotný vzhled;
- commit a push;
- přepiš tento soubor na zadání **fáze 4** podle `docs/CONTENT_PLAN.md` (staré zadání přesuň do
  `docs/history/`).
