# Plán: vlastní kopie databáze pro příklady a přibalený PostgreSQL

Schváleno vyučujícím 6. 12. 2026. Práce po fázích; každou fázi zakončit `pytest`, kontrolou v prohlížeči,
`docs/STATUS.md` (+ `ARCHITECTURE.md` / `OPERATIONS.md` / `CONTENT.md` podle změny), commitem a pushem.

## 0. Proč

Studenti ve výuce i u zkoušky pracují v **PostgreSQL**. Aplikace dnes lokálně i na NAS běží na SQLite a SQL
nepřekládá (příkaz jde do databáze beze změny), takže student ve skutečnosti píše dialekt SQLite. Rozdíly dnes
řeší `engines` u příkladů (`[postgres]` 13×, `[sqlite]` 23×, `[]` 29×) a rámečky „rozdíl SQLite / PostgreSQL“.
Automatický překlad (sqlglot) jsme zamítli: jen částečný, hlášky a chování by zůstaly ze SQLite.

Na obsahových stránkách se dnes pracuje nad **výukovou DB jen pro čtení**: každé spuštění (příklad v editoru,
Spustit i Zkontrolovat u cvičení) je jedna transakce zakončená ROLLBACKem, COMMIT se napodobuje savepointy
(`TclEmulator`). Nejde tedy zkoušet nic napříč spuštěními (opakovaný INSERT → chyba klíče, skutečný COMMIT…).
Skutečný COMMIT jde jen v konzoli relací A/B (dočasná kopie `ctx.scratch_db("tx")`) a v Playgroundu nad „mojí DB“.

Cíl: (1) každý příklad / cvičení má vlastní trvalou kopii DB, (2) lokálně běží opravdový PostgreSQL bez
instalace (přibalený), SQLite jen jako záloha, (3) na NAS PostgreSQL v Dockeru.

## 1. Fáze 1 – kopie příkladů a cvičení (SQLite i PostgreSQL)

**Stav: hotovo 6. 12. 2026** (ověřeno na SQLite; PostgreSQL část má testy v `tests/test_copies.py`, ověří se s
přibaleným serverem ve fázi 2). Chybové kódy E6001–E6007.


- **Kopie pro uživatele a příklad/cvičení**, trvalá (ne dočasná). Vzniká **líně** při prvním „Spustit“ v editoru
  (kdo jen čte, nic nevytvoří). Kopie = výuková DB se všemi datasety.
  - SQLite: soubor `data/sandboxes/<user>/<id příkladu>.db` (lokálně `<user>` = `local`, na webu `u<id>`),
    kopie souboru šablony (`copy_database`, už existuje: jedinečný `.tmp`, `os.replace` s opakováním).
  - PostgreSQL: schéma `<pg_schema>_sb_<user>__<id>` (mechanismus sandbox schémat už je v `postgres_engine.py`).
    Naměřeno na PG 19: kopie schématu se všemi datasety ≈ 0,13 s.
  - Kopie musí jít přes rozhraní `Engine` (UI nesahá na DB přímo). Rozšířit `Engine` o něco jako
    `example_copy(user_id, key) -> Sandbox`, `reset_copy(...)`, `drop_copies(user_id)`, `touch(...)`, úklid.
- **Příklad:** editor „Editovat příkaz“ běží v kopii. Pod editorem popisek „Pracuješ ve vlastní kopii – změny
  zůstávají“ a tlačítko **Obnovit data** (smaže kopii a vytvoří znovu ze vzoru). Výsledek zobrazený v kartě
  příkladu se dál počítá nad výukovou DB (stejný pro všechny).
- **Cvičení:** „Spustit“ v kopii cvičení (+ Obnovit data). **„Zkontrolovat“ vždy nad původními daty**
  (jako dnes, s rollbackem) a pod tlačítkem napsat „Kontroluje se nad původními daty“.
- **Konzole relací A/B:** stejná trvalá kopie příkladu (místo `scratch_db("tx")`), tlačítko Obnovit data.
  Tím se nejspíš vyřeší i otevřené body STATUS 2 a 3 (okna tabulek by měla ukazovat tu kopii – ověřit).
- **Poslední použití:** při každém spuštění v kopii obnovit čas (SQLite `os.utime`; PostgreSQL tabulka
  s časy použití kopií). Samotné čtení čas souboru nemění, proto explicitně.
- **Úklid:**
  - uživatel: Nastavení → „Smazat všechny moje kopie příkladů“;
  - administrátor (Nastavení, ukládá se do `data/site.json` přes `SiteSettings`): „Mazat nepoužívané kopie
    po N dnech“ (0 = nikdy; výchozí web 7, lokálně 0), informace o posledním úklidu (kdy, kolik, uvolněné
    místo), tlačítko „Uklidit teď“;
  - automaticky: při startu a pak **časovač v aplikaci** (např. každých 6 h; NiceGUI `app.timer` /
    asyncio úloha v `app.on_startup`). Žádný cron ani další kontejner. Nemazat kopie otevřené v konzoli A/B.
    Úklid nesmí běžet při načtení stránky.
- **Vrátit dočasné kopie z `%TEMP%`** (`state.build_engine`: `scratch_dir`) – vše má být v adresáři aplikace
  (`data/`), aby šel přenést. Ponechat rychlou kopii šablony a `_replace` s opakováním.
- **OneDrive:** neřešit přesunem. (a) Při startu z cesty obsahující OneDrive vypsat varování (konzole
  i jednou v aplikaci): „Aplikace běží ve složce OneDrive; pro spolehlivý běh ji přesuňte jinam.“
  (b) Když `_replace` i po opakování selže na zamčeném souboru (WinError 32/5), místo obecné E9001 hláška
  s **novým kódem** (registrovat v `app/errors.py` `CODES`, doplnit `OPERATIONS.md`) se stejnou radou.
- **Oprava obsahu:** `content/topics/dml/insert.yaml` tvrdí, že změny po „Editovat příkaz“ zůstanou
  v sandboxu – po fázi 1 to bude pravda; zkontrolovat i další texty („Jak používat tento web“, DML/TCL stránky).
- Testy: kopie vznikne líně, přežije další spuštění (INSERT dvakrát → chyba klíče), Obnovit data vrátí stav,
  Zkontrolovat nad původními daty, úklid podle stáří, drop při smazání účtu, oba enginy.

## 2. Fáze 2 – přibalený PostgreSQL lokálně

**Stav: hotovo 6. 12. 2026** (verze 0.3.0, `app/db/bundled.py`, kódy E7001–E7012). Odchylky od návrhu níže,
schválené vyučujícím: stahuje **aplikace** (ne `start.py`), kvůli Zkusit znovu v Nastavení a fázi 3; místo
`-A trust` **vygenerované heslo** (`data/postgres/password`). Zjištěno: `initdb` selže, když jsou **programy**
v cestě s diakritikou (`share/` se dostane do katalogu v kódování Windows), proto jsou programy v `runtime/`,
jen když je cesta ASCII, jinak per počítač v `%LOCALAPPDATA%\SQLTrainer\runtime` (jako venv). Data
s diakritikou a mezerami fungují. `SHOW data_directory` vrací cestu v cp1250, „náš server“ se proto pozná
podle obsahu `postmaster.pid`. Log serveru je v clusteru (`data/postgres/<verze>/server.log`).

Ověřeno pokusem 6. 12. 2026 (Windows 11, běžný uživatel, Python 3.14):
- Balíček **zonky embedded-postgres-binaries** z Maven Central:
  `https://repo1.maven.org/maven2/io/zonky/test/postgres/embedded-postgres-binaries-windows-amd64/<verze>/embedded-postgres-binaries-windows-amd64-<verze>.jar`
  (+ `.jar.sha1`). Verze 19.0.0 = 26 MB, uvnitř `postgres-windows-x86_64.txz` (bin, lib, share; 115 MB
  rozbaleno). Existují i balíčky pro macOS a Linux (`...-darwin-arm64v8`, `...-linux-amd64` apod.).
- `pgserver` (PyPI) **nejde**: poslední verze 2024, kola jen do Pythonu 3.12.
- Časy: stažení 4 s, rozbalení 2 s, `initdb` 5,6 s (42 MB, ~1000 souborů), start < 0,1 s, připojení 0,02 s,
  inicializace výukové DB 0,16 s, zastavení (`-m fast`) 5,8 s. Firewall se neozval (poslech jen 127.0.0.1).
- Aplikační `PostgresEngine` na něm funguje; celá sada testů s `SQLTRAINER_TEST_PG_*` prošla kromě
  `test_postgres_examples` (chyba testu, viz fáze 5).
- Pozor u pokusu: `subprocess.run(..., capture_output=True)` na `pg_ctl start` visí (server drží výstup);
  výstup posílat do souboru / `DEVNULL`.

Návrh:
- **Adresáře** (oba v `.gitignore`, aktualizace na ně nesahá):
  ```
  runtime/postgres-<verze>/   programy (stažené, dají se smazat a stáhnout znovu; jako venv)
  data/postgres/<hlavní verze>/   databázový cluster (uživatelská data)
  data/postgres/port.txt          použitý port
  ```
  `data/` je jediné, co se zálohuje / přenáší.
- **Kdo ho spouští:** aplikace (ne `start.bat`) při startu v lokálním režimu, když `database.engine` je nový
  režim např. `"bundled"` (výchozí lokálně). Stažení může dělat `start.py` (jako instalace balíčků) nebo
  aplikace – zvolit a zdůvodnit. Kontrolní součet SHA-1 povinně; kontrola volného místa (~200 MB).
- `initdb -U postgres -A trust -E UTF8 --no-locale`, `listen_addresses=127.0.0.1`, **`lc_messages` anglicky**
  (schváleno: hlášky stejné u všech, jako na fakultě a v materiálech).
- **Port:** výchozí 54329 (ne 5432). Před startem zkusit, zda je volný:
  - obsazený **naším** serverem (po pádu aplikace; poznat podle `postmaster.pid` v našem clusteru + připojení)
    → použít ho;
  - obsazený něčím jiným → zkusit 54330–54339, zvolený uložit do `port.txt`;
  - nic → SQLite.
  Uživatelovu vlastní instalaci PostgreSQL to neovlivní (vlastní programy, data i port).
- **Ukončení:** při zavření aplikace `pg_ctl stop -m fast`; při pádu najít běžící server při dalším startu
  (viz port); starý `postmaster.pid` bez procesu rozpoznat a smazat.
- **Záloha na SQLite** při jakémkoli selhání (offline první start, poškozené stažení, antivir, port, čas startu)
  – vždy **dát vědět**: konzole + hláška v aplikaci s novým kódem `E####` a důvodem; v Nastavení stav
  přibaleného PostgreSQL a tlačítko „Zkusit znovu“. Při dalším startu zkusit znovu.
- **Ověřit:** cesta s diakritikou a mezerami (`…\Databáze\…`, `OneDrive - CZU v Praze`) – pokus běžel v cestě
  bez diakritiky; spuštění jako administrátor (`pg_ctl` používá restricted token); antivir.
- Externí PostgreSQL v Nastavení **zůstává beze změny**, označit „pokročilé“. Potřebná práva: vlastník databáze
  nebo `GRANT CREATE ON DATABASE <db> TO <user>` (aplikace zakládá schémata, ne databáze); `CREATEDB`
  ani `CREATEROLE` nejsou potřeba.

## 3. Fáze 3 – přechod na novou verzi PostgreSQL (dělat spolu s fází 2)

**Stav: hotovo 6. 12. 2026.** Balíček zonky **nemá `pg_dump` ani `pg_restore`**. Vyučující schválil kopii
v Pythonu (`app/db/pg_transfer.py`): stará i nová verze běží současně na dvou portech, uživatelská schémata se
přenesou přes dvě spojení (collation, sekvence, funkce, tabulky + COPY, klíče, indexy, cizí klíče, pohledy,
triggery, hodnoty sekvencí). Nepodporované objekty převod zastaví před zápisem. Ověření: počty řádků **a** počty
objektů. Test 18.7 → 19.0 v `tests/test_bundled.py`.

- **Opravná verze** (19.0 → 19.x): data kompatibilní, jen vyměnit `runtime/`.
- **Hlavní verze** (19 → 20), při startu, když `data/postgres/19` < přibalená 20:
  1. spustit starou verzi (programy 19; chybí-li, stáhnout podle `PG_VERSION` v clusteru),
  2. `pg_dump` jen uživatelských dat (schémata „moje DB“ a kopií příkladů); výuková DB se vytvoří znovu,
  3. `initdb` do `data/postgres/20`, nahrát dump,
  4. ověřit počty tabulek / řádků, starý cluster přejmenovat na `19.zaloha`, uživateli oznámit,
  5. při chybě nic nemazat, běžet dál na 19 a oznámit.
- `progress.json` a nastavení se netýkají (nejsou v PostgreSQL).
- Test: simulovat přechod (dvě hlavní verze z Maven Central, např. 18 → 19).

## 4. Fáze 4 – více uživatelů, učitel, Docker s PostgreSQL

Přepracováno a schváleno vyučujícím 6. 12. 2026 (původně „služba `postgres` v compose“). Scénáře:
(1) kdokoli si aplikaci spustí ve svém Dockeru pro sebe – bez přihlášení, jako instalace na počítači;
(2) majitel (Docker i Windows) v Nastavení zapne **více uživatelů**, stane se administrátorem a přidává uživatele;
(3) výuka vyučujícího na NAS (Docker) nebo na Windows serveru.

- **4a – izolace uživatelů v PostgreSQL** (nalezený problém: studentovo SQL běželo pod rolí aplikace, šlo číst
  a mazat cizí schémata i výukovou DB a vypnout `statement_timeout`). Studentovo SQL běží pod vlastní rolí bez
  práv: `<schema>_u_<uživatel>` vlastní jen svá schémata („moje DB“, kopie), výuková DB patří roli
  `<schema>_teach` (běhy nad ní vždy ROLLBACK). Heslo rolí odvozené z hesla aplikace. Časový limit hlídá
  i aplikace (zrušení dotazu z klienta). Externí PostgreSQL bez `CREATEROLE` → jako dřív s varováním,
  více uživatelů nejde. Platí i pro jednoho uživatele.
- **4b – více uživatelů jako přepínač** v Nastavení (administrátor, `data/site.json`) místo `mode = local / web`:
  zapnutí = formulář prvního administrátora (login, e-mail, heslo), pokrok a „moje DB“ jednoho uživatele přejdou
  na jeho účet; vypnutí jen administrátor, účty zůstanou. Tajemství cookies se vygeneruje do `data/`.
  Windows: volba „Přístup z jiných počítačů“ (`0.0.0.0`, po restartu). `docker-compose.yml` (domácí použití)
  poslouchá jen na `127.0.0.1`, `portainer-stack.yml` startuje rovnou s více uživateli.
- **4c – učitel a studenti:** účet má povinně login, e-mail (jedinečný), heslo; přihlášení loginem nebo
  e-mailem. Student má učitele (výchozí administrátor). Učitel má vlastní menu s přehledem svých studentů a
  jejich pokroku a smí zakládat studenty (přiřadí se mu). Základ pro budoucí testy.
- **4d – Docker jen s PostgreSQL:** přibalený PostgreSQL přímo v image (stejně jako na Windows, programy pro
  Linux v image, data v `data/postgres`), jeden kontejner; bez zálohy na SQLite (chyba → aplikace skončí
  s kódem). `pg_dump` v image kvůli zálohám. Data SQLite na NAS („moje DB“, kopie) se nepřevádějí.
- Návod v `docs/OPERATIONS.md` a `README.md` (Docker pro sebe, NAS, Windows server, zálohy, nová verze PostgreSQL).

## 5. Fáze 5 – obsah pro PostgreSQL

**Hotovo 6. 12. 2026 (verze 0.5.0)**, popis v `docs/STATUS.md`, kap. 2.

- Oprava testu `tests/test_examples.py::test_postgres_examples`: přeskočit / zvlášť ověřit scénáře
  (`ex.steps` → `prep.timeline`, `prep.result` je `None`).
- Scénáře, které se na PG 19 chovají jinak (z pokusu):
  - `lock-immediate` (locking): `BEGIN IMMEDIATE` je jen SQLite → na PG syntaktická chyba; doplnit
    variantu PG (`LOCK TABLE` / `SELECT … FOR UPDATE`) nebo `engines`;
  - `sch-interleaved` (schedules): na PG B čeká na zámek a pak „current transaction is aborted“; SQLite
    zamyká celou DB, PG řádky – ověřit text kroků;
  - `tx-ddl` (autocommit): poslední krok `relation "note" does not exist` (DDL se v PG vrací ROLLBACKem) –
    ověřit, že to výklad tak říká.
- Projít příklady `[sqlite]` (EXPLAIN QUERY PLAN, ROWID…) a doplnit PG variantu, kde dává smysl; projít `[postgres]`.

- **PostgreSQL je hlavní databáze.** Když aplikace běží na SQLite (záloha nebo volba), každý příklad / cvičení,
  jehož výsledek nebo chování se na SQLite liší od PostgreSQL (nebo na SQLite nejde), dostane **výrazné
  upozornění v červeném rámečku**: co přesně se liší a že důvodem je záloha na SQLite. Podklad: `engines`
  a nové pole v YAML s popisem rozdílu (cs + en); test hlídá, že každý příklad omezený na jeden engine
  rozdíl popisuje.

## 6. Fáze 6 – závěrečné ověření na všech databázích (doplněno 6. 12. 2026 na přání vyučujícího)

**Automatická část hotová 6. 12. 2026** (`any_engine`, `tests/test_engines.py`); ruční průchod externího PostgreSQL v prohlížeči zbývá na závěrečné testování vyučujícím.

- Znovu projít **všechny testy** a **všechny příklady a cvičení** na: (a) SQLite, (b) přibaleném PostgreSQL,
  (c) PostgreSQL připojeném **jako externí** (Nastavení → externí PostgreSQL; pro test se použije přibalený
  server přes jeho port, jako by to byl cizí server).
- Doplnit chybějící automatické testy: parametrizace přes enginy (`sqlite`, `pg_bundled`, `pg_external`),
  test přepnutí na externí PostgreSQL a zpět, test zálohy na SQLite (přibalený PG nedostupný → SQLite
  + oznámení + červené rámečky u rozdílných příkladů).
- Ruční kontrola v prohlížeči ve všech třech režimech (světlý i tmavý, > 1440 px).

## Později

- Playground: připojení vlastní (projektové) databáze studenta – údaje, síťový přístup z NAS.
