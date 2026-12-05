# Zadání pro další chat – fáze 6: normalizace

Pokračuj v projektu SQL Trainer v tomto adresáři. Obsah se doplňuje po fázích, každá v novém chatu.
Celý plán, soupis prezentací a rozhodnutí s vyučujícím je v `docs/CONTENT_PLAN.md`.

## Nejdřív si přečti
1. `CLAUDE.md`: pravidla projektu a spolupráce.
2. `docs/CONTENT_PLAN.md`: kap. 1–3, kap. 4 „Společné pro všechny fáze“ a „Fáze 6“, kap. 5 (nálezy).
3. `docs/STATUS.md`, `docs/CONTENT.md` – kap. 3 (SQL příklady, `engines`, `stored_result`), kap. 4 (kvíz),
   **kap. 4b (relační schéma `relschema`, `notation: relational`)**.
4. Vzorové stránky: `content/topics/modeling/er-to-relational.yaml` (zápis relačních schémat, obrázek relačního
   modelu, SQL karty s `CREATE TABLE`, kvíz) a `content/topics/dql/group-by.yaml` (GROUP BY … HAVING).

Pak spusť `python tools/extract_slides.py "Lecture 9"` a `"Lab 8"` a prohlédni si obrázky slidů v `data/slides/`
(pravidla FZ, tabulky s redundancí a postupy hledání klíčů jsou jen jako obrázky).

## Cíl
1. Stránky ve skupině „Normalizace a funkční závislosti“ (menu už je, stav „připravuje se“):
   - **`functional-dependencies`**: kvalita návrhu schématu, redundance a **anomálie** (vložení, aktualizace,
     smazání) na příkladu, FZ jako integritní omezení, triviální FZ; **SQL**: tabulka s redundancí (SQL karta
     `CREATE TABLE` + `INSERT`) a dotaz `GROUP BY … HAVING COUNT(DISTINCT …) > 1`, který ověří, zda FZ v datech platí;
   - **`closure-keys`**: Armstrongova pravidla a odvozená pravidla, **uzávěr X⁺ krok po kroku**, klíč, nadklíč,
     hledání **všech** klíčů (Lab 8 Task 1 a 2 jako řešené příklady po krocích);
   - **`normal-forms`**: 1NF, 2NF, 3NF, BCNF s příkladem porušení a opravy pro každou, 4NF jen informativně;
   - **`decomposition`**: bezztrátová dekompozice a dekompozice se zachováním závislostí, syntéza do 3NF.
2. Schémata relací piš **zápisem z testu** (` ```relschema `: klíč `#` = podtržení, `*` u povinných atributů,
   `R[a] ⊆ S[b]`); kde pomůže obrázek, použij diagram `notation: relational`. Množiny FZ a uzávěry piš čitelně
   (např. tabulka kroků algoritmu), ne jen jako souvislý text.
3. „V kostce“, výklad vlastními slovy (slidy jsou heslovité), boxy, u každé stránky **aspoň 5 otázek kvízu**
   (typické: je FZ odvoditelná?, co je X⁺?, které klíče má schéma?, v jaké NF je relace?).
4. Pokud by se hodil nový typ cvičení (např. výpočet uzávěru s automatickou kontrolou), jen ho **navrhni**
   (s vyučujícím je zatím rozhodnuto „zatím ne“, `docs/CONTENT_PLAN.md`, kap. 3).

## Na konci
- `pytest` (před commitem), kontrola v prohlížeči (světlý i tmavý režim, > 1440 px, úzké okno);
- `docs/STATUS.md` (souhrn + tabulka z `tools/content_report.py`), případně `docs/CONTENT.md`;
- věcné chyby ve slidech: v obsahu aplikace je rovnou oprav, zapiš do `docs/CONTENT_PLAN.md`, kap. 5, a doplň
  je do dokumentu pro autora slidů [Nesrovnalosti v prezentacích](https://claude.ai/artifact/48uZhPz5FZgw55JHapx3Zj)
  (tabulka: snímek, co je na snímku, problém, návrh opravy, závažnost; aktualizuj úvodní větu a souhrn);
  vyučujícímu je vypiš;
- nová tlačítka na stránce jen přes `app/ui/buttons.py` (`st_button`);
- commit a push;
- přepiš tento soubor na zadání **fáze 7** podle `docs/CONTENT_PLAN.md` (staré zadání přesuň do `docs/history/`).
