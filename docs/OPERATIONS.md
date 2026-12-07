# Provoz – spuštění, konfigurace, nasazení, chyby

## 1. Lokálně (Windows)
- Spuštění: `start.bat` (Linux/macOS `./start.sh`).
- **Python:** potřeba 3.11+. Když chybí, `start.bat` nabídne instalaci přes winget.
- **Virtuální prostředí:** při prvním startu vznikne `.venv` a nainstalují se balíčky. Pokud je `.venv`
  z jiného počítače (synchronizace OneDrive), použije se `%LOCALAPPDATA%\SQLTrainer\venv`.
- **Aktualizace:** při startu se zkontroluje GitHub a před aktualizací se aplikace zeptá (`[update]`
  v `config.toml`). Přepínače `--update` / `--no-update`, proměnná `SQLTRAINER_SKIP_UPDATE=1`.
- **Databáze:** přibalený PostgreSQL. První start ho stáhne z Maven Central (asi 25 MB, ověřený SHA-1),
  vytvoří databázi a spustí server (asi 20 s); další starty < 1 s. Při zavření aplikace se server zastaví
  (`pg_ctl stop -m fast`, pár sekund), i když se aplikace ukončí násilím (zavřené okno, Správce úloh): to zařídí
  hlídač `app/db/pg_watchdog.py`. Po zavření aplikace tedy nemá běžet žádný `postgres.exe`.
- **Ukončení:** zavřít okno prohlížeče (aplikace skončí asi do 15 s, `app/browser_exit.py`) nebo okno `start.bat`.
  Bez internetu / při chybě běží aplikace na SQLite a napíše kód E70xx s důvodem.
- **Prohlížeč:** otevře se `http://localhost:8080`.
- **Vývoj:**
  - `SQLTRAINER_DEV=1` zapne automatické načtení po změně kódu;
  - konfigurace pro náhled jsou v `.claude/launch.json`: `sql-trainer` na portu 8090 (local) a
    `sql-trainer-web` na portu 8092 (web, vývojový secret).

### GitHub Codespaces
- `.devcontainer/devcontainer.json`: obraz `mcr.microsoft.com/devcontainers/python:3.12` (uživatel `vscode`, ne root,
  což PostgreSQL potřebuje). Odkaz pro studenty: `https://codespaces.new/DarkKoNO/DBS_czu?quickstart=1` (README).
- **Vytvoření** (`postCreateCommand`): `python3 start.py --no-update --prepare` = venv, balíčky a stažení PostgreSQL
  bez spuštění aplikace.
- **Každé připojení** (`postAttachCommand`): `.devcontainer/start-app.sh` spustí `start.py --no-update` v terminálu
  *sql-trainer*; když už aplikace odpovídá na `/healthz`, jen napíše, kde je (druhé okno nespustí druhou kopii).
- Port 8080 se přesměruje a otevře v prohlížeči (`portsAttributes`, `openBrowser`); porty PostgreSQL 54329–54339
  tiše. Aplikace dál poslouchá jen na 127.0.0.1 (režim local, jeden uživatel); přesměrovaný port je soukromý.
- Proměnné v kontejneru: `SQLTRAINER_SERVER_OPEN_BROWSER=false`, `SQLTRAINER_SERVER_EXIT_ON_BROWSER_CLOSE=false`
  (zavřená karta aplikaci neukončí), `SQLTRAINER_UPDATE_CHECK=false` (codespace je git clone, aktualizace `git pull`).
- Ověřeno v Dockeru na stejném obrazu (instalace, start, dotaz v Playgroundu přes přesměrovaný port); v samotném
  Codespaces se automatické otevření karty ověří až po pushi.

## 2. Konfigurace

**Pořadí priorit:** výchozí hodnoty v kódu (`app/config.py`) → `config.toml` → proměnné prostředí
`SQLTRAINER_<SEKCE>_<KLÍČ>` (např. `SQLTRAINER_SERVER_PORT=9000`, `SQLTRAINER_MODE=web`) → nastavení
uložené v aplikaci (`data/site.json`).

`config.toml` je **vlastní nastavení uživatele**: není v gitu (`.gitignore`) a aktualizace na něj nesahají. V gitu je
jen vzor `config.example.toml` s výchozími hodnotami a komentáři; `start.py` (`ensure_config`) z něj při prvním
startu `config.toml` vytvoří. Chybný `config.toml` z verzí 0.3.0–0.5.1 (bez prohlížeče, port 8091, bez kontroly
aktualizací) při startu nahradí vzorem. Vzor musí mít výchozí hodnoty (`port = 8080`, `open_browser = true`,
`[update] check = true`), hlídá to `tests/test_config.py`. Docker `config.toml` nepoužívá (jen výchozí hodnoty a
proměnné prostředí).

Stránka *Nastavení* přepisuje `config.toml` celý (bez komentářů). Hodnotu, která přišla jen z proměnné prostředí
(např. port a vypnutý prohlížeč náhledu v `.claude/launch.json`), do souboru **nezapíše**; zapíše ji jen tehdy,
když ji uživatel v aplikaci změnil.

| sekce / klíč | význam |
|---|---|
| `mode` | `local` (jeden uživatel; více uživatelů zapne administrátor v Nastavení) / `web` (více uživatelů vynuceně, NAS) |
| `server.host`, `server.port` | adresa a port; jiná adresa než 127.0.0.1 platí jen s více uživateli (v Nastavení *Přístup z jiných počítačů*, v Dockeru vždy `0.0.0.0`) |
| `server.open_browser` | local: otevřít prohlížeč |
| `server.exit_on_browser_close` | local, jeden uživatel: zavření okna prohlížeče aplikaci ukončí (asi po 15 s bez připojeného prohlížeče; obnovení a přechod mezi stránkami nevadí), zavře se i okno `start.bat`; výchozí `true` |
| `server.storage_secret` | podepisuje cookies přihlášení; nepovinné: prázdné = vygeneruje se jednou do `data/storage_secret`; je-li zadané, aspoň 16 znaků a ne zástupný text |
| `ui.default_language`, `ui.font_scale` | výchozí jazyk a velikost písma |
| `database.engine` | `bundled` (přibalený PostgreSQL, výchozí) / `sqlite` / `postgres` (externí, pokročilé) |
| `database.bundled_port` | první zkoušený port přibaleného PostgreSQL (54329), pak dalších 10 |
| `database.bundled_start_timeout_s` | jak dlouho čekat na start serveru (30 s), pak SQLite |
| `database.sqlite_path` | soubor výukové databáze (výchozí `data/cinema.db`) |
| `database.pg_*` | PostgreSQL; heslo jen v `SQLTRAINER_PG_PASSWORD` nebo `secrets.toml` |
| `limits.query_timeout_s`, `limits.max_rows` | limity dotazů |
| `limits.copies_cleanup_interval_h` | jak často aplikace maže nepoužívané kopie příkladů (výchozí 6 h); počet dní nastaví administrátor v Nastavení |
| `support.email` | výchozí e-mail v chybových hláškách (v Nastavení ho administrátor změní, uloží se do `data/site.json`) |
| `update.*` | kontrola aktualizace při startu (local) |

**Proměnné prostředí navíc:**
- `SQLTRAINER_ADMIN_USER`, `SQLTRAINER_ADMIN_PASSWORD`, `SQLTRAINER_ADMIN_EMAIL`: první administrátor
  (jen `mode = web` a jen dokud neexistuje žádný účet);
- `SQLTRAINER_DOCKER=1`: nastavuje image; bez zálohy na SQLite, `0.0.0.0`;
- `SQLTRAINER_PG_PASSWORD`: heslo k PostgreSQL;
- `NICEGUI_STORAGE_PATH`: úložiště session.

**Složka `data/`** není v gitu a v Dockeru je to volume:

| soubor | obsah |
|---|---|
| `cinema.db` | výuková databáze |
| `sandboxes/` | databáze uživatelů (`<user>.db`) a jejich kopie příkladů (`<user>/<klíč>.db`) |
| `app.db` | účty (login, e-mail, hash hesla, role, učitel) a jejich pokrok |
| `progress.json` | pokrok jednoho uživatele (bez přihlášení) |
| `site.json` | nastavení z aplikace (mj. `multi_user`, `single_user_account`) |
| `storage_secret` | vygenerované tajemství pro cookies přihlášení (neposílat dál) |
| `backups/` | zálohy `python -m app.backup` (`sqltrainer-<datum>.dump`) |
| `erd_layouts/` | rozmístění diagramu uložené na serveru |
| `postgres/` | přibalený PostgreSQL: `<verze>/` cluster (+ `server.log`), `password`, `port.txt`, logy `initdb.log`, `pg_ctl.log`; po přechodu na novou verzi `<stará>.zaloha/` (po kontrole lze smazat) |
| `.nicegui/` | session (v Dockeru) |

**Zálohujte celou složku `data/`** (přibalený PostgreSQL při kopírování zastavte = zavřete aplikaci).

**Programy přibaleného PostgreSQL** jsou v `runtime/` vedle aplikace, nebo v `%LOCALAPPDATA%\SQLTrainer\runtime`,
když cesta k aplikaci obsahuje diakritiku (initdb tam nefunguje). Dají se kdykoli smazat, příští start je stáhne
znovu. Ruční ovládání: `python tools/pg_server.py start | stop | env` (vypíše `SQLTRAINER_TEST_PG_*` pro testy).

**Řešení potíží s přibaleným PostgreSQL:** kód v hlášce (tabulka níže), podrobnosti v `data/postgres/initdb.log`,
`pg_ctl.log` a `data/postgres/<verze>/server.log`. Server poslouchá jen na 127.0.0.1, firewall se neptá.
Antivir může blokovat `postgres.exe` (E7006).

## 3. Více uživatelů: Docker, NAS, Windows server
**Docker pro sebe** (`docker-compose.yml`): jeden uživatel, port jen na 127.0.0.1, data ve svazku
`sql-trainer-data`. PostgreSQL běží uvnitř kontejneru (přibalený server jako na Windows, programy už v image);
SQLite v Dockeru není – když PostgreSQL nenaběhne, kontejner skončí s kódem E70xx v logu.

**NAS (Portainer):** image sestavuje GitHub Actions: `ghcr.io/darkkono/dbs_czu:latest` (amd64 + arm64). Postup je
v `README.md`, sekce „Provoz na NAS (Portainer)“:
- stack z repozitáře, soubor `portainer-stack.yml` (`SQLTRAINER_MODE=web` = více uživatelů vynuceně);
- proměnné `ADMIN_USER` / `ADMIN_PASSWORD` / `ADMIN_EMAIL`, `DATA_PATH`, `PUID` / `PGID`, `PORT`, nepovinně
  `SQLTRAINER_SECRET`;
- aktualizace přes „Pull and redeploy“; `stop_grace_period: 30s` nechá PostgreSQL čistě skončit;
- HTTPS reverse proxy s povoleným **WebSocket**, jinak tlačítka nereagují.

**Windows server:** běžná instalace (`start.bat`), v aplikaci *Nastavení → Více uživatelů → Zapnout*, pak
*Přístup z jiných počítačů* a restart (Windows se zeptá na firewall). Do internetu jen přes HTTPS proxy.

**Kontrola stavu:** `GET /healthz` vrací `ok`. Kontejner běží pod uživatelem `PUID:PGID`, ne jako root.

**Záloha a obnova (Docker):**
- `docker exec sql-trainer python -m app.backup` → `pg_dump -Fc` celé databáze do `data/backups/`
  (`--stdout` pošle zálohu na výstup); k tomu zálohovat `app.db`, `site.json`, `storage_secret`;
- obnova: `docker exec -i sql-trainer python -m app.backup --restore < soubor.dump`
  (`pg_restore --clean --if-exists --no-owner --single-transaction`; role uživatelů vzniknou samy při dalším
  použití a schémata se jim předají);
- bez Dockeru: zavřít aplikaci a zkopírovat celou složku `data/`.

**Nová hlavní verze PostgreSQL:** aplikace ji převede sama při startu (stará i nová verze běží souběžně, kap. 4.1
v ARCHITECTURE). Ve stacku nic neměnit; starý cluster zůstane jako `data/postgres/<verze>.zaloha/`.

**Přechod ze starší verze image se SQLite:** účty a pokrok (`app.db`) zůstanou. „Moje databáze“ a kopie příkladů
ze SQLite se nepřevádějí; soubory v `data/sandboxes/` a `data/cinema.db` lze po kontrole smazat.

## 4. Úkoly administrátora a učitele v aplikaci
| úkol | kde |
|---|---|
| zapnout / vypnout více uživatelů, přístup z jiných počítačů | *Nastavení → Více uživatelů* |
| uživatelé, role, učitel studenta, nová hesla, mazání, import CSV | záhlaví → účet → *Uživatelé* (`/users`, admin) |
| vlastní studenti a jejich pokrok, zakládání a import studentů, nové heslo | záhlaví → účet → *Moji studenti* (`/students`, učitel) |
| e-mail pro chybové hlášky | *Nastavení → Kontakt na administrátora* |
| výchozí rozmístění datového modelu | *Nastavení → Rozmístění datového modelu* (`/erd-editor`) |
| databáze (přibalený PostgreSQL / SQLite / externí PostgreSQL), stav, Zkusit znovu | *Nastavení → Databáze* (v Dockeru bez SQLite) |
| úklid kopií příkladů (po N dnech, Uklidit teď, poslední úklid) | *Nastavení → Kopie příkladů* (více uživatelů výchozí 7 dní, jeden uživatel 0 = nikdy) |

Bez Dockeru s jedním uživatelem se rozmístění diagramu ukládá do `app/db/datasets/<název>/erd_layout.yaml`
(na server se dostane commitem a pushem). S více uživateli a v Dockeru do `data/erd_layouts/` a platí hned.

## 5. Chybové kódy

Každá technická chyba má jedinečný kód. Uživatel ho uvede administrátorovi. Kód se vyhledá v repozitáři
(např. `E2002`) a vede právě na jedno místo v kódu. Seznam je v `app/errors.py` (`CODES`). Nový kód přidejte tam
a použijte ho jen na jednom místě. Test `tests/test_errors.py` to hlídá.

| kód | kde / kdy |
|---|---|
| E0000 | není chyba: ukázka hlášky v Nastavení |
| E1001 | Moje databáze: vymazání a nahrání ukázkových databází selhalo |
| E1002 | nastavená databáze (PostgreSQL) není dostupná, používá se SQLite |
| E2001 | Nastavení: vytvoření / použití SQLite souboru selhalo |
| E2002 | Nastavení: test připojení k PostgreSQL selhal |
| E2003 | Nastavení: kontrola schématu PostgreSQL před inicializací selhala |
| E2004 | Nastavení: přepnutí na PostgreSQL selhalo |
| E2005 | Nastavení: import pokroku – soubor není soubor s pokrokem |
| E2006 | Nastavení: uložení kontaktu administrátora selhalo |
| E2007 | Nastavení: inicializace PostgreSQL selhala |
| E2008 | Nastavení: zapnutí více uživatelů selhalo |
| E2009 | Nastavení: vypnutí více uživatelů selhalo |
| E2010 | Nastavení: uložení přístupu z jiných počítačů selhalo |
| E3001 | Uživatelé: import CSV selhal |
| E4001 | Obsah: soubor stránky obsahuje chyby (zobrazí se na stránce) |
| E5001 | Datový model: uložení výchozího rozmístění selhalo |
| E6001 | Kopie příkladu: vytvoření kopie při Spustit selhalo |
| E6002 | Kopie příkladu: Reset databáze selhal |
| E6003 | Kopie příkladu: soubor databáze drží jiný program (OneDrive, antivir) i po opakování – přesunout aplikaci mimo OneDrive |
| E6004 | Nastavení: smazání všech mých kopií selhalo |
| E6005 | Nastavení: Uklidit teď (úklid kopií) selhal |
| E6006 | automatický úklid kopií selhal (jen log a údaj o posledním úklidu v Nastavení) |
| E6007 | Nastavení: uložení počtu dní pro úklid kopií selhalo |
| E7001 | přibalený PostgreSQL: stažení selhalo (bez internetu) → SQLite |
| E7002 | přibalený PostgreSQL: kontrolní součet SHA-1 nesedí (soubor smazán) → SQLite |
| E7003 | přibalený PostgreSQL: málo místa na disku pro programy → SQLite |
| E7004 | přibalený PostgreSQL: porty 54329–54339 obsazené → SQLite |
| E7005 | přibalený PostgreSQL: `initdb` selhal (`data/postgres/initdb.log`) → SQLite |
| E7006 | přibalený PostgreSQL: server se nespustil / nestihl spustit (`server.log`, antivir) → SQLite |
| E7007 | přibalený PostgreSQL: stažený balíček je poškozený → SQLite |
| E7008 | přibalený PostgreSQL: pro tuto verzi / počítač není balíček → SQLite |
| E7009 | přibalený PostgreSQL: data jsou z novější verze než aplikace (aktualizovat aplikaci) → SQLite |
| E7010 | přibalený PostgreSQL: neočekávaná chyba při startu → SQLite |
| E7011 | přibalený PostgreSQL: převod dat na novou hlavní verzi selhal, běží stará verze, nic se nesmazalo |
| E7012 | Nastavení: Použít přibalený PostgreSQL / Zkusit znovu selhalo |
| E9001 | neočekávaná chyba aplikace v události stránky (detail v logu serveru) |

**Rozsah:** chyby ve studentově SQL nebo RA (syntaxe, neexistující tabulka) kód nemají. Jsou to chyby
studenta a hlášky databáze zůstávají anglicky. **Log:** neočekávané chyby se zapisují do výstupu serveru
(`docker compose logs`, okno `start.bat`) s kódem a celým tracebackem.
