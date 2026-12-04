# CLAUDE.md – SQL Trainer

## Co to je
Interaktivní webová aplikace (Python + NiceGUI) pro výuku SQL v předmětu Databáze na PEF ČZU.
**Celé zadání je v `SPEC.md`. Přečti ho celé, než začneš.** Podkladové materiály jsou ve složce `podklady/` (popis v `podklady/README.md`).

## Jak pracovat
- S vyučujícím (Ing. Jakub Konopásek) komunikuj **česky**: přímo, technicky přesně a strukturovaně (úvodní věta, pak body).
- Kód, komentáře, názvy souborů a commit zprávy piš **anglicky**. Obsah webu je dvojjazyčný (cs + en).
- Pracuj po krocích podle `SPEC.md`, kap. 14. **Po dokončení kroku 1 se zastav** a čekej na zpětnou vazbu. Nepokračuj sám dalšími kapitolami obsahu.
- Když něco v zadání není jasné nebo dvě věci odporují, zeptej se. U drobností zvol rozumnou výchozí variantu a napiš, co jsi zvolil.
- Pokud v podkladech najdeš věcnou chybu, řekni to vyučujícímu zvlášť, ne do obsahu bez upozornění.

## Pravidla projektu
- Hlavní cílová platforma pro režim local je **Windows** (cesty přes `pathlib`, spouštění `start.bat`).
- Obsah je jen v YAML (`content/`). Python do obsahu nepatří.
- UI nesahá na DB přímo, jen přes rozhraní `Engine` (`app/db/engine.py`).
- Každý příklad a každé řešení cvičení musí jít spustit v testech (`tests/test_examples.py`). Výsledky musí odpovídat dokumentu `SQL_Lectures_6-8_Study_Material.docx`.
- Před předáním vždy: `pytest` projde a aplikace se reálně spustí a projde v prohlížeči.
- Používej git (malé, popisné commity). `data/`, `.venv/`, `secrets.toml` patří do `.gitignore`.

## Nesahat
- `Lecture 6 - SQL I.pptx`, `Lecture 7- SQL II.pptx`, `Lecture 8-SQL Language - DML, DCL, TCL.pptx`: originální přednášky, neměnit.
- `SQL_Lectures_6-8_Study_Material.docx`: hotový dokument, jen číst.
- `podklady/`: jen číst (zdroj obsahu). Je jen lokálně, není v gitu; testy používají kopie v `tests/fixtures/`.
