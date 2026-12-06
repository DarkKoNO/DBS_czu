# CLAUDE.md – SQL Trainer

## Co to je
Interaktivní webová aplikace (Python + NiceGUI) pro výuku SQL a relační algebry v předmětu Databáze na PEF ČZU.
Běží lokálně (Windows, `start.bat`) i jako web s přihlášením (Docker na NAS přes Portainer).

## Dokumentace – čti podle potřeby
| soubor | obsah |
|---|---|
| `docs/STATUS.md` | **aktuální stav**: hotové funkce, pokrytí obsahu, otevřené body, rozhodnutí s vyučujícím |
| `docs/NEXT_CHAT_BRIEF.md` | zadání pro další chat (aktuální fáze) |
| `docs/DB_PLAN.md` | schválený plán: kopie příkladů, přibalený PostgreSQL, NAS, obsah pro PostgreSQL (fáze 1–6) |
| `CHANGELOG.md`, `CHANGELOG.en.md` | seznam změn po verzích (stránka *O aplikaci*, GitHub) |
| `docs/CONTENT_PLAN.md` | soupis prezentací → stránky, rozhodnutí k teorii (kvíz, notace Data Modeleru), fáze obsahu, chyby v podkladech |
| `docs/ARCHITECTURE.md` | technická dokumentace: kde co je, jak to funguje a proč |
| `docs/CONTENT.md` | formát obsahu (YAML), postup přidání stránky, zdroje obsahu |
| `docs/OPERATIONS.md` | spuštění, konfigurace, nasazení, úkoly administrátora, **chybové kódy** |
| `SPEC.md` | původní zadání (cíle, formát, plán); kde se liší od STATUS, platí STATUS |
| `README.md` | pro uživatele: stažení, spuštění, aktualizace, NAS |

## Jak pracovat
- S vyučujícím (Ing. Jakub Konopásek) komunikuj **česky**: přímo, technicky přesně a strukturovaně (úvodní věta, pak body).
- Kód, komentáře, názvy souborů a commit zprávy piš **anglicky**. Obsah webu je dvojjazyčný (cs + en).
  Dokumentace v `docs/` je česky.
- Větší kroky nejdřív navrhni a nech schválit. U drobností zvol rozumnou výchozí variantu a napiš, co jsi zvolil.
- Když něco v zadání není jasné nebo dvě věci odporují, zeptej se.
- Pokud v podkladech najdeš věcnou chybu, řekni to vyučujícímu zvlášť, ne do obsahu bez upozornění.
- Po dokončené práci aktualizuj `docs/STATUS.md`. Když se mění architektura nebo provoz, aktualizuj i
  `docs/ARCHITECTURE.md` / `docs/OPERATIONS.md`.

## Pravidla projektu
- Hlavní cílová platforma pro režim local je **Windows** (cesty přes `pathlib`, spouštění `start.bat`).
- Obsah je jen v YAML (`content/`). Python do obsahu nepatří.
- UI nesahá na DB přímo, jen přes rozhraní `Engine` (`app/db/engine.py`).
- Každý příklad a každé řešení cvičení musí jít spustit v testech (`tests/test_examples.py`). Výsledky musí odpovídat dokumentu `SQL_Lectures_6-8_Study_Material.docx`.
- Technické chyby zobrazuj přes `app/errors.py` (`notify_error`) s **novým jedinečným kódem** `E####` registrovaným v `CODES`.
- Texty UI patří do `i18n/cs.yaml` a `i18n/en.yaml` (oba jazyky).
- Před předáním vždy: `pytest` projde (spouštěj ho **před** commitem, ne souběžně) a aplikace se reálně spustí a projde v prohlížeči.
- **Verze a seznam změn:** když dokončená práce mění něco, co uživatel uvidí (typicky konec fáze), zvyš
  `__version__` v `app/__init__.py` a přidej nahoru záznam do `CHANGELOG.md` (česky) i `CHANGELOG.en.md` – krátce,
  pro studenty a vyučující. Zobrazuje se na stránce *O aplikaci*; test hlídá, že číslo sedí.
- Používej git (malé, popisné commity) a pushuj na `origin master` (GitHub `DarkKoNO/DBS_czu`, veřejný). Push spustí
  CI: testy a Docker image pro NAS.
- `data/`, `.venv/`, `secrets.toml`, `podklady/` patří do `.gitignore`.

## Technické poznámky (poučení)
- **Venv** na tomto PC je `%LOCALAPPDATA%\SQLTrainer\venv` (`.venv` je z jiného PC přes OneDrive):
  `"$LOCALAPPDATA/SQLTrainer/venv/Scripts/python.exe" -m pytest -q`.
- **Náhled** podle `.claude/launch.json`: `sql-trainer` (local, port 8090) a `sql-trainer-web` (web, port 8092).
  Po změně Pythonu server restartuj.
- **Kód se `\n` v řetězcích nebo s pokračováním řádku `\`** neupravuj přes heredoc v Bashi (rozbije se).
  Použij nástroj Edit.
- **CSS třídy** nepojmenovávej `xs`, `sm`, `md`, `lg`, `xl`, `row`, `column`, `hidden` (kolize s Quasarem).
  Při kontrole v prohlížeči zkoušej i šířku nad 1440 px a tmavý režim.

## Nesahat
- Přednášky (`*.pptx`) a `SQL_Lectures_6-8_Study_Material.docx` v `podklady_dokumenty/`: originály, jen číst.
- `podklady/`: jen číst (zdroj obsahu). Je jen lokálně, není v gitu; testy používají kopie v `tests/fixtures/`.
