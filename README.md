# SQL Trainer

Interaktivní web pro výuku SQL (předmět Databáze, PEF ČZU) · Interactive web for learning SQL.

Autoři / authors: Ing. Jakub Konopásek, Ph.D., a Ing. Josef Pavlíček, Ph.D., Katedra informačního inženýrství PEF ČZU.
Seznam změn: [CHANGELOG.md](CHANGELOG.md) · Changelog: [CHANGELOG.en.md](CHANGELOG.en.md)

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
- **PostgreSQL je přibalený** (jako ve výuce a u zkoušky): při prvním spuštění se sám stáhne (asi 25 MB) a pak
  se spouští a zastavuje s aplikací, jen na tomto počítači (port 54329, vlastní heslo). Nic se neinstaluje;
  vlastní instalace PostgreSQL zůstane beze změny. Data jsou v `data/postgres/`, programy v `runtime/`.
  Když PostgreSQL nejde spustit (třeba bez internetu při prvním startu), aplikace běží na **SQLite** a napíše
  proč; v *Nastavení → Databáze* je *Zkusit znovu*. Tamtéž jde zvolit SQLite nebo externí PostgreSQL.
- **Výuková databáze:** na ní se počítají výsledky v kartách příkladů a kontrola cvičení; je jen pro čtení.
- **Vlastní kopie příkladů a cvičení:** *Editovat příkaz → Spustit* a *Spustit* u cvičení běží ve tvé kopii,
  změny zůstávají; *Obnovit data* vrátí původní stav.
- **Moje databáze:** vlastní databáze pro libovolné příkazy, v Playgroundu.
  *Vymazat a nahrát…* (Playground nebo Nastavení) ji kdykoliv vyprázdní a nahraje vybrané ukázkové databáze
  (jen strukturu, nebo strukturu i data).
- **Ukázkové databáze** jsou složky `app/db/datasets/<název>/` (`dataset.yaml` s názvem a popisem, `sqlite.sql`,
  `postgres.sql`, `data.sql`, `erd_layout.yaml`). Nová ukázková databáze = nová složka, bez programování.
- **Datový model** kreslí prohlížeč (`app/static/erd.js`). Výchozí rozmístění tabulek nastavuje administrátor
  v *Nastavení → Rozmístění datového modelu* (přetažení myší, automatické rozmístění Graphvizem). Lokálně se uloží
  do `erd_layout.yaml` dané ukázkové databáze (na server se dostane přes GitHub), na serveru do `data/erd_layouts/`.
  Studenti si tabulky mohou posunout jen pro sebe, ↺ vrátí výchozí rozmístění. Kardinality se odvozují z omezení.
- Pokrok v režimu local je v `data/progress.json`.

### Provoz na NAS (Portainer)
Image sestavuje GitHub Actions po každém pushi do `master` (testy → image pro amd64 i arm64) a ukládá ho do
`ghcr.io/darkkono/dbs_czu:latest`. Na NASu se nic nekompiluje.

1. **Přístup k image** (repozitář je soukromý): na GitHubu vytvoř *Personal access token (classic)* s právem
   `read:packages` (pro stack z repozitáře i `repo`). V Portaineru *Registries → Add registry → Custom*:
   URL `ghcr.io`, uživatel `DarkKoNO`, heslo = token.
2. **Stack**: *Stacks → Add stack → Repository*
   - Repository URL `https://github.com/DarkKoNO/DBS_czu`, reference `refs/heads/master`,
     compose path `portainer-stack.yml`, Authentication: `DarkKoNO` + token.
   - *Environment variables*:
     | proměnná | význam |
     |---|---|
     | `SQLTRAINER_SECRET` | **povinné**, dlouhý náhodný řetězec (`python -c "import secrets; print(secrets.token_urlsafe(32))"`) |
     | `ADMIN_USER`, `ADMIN_PASSWORD` | první administrátor (jen dokud neexistuje žádný účet); bez hesla se vygeneruje a vypíše do logu kontejneru |
     | `DATA_PATH` | složka na NASu, např. `/volume1/docker/sql-trainer` (jinak Docker volume) |
     | `PUID`, `PGID` | vlastník složky `DATA_PATH` (Synology: `id` uživatele, např. 1026 / 100) |
     | `PORT` | port na NASu (výchozí 8080) |
     | `IMAGE_TAG` | `latest` nebo konkrétní verze |
   - *Deploy the stack*. Stav kontejneru ukazuje healthcheck (`/healthz`).
3. **Aktualizace**: ve stacku *Pull and redeploy* (s volbou *Re-pull image*), nebo zapnout *GitOps updates*
   / webhook stacku. Data ve `DATA_PATH` zůstávají.
4. **HTTPS**: aplikaci zveřejni přes reverse proxy (Synology: *Login Portal → Advanced → Reverse Proxy*,
   jinak Nginx Proxy Manager / Traefik) s certifikátem. Proxy musí propouštět **WebSocket** (Synology:
   *Custom Header → Create → WebSocket*; Nginx: `proxy_set_header Upgrade $http_upgrade;
   proxy_set_header Connection "upgrade";`), jinak se stránky načtou, ale tlačítka nereagují.
   Port pak stačí publikovat jen pro proxy.
5. **Záloha**: celá složka `DATA_PATH` (`app.db` = účty a pokrok, `sandboxes/` = databáze uživatelů,
   `.nicegui/` = přihlášení). Kontejner běží pod uživatelem `PUID` (ne root).

Lokálně lze image sestavit i z `docker-compose.yml` (`docker compose up -d --build`).

### Režim web: účty

Režim web vyžaduje přihlášení. Účty jsou v `data/app.db` (hesla jako scrypt hash):
- **První administrátor**: proměnné `SQLTRAINER_ADMIN_USER` a `SQLTRAINER_ADMIN_PASSWORD` při prvním startu.
  Bez nich se založí `admin` s vygenerovaným heslem, které se vypíše do logu (`docker compose logs`) a při
  prvním přihlášení se musí změnit.
- **Role**: *student* (výuka, cvičení, vlastní databáze), *učitel* (navíc seznam uživatelů a jejich pokrok,
  jen ke čtení), *administrátor* (navíc zakládání, úpravy, blokování a mazání účtů, nové heslo, import CSV,
  nastavení databáze).
- **Import CSV** (Uživatelé → Import CSV): sloupce `username;full_name;email;role;password`, chybějící heslo
  se vygeneruje. Hesla nových účtů se zobrazí jen jednou (ke stažení jako CSV), uživatel si je při prvním
  přihlášení změní.
- Pokrok ve cvičeních a vlastní databáze patří k účtu, ne k prohlížeči. Po 5 chybných pokusech se jméno na
  5 minut zablokuje. Změna hesla, nové heslo nebo zablokování účtu odhlásí všechny jeho prohlížeče.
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

### Dokumentace
Technická dokumentace a stav projektu jsou v `docs/`: `STATUS.md` (stav, otevřené body), `ARCHITECTURE.md`
(jak aplikace funguje), `CONTENT.md` (formát obsahu), `OPERATIONS.md` (provoz, konfigurace, chybové kódy).

## English

### Run locally
Clone the repository (or download the ZIP), then double-click `start.bat` (Windows) or run `./start.sh`.
Python 3.11+ is needed; `start.bat` offers to install it with winget when none is found. The first start creates
`.venv` and installs the packages; the browser opens at <http://localhost:8080>. The database is a bundled
PostgreSQL, downloaded on the first start (about 25 MB, SHA-1 checked) and run only for the application on
127.0.0.1; if it cannot start, the application uses SQLite and says why (*Settings → Database → Try again*).
Every start checks GitHub for a newer version and asks before updating (git clone: fast-forward; ZIP: changed
files only). `config.toml`, `data/` and `.venv` are never touched. `--update` / `--no-update`, or `[update]` in `config.toml`.

### Run on a NAS (Portainer)
GitHub Actions builds `ghcr.io/darkkono/dbs_czu:latest` (amd64 + arm64) on every push to `master`. In Portainer add
the registry `ghcr.io` (GitHub token with `read:packages`), then *Stacks → Add stack → Repository* with compose path
`portainer-stack.yml` and the variables `SQLTRAINER_SECRET` (required), `ADMIN_USER`/`ADMIN_PASSWORD`, `DATA_PATH`,
`PUID`/`PGID`, `PORT`. Update with *Pull and redeploy*. Publish via an HTTPS reverse proxy with WebSocket enabled.
Back up `DATA_PATH`.

### Run on a server
`docker compose up -d --build` (set `SQLTRAINER_SERVER_STORAGE_SECRET` first). Web mode requires a login; accounts
live in `data/app.db` (scrypt hashes). The first administrator comes from `SQLTRAINER_ADMIN_USER` /
`SQLTRAINER_ADMIN_PASSWORD`, otherwise `admin` with a generated password printed to the log (to be changed at the
first login). Roles: student, teacher (read-only user list with progress), administrator (user management, CSV
import with generated passwords, database settings). Progress and the own database belong to the account.

### Tests
`.venv/bin/python -m pytest` – runs every example and exercise solution on SQLite and compares the results
(including colours) with the study document. PostgreSQL tests run when `SQLTRAINER_TEST_PG_HOST` (and `_PORT`,
`_DATABASE`, `_USER`, `_PASSWORD`) are set; `python tools/pg_server.py start` starts the bundled server and prints
them. `SQLTRAINER_TEST_BUNDLED=1` also runs the tests with a real bundled server (downloads ~50 MB).

### Structure
`app/db` – `Engine` interface, SQLite and PostgreSQL engines · `app/content` – YAML loader and Markdown ·
`app/ui` – NiceGUI pages · `content/` – the teaching content · `i18n/` – UI texts (a new language = a new file).
