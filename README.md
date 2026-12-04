# SQL Trainer

Interaktivní web pro výuku SQL (předmět Databáze, PEF ČZU) · Interactive web for learning SQL.

## Čeština

### Spuštění na vlastním počítači (režim local)
1. Stáhni projekt: `git clone https://github.com/DarkKoNO/DBS_czu.git` (doporučeno, aktualizace pak jdou přes git),
   nebo ZIP z GitHubu (*Code → Download ZIP*) a rozbal ho.
2. **Windows:** dvojklik na `start.bat`. **Linux / macOS:** `./start.sh`.
   - `start.bat` najde Python přes `py`, `python` v PATH, nebo Python z ArcGIS Pro.
     Když žádný není, nabídne instalaci Pythonu 3.12 přes `winget`; jinak napíše, odkud ho stáhnout
     (<https://www.python.org/downloads/>, zaškrtnout *Add python.exe to PATH*). Potřeba je **Python 3.11+**.
3. Při prvním spuštění se vytvoří `.venv` a stáhnou balíčky (několik minut, průběh je vidět v okně).
   Pak se otevře prohlížeč na <http://localhost:8080>. Další spuštění trvá pár sekund.
   - Je-li složka synchronizovaná (OneDrive) a `.venv` vytvořil jiný počítač, použije se místo něj prostředí
     v `%LOCALAPPDATA%\SQLTrainer\venv`; `.venv` zůstane beze změny.

### Aktualizace
Při každém spuštění se `start` podívá na GitHub, jestli je novější verze, a zeptá se *Aktualizovat teď? [A/n]*.
- Složka z `git clone`: aktualizuje se přes `git` (fast-forward). Funguje i se soukromým repozitářem, když je na
  počítači uložené přihlášení ke GitHubu. Vlastní změny v souborech git nepřepíše (aktualizace pak nejde a napíše proč).
- Složka ze ZIPu: porovnají se soubory s poslední verzí na GitHubu a stáhnou se jen změněné. Jen pro veřejný repozitář.
- Nikdy se nemění `config.toml` (tvoje nastavení), `data/` (databáze, pokrok) ani `.venv`.
- `start.bat --update` aktualizuje bez ptaní, `start.bat --no-update` kontrolu přeskočí.
  Trvale: `[update]` v `config.toml` (`mode = "ask" | "auto" | "off"`).

### Databáze
- **Výuková databáze** (`data/cinema.db`): na ní běží stránky s výkladem, příklady i cvičení. Je jen pro čtení:
  každý příkaz (i INSERT nebo CREATE TABLE) proběhne zkušebně a hned se vrátí, takže se nedá rozbít a nepotřebuje reset.
- **Moje databáze** (`data/sandboxes/<uživatel>.db`): vlastní databáze pro libovolné příkazy, v Playgroundu.
  *Vymazat a nahrát…* (Playground nebo Nastavení) ji kdykoliv vyprázdní a nahraje vybrané ukázkové databáze
  (jen strukturu, nebo strukturu i data).
- Stránky o transakcích mají pro dvě relace vlastní dočasnou kopii.
- **Ukázkové databáze** jsou složky `app/db/datasets/<název>/` (`dataset.yaml` s názvem a popisem, `sqlite.sql`,
  `postgres.sql`, `data.sql`, `erd_layout.yaml`). Nová ukázková databáze = nová složka, bez programování.
- Pokrok v režimu local je v `data/progress.json`.

### Provoz na serveru (režim web)
```
docker compose up -d --build
```
V `docker-compose.yml` nastav `SQLTRAINER_SERVER_STORAGE_SECRET`. Každý prohlížeč dostane vlastní sandbox.
Volitelně lze místo SQLite použít externí PostgreSQL (proměnné `SQLTRAINER_DATABASE_*`, heslo `SQLTRAINER_PG_PASSWORD`).

### Konfigurace
`config.toml`; každá hodnota jde přepsat proměnnou `SQLTRAINER_<SEKCE>_<KLÍČ>` (např. `SQLTRAINER_SERVER_PORT=9000`).
Heslo k PostgreSQL patří do `secrets.toml` nebo do `SQLTRAINER_PG_PASSWORD`, nikdy do `config.toml`.

### Úprava obsahu
- Stránka = jeden soubor `content/topics/<skupina>/<id>.yaml` (vzor: `content/topics/dql/distinct.yaml`) + řádek v `content/menu.yaml`.
- Texty `{en: ..., cs: ...}`, Markdown; `[[movie]]` = klikací odkaz na tabulku, `{{g|text}}` = barevné zvýraznění (g, r, y, b, o, p, t, gr).
- Zvýraznění tabulek: `rows: "<SQL podmínka>"` (+ `else: removed`), `groups: [sloupce]`, `cells: {column, where, color}`.
- `doc_check: false` u příkladu/cvičení, které není ve studijním dokumentu (jinak test porovná výsledek i barvy s dokumentem).
- Testy: `.venv\Scripts\python -m pytest` (spustí všechny příklady a řešení).

## English

### Run locally
Clone the repository (or download the ZIP), then double-click `start.bat` (Windows) or run `./start.sh`.
Python 3.11+ is needed; `start.bat` offers to install it with winget when none is found. The first start creates
`.venv` and installs the packages; the browser opens at <http://localhost:8080>.
Every start checks GitHub for a newer version and asks before updating (git clone: fast-forward; ZIP: changed
files only). `config.toml`, `data/` and `.venv` are never touched. `--update` / `--no-update`, or `[update]` in `config.toml`.

### Run on a server
`docker compose up -d --build` (set `SQLTRAINER_SERVER_STORAGE_SECRET` first). Every browser gets its own sandbox.

### Tests
`.venv/bin/python -m pytest` – runs every example and exercise solution on SQLite and compares the results
(including colours) with the study document. PostgreSQL tests run when `SQLTRAINER_TEST_PG_HOST` (and `_PORT`,
`_DATABASE`, `_USER`, `_PASSWORD`) are set.

### Structure
`app/db` – `Engine` interface, SQLite and PostgreSQL engines · `app/content` – YAML loader and Markdown ·
`app/ui` – NiceGUI pages · `content/` – the teaching content · `i18n/` – UI texts (a new language = a new file).
