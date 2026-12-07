# SQL Trainer

Interaktivní web pro výuku SQL (předmět Databáze, PEF ČZU) · Interactive web for learning SQL.

Autoři / authors: Ing. Jakub Konopásek, Ph.D., a Ing. Josef Pavlíček, Ph.D., Katedra informačního inženýrství PEF ČZU.
Seznam změn: [CHANGELOG.md](CHANGELOG.md) · Changelog: [CHANGELOG.en.md](CHANGELOG.en.md)

## Čeština

### Spuštění na vlastním počítači
1. Stáhni projekt: `git clone https://github.com/DarkKoNO/DBS_czu.git` (doporučeno, aktualizace pak jdou přes git),
   nebo ZIP z GitHubu (*Code → Download ZIP*) a rozbal ho.
2. **Windows:** dvojklik na `start.bat`. **Linux / macOS:** `./start.sh`.
   - `start.bat` najde Python přes `py`, `python` v PATH, nebo Python z ArcGIS Pro.
     Když žádný není, nabídne instalaci Pythonu 3.12 přes `winget`; jinak napíše, odkud ho stáhnout
     (<https://www.python.org/downloads/>, zaškrtnout *Add python.exe to PATH*). Potřeba je **Python 3.11+**.
3. Při prvním spuštění se vytvoří `.venv` a stáhnou balíčky (několik minut, průběh je vidět v okně).
   Pak se otevře prohlížeč na <http://localhost:8080>. Další spuštění trvá pár sekund.
   Ukončení: zavři okno prohlížeče (aplikace skončí asi do 15 s a zavře se i okno `start.bat`), nebo okno `start.bat`.
   - Je-li složka synchronizovaná (OneDrive) a `.venv` vytvořil jiný počítač, použije se místo něj prostředí
     v `%LOCALAPPDATA%\SQLTrainer\venv`; `.venv` zůstane beze změny.

### Spuštění v prohlížeči (GitHub Codespaces)
Bez instalace, stačí účet na GitHubu: [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/DarkKoNO/DBS_czu?quickstart=1)
(nebo na GitHubu *Code → Codespaces → Create codespace on master*).
1. Vytvoření trvá napoprvé pár minut: nainstalují se balíčky a stáhne se PostgreSQL (`.devcontainer/`).
2. Aplikace se pak spustí sama v terminálu *sql-trainer* a otevře se v nové kartě prohlížeče. Když karta
   nevyskočí (blokování oken), otevři záložku **PORTS** a u portu 8080 klikni na ikonu zeměkoule.
3. Adresa je soukromá (jen pro tvůj účet). Zastavení: Ctrl+C v terminálu, znovu `./start.sh`. Codespace se po
   nečinnosti sám uspí; po otevření se aplikace spustí znovu a data (`data/`) zůstanou.
   Bezplatná kvóta GitHubu má omezený počet hodin měsíčně; nepotřebný codespace smaž v <https://github.com/codespaces>.

### Aktualizace
Při každém spuštění se `start` podívá na GitHub, jestli je novější verze, a zeptá se *Aktualizovat teď? [A/n]*.
- Složka z `git clone`: aktualizuje se přes `git` (fast-forward). Funguje i se soukromým repozitářem, když je na
  počítači uložené přihlášení ke GitHubu. Vlastní změny v souborech git nepřepíše (aktualizace pak nejde a napíše proč).
- Složka ze ZIPu: porovnají se soubory s poslední verzí na GitHubu a stáhnou se jen změněné. Jen pro veřejný repozitář.
- Nikdy se nemění `config.toml` (tvoje nastavení; vznikne při prvním spuštění ze vzoru `config.example.toml`), `data/` (databáze, pokrok) ani `.venv`.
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
  změny zůstávají; *Reset databáze* vrátí původní stav.
- **Moje databáze:** vlastní databáze pro libovolné příkazy, v Playgroundu.
  *Vymazat a nahrát…* (Playground nebo Nastavení) ji kdykoliv vyprázdní a nahraje vybrané ukázkové databáze
  (jen strukturu, nebo strukturu i data).
- **Ukázkové databáze** jsou složky `app/db/datasets/<název>/` (`dataset.yaml` s názvem a popisem, `sqlite.sql`,
  `postgres.sql`, `data.sql`, `erd_layout.yaml`). Nová ukázková databáze = nová složka, bez programování.
- **Datový model** kreslí prohlížeč (`app/static/erd.js`). Výchozí rozmístění tabulek nastavuje administrátor
  v *Nastavení → Rozmístění datového modelu* (přetažení myší, automatické rozmístění Graphvizem). Lokálně se uloží
  do `erd_layout.yaml` dané ukázkové databáze (na server se dostane přes GitHub), na serveru do `data/erd_layouts/`.
  Studenti si tabulky mohou posunout jen pro sebe, ↺ vrátí výchozí rozmístění. Kardinality se odvozují z omezení.
- Pokrok jednoho uživatele (bez přihlášení) je v `data/progress.json`, u účtů v `data/app.db`.

### Docker pro sebe
Kdo má Docker, může aplikaci spustit v něm místo instalace na počítač (nic se nespouští přímo ve Windows):
```
git clone https://github.com/DarkKoNO/DBS_czu.git
cd DBS_czu
docker compose up -d --build
```
Pak <http://localhost:8080>. Chová se stejně jako instalace na počítači: jeden uživatel bez přihlášení,
**PostgreSQL je přímo v image** (stejný přibalený server jako na Windows), data jsou ve svazku `sql-trainer-data`.
V Dockeru se SQLite nepoužívá: když PostgreSQL nenaběhne, kontejner skončí s kódem chyby v logu
(`docker compose logs`). Port je otevřený jen pro tento počítač (`127.0.0.1`); pro přístup dalších lidí nejdřív
zapni *Nastavení → Více uživatelů* a pak v `docker-compose.yml` změň port na `"8080:8080"`.

### Více uživatelů (učitel a studenti)
Aplikace začíná s jedním uživatelem bez přihlášení. **Nastavení → Více uživatelů → Zapnout** založí účet
administrátora (login, e-mail, heslo) a od té doby se každý přihlašuje svým účtem (loginem nebo e-mailem).
Dosavadní pokrok a databáze jednoho uživatele přejdou na účet administrátora. Platí na Windows i v Dockeru.
- **Role**: *student* (výuka, cvičení, vlastní databáze), *učitel* (navíc **Moji studenti**: přehled svých
  studentů a jejich pokroku, zakládání a import studentů, nové heslo), *administrátor* (navíc **Uživatelé**:
  všechny účty, role, přiřazení učitele, mazání; nastavení aplikace).
- Každý účet má login, **e-mail** (povinný, jedinečný) a heslo. Každý student má **učitele**, výchozí je
  administrátor. Účty jsou v `data/app.db` (hesla jako scrypt hash).
- **Import CSV**: sloupce `username;email;full_name;role;password;teacher`; chybějící heslo se vygeneruje.
  Hesla nových účtů se zobrazí jen jednou (ke stažení jako CSV), uživatel si je při prvním přihlášení změní.
- Data uživatelů jsou v PostgreSQL oddělená: SQL každého uživatele běží pod jeho vlastní rolí databáze, cizí
  data ani výukovou databázi měnit nemůže.
- Po 5 chybných pokusech se jméno na 5 minut zablokuje. Změna hesla, nové heslo nebo zablokování odhlásí všechny
  prohlížeče účtu.
- **Vypnutí** (administrátor): aplikace pak běží bez přihlášení s daty administrátora; účty zůstanou uložené.
- **Windows server**: zapni Více uživatelů, pak *Přístup z jiných počítačů* (projeví se po restartu, Windows
  se zeptá na firewall). Bez více uživatelů aplikace z jiných počítačů dostupná není. Do internetu jen přes
  HTTPS (reverse proxy s WebSocketem, viz níže).

### Provoz na NAS (Portainer)
Image sestavuje GitHub Actions po každém pushi do `master` (testy → kouřový test image → image pro amd64 i arm64)
a ukládá ho do `ghcr.io/darkkono/dbs_czu:latest`. Na NASu se nic nekompiluje. Stack startuje **rovnou s více
uživateli** (`SQLTRAINER_MODE=web`, v aplikaci nejde vypnout).

1. **Stack**: *Stacks → Add stack → Repository*: Repository URL `https://github.com/DarkKoNO/DBS_czu`, reference
   `refs/heads/master`, compose path `portainer-stack.yml`. (Je-li image na ghcr.io soukromý, přidej v Portaineru
   *Registries → Custom*: `ghcr.io`, uživatel GitHubu, token s `read:packages`.)
   - *Environment variables*:
     | proměnná | význam |
     |---|---|
     | `ADMIN_USER`, `ADMIN_PASSWORD`, `ADMIN_EMAIL` | první administrátor (jen dokud neexistuje žádný účet); bez hesla se vygeneruje a vypíše do logu kontejneru |
     | `DATA_PATH` | složka na NASu, např. `/volume1/docker/sql-trainer` (jinak Docker volume) |
     | `PUID`, `PGID` | vlastník složky `DATA_PATH` (Synology: `id` uživatele, např. 1026 / 100) |
     | `PORT` | port na NASu (výchozí 8080) |
     | `SQLTRAINER_SECRET` | nepovinné; podepisuje přihlášení (prázdné = vygeneruje se do `DATA_PATH/storage_secret`) |
     | `IMAGE_TAG` | `latest` nebo konkrétní verze |
   - *Deploy the stack*. Stav kontejneru ukazuje healthcheck (`/healthz`).
2. **Aktualizace**: ve stacku *Pull and redeploy* (s volbou *Re-pull image*), nebo *GitOps updates* / webhook.
   Data ve `DATA_PATH` zůstávají. Novou hlavní verzi PostgreSQL převede aplikace sama (jako na Windows).
3. **HTTPS**: aplikaci zveřejni přes reverse proxy (Synology: *Login Portal → Advanced → Reverse Proxy*,
   jinak Nginx Proxy Manager / Traefik) s certifikátem. Proxy musí propouštět **WebSocket** (Synology:
   *Custom Header → Create → WebSocket*; Nginx: `proxy_set_header Upgrade $http_upgrade;
   proxy_set_header Connection "upgrade";`), jinak se stránky načtou, ale tlačítka nereagují.
4. **Záloha**: `docker exec sql-trainer python -m app.backup` uloží `pg_dump` celé databáze do
   `DATA_PATH/backups/`; k tomu zálohuj celou složku `DATA_PATH` (`app.db` = účty a pokrok, `site.json` =
   nastavení). Obnova: `docker exec -i sql-trainer python -m app.backup --restore < soubor.dump`.
   Kontejner běží pod uživatelem `PUID` (ne root).
5. **Přechod ze starší verze se SQLite**: účty a pokrok zůstanou. „Moje databáze“ a kopie příkladů ze SQLite se
   nepřevádějí (studenti si je znovu nahrají); soubory zůstanou v `DATA_PATH/sandboxes/` a lze je smazat.

### Konfigurace
`config.toml` (vznikne při prvním spuštění z `config.example.toml`); každá hodnota jde přepsat proměnnou `SQLTRAINER_<SEKCE>_<KLÍČ>` (např. `SQLTRAINER_SERVER_PORT=9000`).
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

### Run in the browser (GitHub Codespaces)
No installation, a GitHub account is enough: [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/DarkKoNO/DBS_czu?quickstart=1).
The first creation takes a few minutes (packages, bundled PostgreSQL); then the application starts by itself in the
terminal *sql-trainer* and opens in a new browser tab (otherwise: the **PORTS** tab, port 8080, globe icon). The
address is private to your account. Stop: Ctrl+C, start again: `./start.sh`. Data in `data/` stay in the codespace.

### Run in your own Docker
`docker compose up -d --build`, then <http://localhost:8080>: the same as the installation on a computer (one user,
no login), with PostgreSQL inside the image (the same bundled server as on Windows; no SQLite in Docker). The port is
open on this computer only; switch on *Settings → More users* before opening it to others.

### More users (teacher and students)
*Settings → More users → Switch on* creates the administrator account (login, e-mail, password); from then on
everybody logs in with their own account (login or e-mail). Roles: student; teacher (*My students*: their own
students with progress, adding and importing students); administrator (*Users*: all accounts, roles, teachers).
Every account has a unique e-mail; every student has a teacher (by default the administrator). On PostgreSQL the
SQL of each user runs under their own database role. On a Windows server switch on *Access from other computers*
as well (after a restart). Accounts live in `data/app.db` (scrypt hashes).

### Run on a NAS (Portainer)
GitHub Actions builds `ghcr.io/darkkono/dbs_czu:latest` (amd64 + arm64) on every push to `master`. In Portainer:
*Stacks → Add stack → Repository* with compose path `portainer-stack.yml` and the variables `ADMIN_USER` /
`ADMIN_PASSWORD` / `ADMIN_EMAIL`, `DATA_PATH`, `PUID`/`PGID`, `PORT`. The stack starts with more users. Update with
*Pull and redeploy*. Publish via an HTTPS reverse proxy with WebSocket enabled. Back up with
`docker exec sql-trainer python -m app.backup` (pg_dump into `DATA_PATH/backups`) and the whole `DATA_PATH`.

### Tests
`.venv/bin/python -m pytest` – runs every example and exercise solution on SQLite and compares the results
(including colours) with the study document. PostgreSQL tests run when `SQLTRAINER_TEST_PG_HOST` (and `_PORT`,
`_DATABASE`, `_USER`, `_PASSWORD`) are set; `python tools/pg_server.py start` starts the bundled server and prints
them. `SQLTRAINER_TEST_BUNDLED=1` also runs the tests with a real bundled server (downloads ~50 MB).

### Structure
`app/db` – `Engine` interface, SQLite and PostgreSQL engines · `app/content` – YAML loader and Markdown ·
`app/ui` – NiceGUI pages · `content/` – the teaching content · `i18n/` – UI texts (a new language = a new file).
