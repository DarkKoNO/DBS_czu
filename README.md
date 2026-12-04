# SQL Trainer

Interaktivní web pro výuku SQL (předmět Databáze, PEF ČZU) · Interactive web for learning SQL.

## Čeština

### Spuštění na vlastním počítači (režim local)
1. Nainstaluj **Python 3.11 nebo novější** z <https://www.python.org/downloads/> (na Windows zaškrtni *Add python.exe to PATH*).
2. **Windows:** dvojklik na `start.bat`. **Linux / macOS:** `./start.sh`.
3. Při prvním spuštění se vytvoří `.venv` a nainstalují balíčky (cca minuta). Pak se otevře prohlížeč na <http://localhost:8080>.
   - `start.bat` najde Python přes `py`, `python` v PATH, nebo Python z ArcGIS Pro.
   - Je-li složka synchronizovaná (OneDrive) a `.venv` vytvořil jiný počítač, použije se místo něj prostředí v `%LOCALAPPDATA%\SQLTrainerenv`; `.venv` zůstane beze změny.

Data (ukázková databáze `data/cinema.db`, tvůj sandbox, pokrok `data/progress.json`) jsou ve složce `data/`.
Vše se dá obnovit v **Nastavení → Obnova dat**.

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
Install Python 3.11+, then double-click `start.bat` (Windows) or run `./start.sh`. The first start creates `.venv`
and installs the packages; the browser opens at <http://localhost:8080>.

### Run on a server
`docker compose up -d --build` (set `SQLTRAINER_SERVER_STORAGE_SECRET` first). Every browser gets its own sandbox.

### Tests
`.venv/bin/python -m pytest` – runs every example and exercise solution on SQLite and compares the results
(including colours) with the study document. PostgreSQL tests run when `SQLTRAINER_TEST_PG_HOST` (and `_PORT`,
`_DATABASE`, `_USER`, `_PASSWORD`) are set.

### Structure
`app/db` – `Engine` interface, SQLite and PostgreSQL engines · `app/content` – YAML loader and Markdown ·
`app/ui` – NiceGUI pages · `content/` – the teaching content · `i18n/` – UI texts (a new language = a new file).
