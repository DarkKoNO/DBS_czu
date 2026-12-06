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
  (`pg_ctl stop -m fast`, pár sekund); když se aplikace ukončí násilím, další start běžící server najde a použije.
  Bez internetu / při chybě běží aplikace na SQLite a napíše kód E70xx s důvodem.
- **Prohlížeč:** otevře se `http://localhost:8080`.
- **Vývoj:**
  - `SQLTRAINER_DEV=1` zapne automatické načtení po změně kódu;
  - konfigurace pro náhled jsou v `.claude/launch.json`: `sql-trainer` na portu 8090 (local) a
    `sql-trainer-web` na portu 8092 (web, vývojový secret).

## 2. Konfigurace

**Pořadí priorit:** výchozí hodnoty v kódu (`app/config.py`) → `config.toml` → proměnné prostředí
`SQLTRAINER_<SEKCE>_<KLÍČ>` (např. `SQLTRAINER_SERVER_PORT=9000`, `SQLTRAINER_MODE=web`) → nastavení
uložené v aplikaci (`data/site.json`).

| sekce / klíč | význam |
|---|---|
| `mode` | `local` / `web` |
| `server.host`, `server.port` | adresa a port (web: `0.0.0.0`) |
| `server.open_browser` | local: otevřít prohlížeč |
| `server.storage_secret` | **web: povinné**, aspoň 16 znaků, ne zástupný text. Podepisuje cookies přihlášení |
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
- `SQLTRAINER_ADMIN_USER`, `SQLTRAINER_ADMIN_PASSWORD`: první administrátor;
- `SQLTRAINER_PG_PASSWORD`: heslo k PostgreSQL;
- `NICEGUI_STORAGE_PATH`: úložiště session.

**Složka `data/`** není v gitu a v Dockeru je to volume:

| soubor | obsah |
|---|---|
| `cinema.db` | výuková databáze |
| `sandboxes/` | databáze uživatelů (`<user>.db`) a jejich kopie příkladů (`<user>/<klíč>.db`) |
| `app.db` | účty a pokrok (web) |
| `progress.json` | pokrok (local) |
| `site.json` | nastavení z aplikace |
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

## 3. Server / NAS (Portainer)
Image sestavuje GitHub Actions: `ghcr.io/darkkono/dbs_czu:latest` (amd64 + arm64). Podrobný postup je
v `README.md`, sekce „Provoz na NAS (Portainer)“:
- stack z repozitáře, soubor `portainer-stack.yml`;
- proměnné `SQLTRAINER_SECRET`, `ADMIN_USER` / `ADMIN_PASSWORD`, `DATA_PATH`, `PUID` / `PGID`, `PORT`;
- aktualizace přes „Pull and redeploy“;
- HTTPS reverse proxy s povoleným **WebSocket**, jinak tlačítka nereagují.

**Kontrola stavu:** `GET /healthz` vrací `ok`. Kontejner běží pod uživatelem `PUID:PGID`, ne jako root.

## 4. Úkoly administrátora v aplikaci
| úkol | kde |
|---|---|
| uživatelé, role, nová hesla, import CSV | záhlaví → účet → *Uživatelé* (`/users`) |
| e-mail pro chybové hlášky | *Nastavení → Kontakt na administrátora* |
| výchozí rozmístění datového modelu | *Nastavení → Rozmístění datového modelu* (`/erd-editor`) |
| databáze (přibalený PostgreSQL / SQLite / externí PostgreSQL), stav, Zkusit znovu | *Nastavení → Databáze* |
| úklid kopií příkladů (po N dnech, Uklidit teď, poslední úklid) | *Nastavení → Kopie příkladů* (web výchozí 7 dní, lokálně 0 = nikdy) |

Lokálně se rozmístění diagramu ukládá do `app/db/datasets/<název>/erd_layout.yaml`. Na server (NAS) se dostane
commitem a pushem na GitHub. Na serveru se ukládá do `data/erd_layouts/` a platí hned.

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
| E3001 | Uživatelé: import CSV selhal |
| E4001 | Obsah: soubor stránky obsahuje chyby (zobrazí se na stránce) |
| E5001 | Datový model: uložení výchozího rozmístění selhalo |
| E6001 | Kopie příkladu: vytvoření kopie při Spustit selhalo |
| E6002 | Kopie příkladu: Obnovit data selhalo |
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
