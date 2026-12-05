# Zadání pro další chat – obsah (projít všechny prezentace)

Pokračuj v projektu SQL Trainer v tomto adresáři.

## Nejdřív si přečti
1. `CLAUDE.md`: pravidla projektu a spolupráce.
2. `docs/STATUS.md`: co je hotové, co chybí, otevřené body, rozhodnutí.
3. `docs/CONTENT.md`: formát obsahu (YAML) a postup přidání stránky.
4. `docs/ARCHITECTURE.md`: jen podle potřeby (jak aplikace funguje).
5. `SPEC.md`, kap. 6–7: původní menu a formát. Aktuální stav ale popisuje STATUS.

Pak spusť `python tools/content_report.py` (přehled stránek, příkladů a cvičení) a `git log --oneline | head`.

## Cíl
1. **Projít všechny prezentace a podklady:**
   - `podklady_dokumenty/Přednášky všechny/` (přednášky Lecture -1 až 11, laby 1–8, Cookbook, MidTermTest);
   - `podklady_dokumenty/SQL/` a `podklady_dokumenty/RA/`.

   Ke každé prezentaci sepiš, která témata pokrývá a kde jsou v aplikaci (id stránky). Nepokrytá témata vypiš.
2. **Zkontrolovat úplnost SQL a RA:**
   - všechno ze slidů L6–L8 a ze studijního dokumentu (`SQL_Lectures_6-8_Study_Material.docx`) má být
     v sekci SQL;
   - všechno z Lecture 3 and 4, Lab 3, Lab 4, MidTermTest a `Relacni_algebra_vyklad_hospital_v2.0.docx` má být
     v sekci Relační algebra.

   Chybějící části doplň (příklady, cvičení, boxy).
3. **Doplnit chybějící stránky** (stav „připravuje se“):
   - Základy DBS: co je DBS, architektura ANSI/SPARC, E-R model, kardinalita a parcialita, slabé entity a ISA,
     převod E-R → relace;
   - Pokročilé DBS: funkční závislosti, uzávěr a klíče, normální formy, dekompozice, ACID, rozvrhy, zamykání,
     zotavení.

   Témata, kde nejde spouštět SQL (konceptuální modelování, normalizace, teorie transakcí), mohou mít jiný typ
   cvičení. **Než začneš, navrhni vyučujícímu, jak je pojmout** (např. otázky s výběrem odpovědi, diagramy,
   rozklad na kroky). Formát obsahu na to zatím nemá typ, takže ho nejdřív odsouhlas.

## Postup
- **Nejdřív plán:** soupis prezentací → témata → stav v aplikaci → co chybí. Ukaž ho vyučujícímu
  a počkej na schválení pořadí.
- **Po skupinách** (jedna skupina menu = jeden commit):
  1. YAML;
  2. `pytest`;
  3. kontrola v prohlížeči (světlý i tmavý režim, šířka nad 1440 px);
  4. commit a push.
- **Každý příklad a řešení musí projít testy.** Výsledky SQL příkladů musí odpovídat studijnímu dokumentu.
  Co v dokumentu není, má `doc_check: false`.
- **Věcné chyby v podkladech** hlas vyučujícímu zvlášť (seznam už nalezených: `podklady/chyby_v_prezentacich.md`).
  Neopravuj je potichu.
- **Po každé skupině** aktualizuj `docs/STATUS.md` (souhrn + tabulka z `tools/content_report.py`).

## Praktické poznámky (poučení z předchozí práce)
- **Python a venv:** venv na tomto PC je v `%LOCALAPPDATA%\SQLTrainer\venv`. Testy:
  `"$LOCALAPPDATA/SQLTrainer/venv/Scripts/python.exe" -m pytest -q`.
- **Náhled:** konfigurace `.claude/launch.json`, `sql-trainer` = local na portu 8090, `sql-trainer-web` = web
  na portu 8092. Po změně Pythonu server restartuj (preview_stop + preview_start), automatické načtení
  změn není zapnuté.
- **Řetězce se `\n` v kódu** neupravuj přes heredoc v Bashi (rozpadnou se na skutečný konec řádku, stejně
  jako pokračování řádků `\`). Použij nástroj Edit.
- **`pytest` spouštěj před commitem**, ne souběžně s ním.
- **CSS třídy** nepojmenovávej `xs`, `sm`, `md`, `lg`, `xl`, `row`, `column`, `hidden` (kolize s Quasarem).
- **Nové chybové kódy** registruj v `app/errors.py`, každý použij jen na jednom místě.
