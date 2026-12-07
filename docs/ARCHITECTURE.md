# Technická dokumentace – architektura

Tento dokument popisuje, **kde co je, jak to funguje a proč je to tak udělané**. Je určený pro vyučujícího
i pro další práci s AI asistentem. Doplňuje:

- `SPEC.md`: původní zadání (cíle, formát obsahu, plán kroků). Aktuální stav ale popisuje `docs/STATUS.md`.
- `docs/CONTENT.md`: jak psát a upravovat obsah (YAML).
- `docs/OPERATIONS.md`: provoz, konfigurace, nasazení, chybové kódy.
- `docs/STATUS.md`: co je hotové, co chybí a co se rozhodlo.

---

## 1. Přehled

SQL Trainer je webová aplikace v Pythonu nad frameworkem **NiceGUI 4** (FastAPI + Vue/Quasar v prohlížeči,
komunikace přes WebSocket). Má dva režimy:

| | **local** (výchozí) | **web** (server, Docker, NAS) |
|---|---|---|
| spuštění | `start.bat` / `start.sh` → `start.py` | Docker image `ghcr.io/darkkono/dbs_czu` |
| uživatelé | jeden (`local`), bez přihlášení | účty s přihlášením, role student / učitel / admin |
| pokrok | `data/progress.json` | tabulka `progress` v `data/app.db` (per účet) |
| vlastní databáze | `data/sandboxes/local.db` | `data/sandboxes/u<id účtu>.db` |
| kopie příkladů | `data/sandboxes/local/<klíč>.db` | `data/sandboxes/u<id účtu>/<klíč>.db` |
| nastavení DB | kdokoli | jen administrátor |

**Hlavní zásady:**
1. **Obsah je jen v YAML** (`content/`), Python obsah nezná. Nová stránka znamená nový YAML soubor a řádek v menu.
2. **UI nesahá na databázi přímo**, jen přes rozhraní `Engine` (`app/db/engine.py`). Díky tomu funguje SQLite i PostgreSQL.
3. **Každý příklad a každé řešení se spouští v testech** (`tests/test_examples.py`). Výsledky se porovnávají
   se studijním dokumentem (`tests/fixtures/study_material.json`).
4. **Výuková databáze je jen pro čtení:** každý příkaz nad ní skončí ROLLBACK. Zapisovat jde jen do vlastní
   databáze uživatele.

## 2. Mapa adresářů

```
start.py, start.bat, start.sh   bootstrap: Python, venv, balíčky, kontrola aktualizace, spuštění (--prepare: jen instalace)
.devcontainer/                  GitHub Codespaces: instalace při vytvoření, automatický start (start-app.sh)
updater.py                      aktualizace z GitHubu (git fast-forward / ZIP přes GitHub API)
config.toml                     výchozí konfigurace (přepíše ji env SQLTRAINER_<SEKCE>_<KLÍČ>)
app/
  main.py                       routy (@ui.page), ochrana přihlášením (guard), /healthz, start serveru
  state.py                      AppState: konfigurace, engine, obsah, auth, účty, site settings
  config.py                     načtení config.toml + env, malý TOML writer
  site_settings.py              nastavení měněná v aplikaci (data/site.json), např. e-mail administrátora
  errors.py                     chybové kódy E#### a hlášky „kontaktujte administrátora“
  auth.py, accounts.py          přihlášení (NoAuth / PasswordAuth), účty v data/app.db (scrypt)
  progress.py                   pokrok ve cvičeních (soubor / účet)
  checker.py                    kontrola řešení cvičení (SQL i RA)
  highlight.py                  pravidla barevného zvýraznění tabulek (registry)
  tables.py                     výpočet tabulek příkladů (cache nad výukovou DB)
  i18n.py                       překlady UI (i18n/cs.yaml, i18n/en.yaml)
  content/  loader.py           načtení a validace YAML (chyby → stránka s chybou, aplikace běží dál)
            model.py            dataclasses obsahu (Topic, Example, Exercise, MenuItem …)
            markdown.py         Markdown + rozšíření ([[tabulka]], {{g|barva}}, ```sql, ```ra, ```rel, ```relschema, {{er:id}})
            diagram.py          konceptuální (E-R) diagramy: validace `diagrams:` a model pro cm.js;
                                `notation: relational` = relační schéma (text + obrázek přes erd.js)
            relschema.py        textový zápis relačního schématu jako v testu: rel(#klíč, *povinný), r[a] ⊆ s[b]
  db/       engine.py           rozhraní Engine, Sandbox, výsledky, společné funkce
            sqlite_engine.py    SQLite (výchozí): šablona data/cinema.db, sandboxy = kopie souboru
            postgres_engine.py  PostgreSQL (přibalený i externí): schéma <pg_schema>, sandboxy <pg_schema>_sb_<user>
            bundled.py          přibalený PostgreSQL: stažení (SHA-1), initdb, port, start / stop, přechod na novou verzi
            pg_transfer.py      kopie uživatelských schémat mezi dvěma servery (přechod na novou hlavní verzi)
            datasets.py         ukázkové databáze jako složky
            datasets/<název>/   dataset.yaml, sqlite.sql, postgres.sql, data.sql, erd_layout.yaml
            collation.py        česká collation pro SQLite (chová se jako ICU cs-CZ v PostgreSQL)
  ra/       parser.py           parser relační algebry (notace RA Query editoru portálu DBS)
            translate.py        RA → SQL (čitelné SQL; kroky X := … → WITH)
            from_sql.py         SQL → RA (tlačítko „Převést do RA“ v playgroundu)
            errors.py           chybové hlášky RA pro studenty
  ui/       layout.py           rámec stránky: záhlaví, menu (s oblíbenými), okna tabulek
            context.py          PageContext: jazyk, uživatel, databáze stránky, pokrok, oblíbené
            topic_page.py       stránka tématu (teorie, boxy, příklady, cvičení)
            example_card.py     karta příkladu (výsledek, zvýraznění, „Editovat příkaz“)
            exercise_card.py    karta cvičení (editor, Zkontrolovat, Nápověda, Řešení)
            quiz_card.py        karta kvízu (type: quiz): možnosti, Zkontrolovat, Zkusit znovu, Řešení
            card_tools.py       tlačítka Tabulky + Diagram u karet
            buttons.py          st_button: jednotný vzhled všech akčních tlačítek (třída st-btn v theme.py)
            sql_editor.py, ra_editor.py   editory (CodeMirror) a spouštění
            schema_panel.py     seznam tabulek a sloupců (klik vloží název do editoru)
            table_window.py     plovoucí okna (data tabulky, datový model)
            erd.py, erd_editor.py   model datového modelu pro prohlížeč, editor rozmístění
            playground_page.py  playground SQL + RA, výběr databáze, převod SQL → RA
            practice_page.py    všechna cvičení, smíšený test
            transactions.py     TCL: časová osa scénáře, konzole dvou relací
            settings_page.py, account_pages.py, mydb.py, search_page.py …
            theme.py            globální CSS a JavaScript (drag oken, menu, vkládání názvů)
  static/   erd.js              kreslení datového modelu (relační schéma z DB) v prohlížeči
            cm.js               kreslení konceptuálních (E-R) diagramů z obsahu (4 notace)
            vendor/viz-standalone.js   Graphviz (viz.js 3.4.0, MIT) pro automatické rozmístění
content/  menu.yaml, topics/<skupina>/<id>.yaml
i18n/     cs.yaml, en.yaml
tests/    pytest; fixtures/ = kopie podkladů potřebné pro testy
tools/    content_report.py  přehled pokrytí obsahu; pg_server.py  ruční start / stop přibaleného PostgreSQL
runtime/  (není v gitu) programy přibaleného PostgreSQL (jako venv: dají se smazat, stáhnou se znovu)
docs/     tato dokumentace
Dockerfile, docker-entrypoint.sh, docker-compose.yml, portainer-stack.yml, .github/workflows/docker.yml
data/     (není v gitu) databáze, účty, sandboxy, nastavení; v Dockeru je to volume
```

## 3. Běh aplikace

1. **`start.py`** ověří Python (3.11+) a zkontroluje novou verzi (`updater.py`). Najde nebo vytvoří venv: `.venv`,
   nebo `%LOCALAPPDATA%\SQLTrainer\venv`, když je `.venv` z jiného počítače přes OneDrive. Doinstaluje
   `requirements.txt` a spustí `python -m app.main`. V Dockeru se volá `app.main` přímo.
2. **`app/main.py: main()`**:
   - načte konfiguraci; tajemství cookies (`storage_secret`) vezme z konfigurace (slabé → odmítne start),
     jinak ho vygeneruje jednou do `data/storage_secret` (`main.storage_secret`);
   - vytvoří `AppState` (`state.create_state`): engine, obsah, účty a prvního administrátora
     (`AppState.apply_users`, viz kap. 8); v Dockeru bez zálohy na SQLite (selhání PostgreSQL = konec s kódem);
   - adresa poslechu (`main.listen_host`): jiná než 127.0.0.1 jen s více uživateli (nebo v Dockeru);
   - ze složky OneDrive vypíše varování (`state.in_onedrive`; v aplikaci jednou za start, `layout.frame`);
   - zaregistruje časovač úklidu kopií příkladů (`copies.periodic` v `app.on_startup`);
   - nainstaluje CSS a JS (`theme.install`), zaregistruje `/static` a globální zachycení chyb a spustí `ui.run`.
3. **Každá stránka** je funkce s `@ui.page`. S více uživateli nejdřív projde `guard()`: bez přihlášení
   přesměruje na `/login`, při vynucené změně hesla na `/account`, podle role omezí přístup. Pak se zavolá
   `xxx_page(state, …)`, která uvnitř `with frame(...) as ctx:` staví obsah.
4. **`frame()`** (`ui/layout.py`) vytvoří `PageContext` a postaví záhlaví, levé menu a vrstvu plovoucích oken.
   Zaregistruje události z prohlížeče:
   - `table_click`: otevřít okno tabulky;
   - `tw_moved`: poloha a velikost okna;
   - `erd_pos`: přesun tabulky v datovém modelu;
   - `fav_toggle`: oblíbené.

   S více uživateli každých 30 s kontroluje, že je přihlášení platné.

**Stav na straně prohlížeče:** NiceGUI drží pro každého klienta elementy na serveru. Plain-HTML části
(menu, tabulky, datový model) jsou kvůli rychlosti generované jako HTML a jejich chování obstarává JavaScript
v `theme.py` a `static/erd.js`. Ten se serverem mluví přes `emitEvent(...)`.

**Úložiště prohlížeče:** `app.storage.user` je per prohlížeč (cookie podepsaná `storage_secret`). Data leží
v `.nicegui/` (v Dockeru `data/.nicegui`). Obsahuje jazyk, písmo, tmavý režim, rozepsané dotazy v playgroundu,
polohu oken, posuny tabulek v diagramu a oblíbené. Přihlášení je tam jako `account_id` + `account_token`.

## 4. Databáze

### 4.1 Engine a sandboxy
**Volba databáze** (`database.engine`): `bundled` (výchozí lokálně) = přibalený PostgreSQL, `sqlite`, `postgres`
= externí server. `state.build_engine` u `bundled` spustí server (`BundledServer.start()` vrátí parametry
připojení) a vytvoří obyčejný `PostgresEngine` – přibalený i externí PostgreSQL tak běží stejným kódem. Selže-li
start (`BundledError` s kódem E7001–E7010), `create_state` použije SQLite (`sqlite_fallback`), vypíše důvod do
konzole a `AppState.bundled` si chybu nechá: `layout._bundled_notices` ji ukáže jednou za start a prohlížeč,
Nastavení ukáže stav a **Zkusit znovu** (E7012). Server se zastaví v `app.on_shutdown` / `atexit`
(`state.stop_bundled`). Když aplikace skončí bez úklidu (zavřené okno konzole na Windows = tvrdé ukončení,
Správce úloh, pád), zastaví ho **hlídač** `app/db/pg_watchdog.py`: po každém startu / převzetí serveru se spustí
jako samostatný proces (přes mezikrok, aby nebyl potomkem aplikace a nezabilo ho ukončení stromu procesů; na Windows přes `pythonw.exe`, takže nemá okno), čeká na
konec procesu aplikace a pak zavolá `pg_ctl stop -m fast`, jen když `postmaster.pid` pořád patří tomu serveru.
V Dockeru se nespouští. Lokálně s jedním uživatelem se aplikace sama ukončí, když po zavření okna prohlížeče
15 ticků (s) za sebou není připojený žádný prohlížeč (`app/browser_exit.py`, `server.exit_on_browser_close`;
ticky místo času, aby uspání počítače aplikaci neukončilo). Kdyby server přesto běžel, další start ho najde (`postmaster.pid` + stejný obsah přes
`pg_read_binary_file`) a použije. Docker má `SQLTRAINER_DATABASE_ENGINE=bundled` a zálohu na SQLite nepoužívá
(kap. 10).

**Přibalený PostgreSQL** (`db/bundled.py`, `docs/DB_PLAN.md` fáze 2 a 3):
- balíček zonky `embedded-postgres-binaries-<platforma>` z Maven Central, SHA-1 **pevně v `PACKAGES`** a navíc
  musí sedět zveřejněný `.jar.sha1`; stahuje se do prázdné `runtime/.download-<verze>/`, rozbaluje s
  `tarfile` filtrem `data`; kontrola místa (250 MB);
- programy v `runtime/postgres-<verze>/` (cesta s diakritikou → `%LOCALAPPDATA%\SQLTrainer\runtime`, initdb tam
  jinak selže); cluster `data/postgres/<hlavní verze>/`, heslo `data/postgres/password`, port `port.txt`;
- `initdb -U postgres -E UTF8 --no-locale -A scram-sha-256`, `listen_addresses = 127.0.0.1`, `lc_messages = C`,
  `unix_socket_directories = ''`; start s `max_wal_size=128MB`; programy dostanou `LC_ALL=C` (anglické výpisy);
- výstup `pg_ctl` / `initdb` jde do souborů v `data/postgres/` (nikdy do roury: server zdědí handle a roura se
  nezavře), log serveru `data/postgres/<verze>/server.log` (dva servery při přechodu nesdílí soubor);
- port 54329, obsazený jiným programem → 54330–54339; poslední použitý se zkouší první;
- **nová opravná verze:** nový `runtime/`, starý se smaže (přejmenováním, takže běžící server se nesmaže napůl);
- **nová hlavní verze:** spustí se stará i nová verze, `pg_transfer.transfer_schemas` zkopíruje schémata
  `<pg_schema>_sb_*` a `<pg_schema>_meta` (výuková se vytvoří znovu), porovnají se počty řádků a objektů, starý
  cluster → `<verze>.zaloha`. Při chybě se smaže jen nový neúplný cluster a běží stará verze (E7011).

`Engine` (Protocol v `db/engine.py`) poskytuje `run(sql, session, rollback=…)`, `tables(session)`,
`create_sandbox(user_id)`, `pristine()`, `load_datasets(session, selected, with_data)`, `drop_sandbox(user_id)`,
`open_session()` (živé spojení pro TCL), `reset(...)` a `describe()`. Kopie příkladů: `example_copy(user_id, key,
create=True)`, `reset_copy(copy)`, `drop_copies(user_id)`, `copy_stats(user_id=None)`, `cleanup_copies(max_age_days)`
(výsledek `CopyStats`: počet, bajty). `Sandbox.copy_key` označuje kopii příkladu.

| databáze | co to je | zápis |
|---|---|---|
| **výuková** (`engine.pristine()`) | šablona se všemi ukázkovými databázemi; stránky s výkladem | každé spuštění končí ROLLBACK (`run` vynutí `rollback` pro pristine) |
| **moje databáze** (`ctx.my_db`) | sandbox uživatele (`local`, `u<id>`) | trvalý; „Vymazat a nahrát…“ = `load_datasets` |
| **kopie příkladu / cvičení** (`ctx.example_copy(key)`) | Spustit v editoru příkladu a cvičení, konzole A/B | trvalá; vzniká líně při prvním Spustit; Reset databáze = `reset_copy`; maže ji úklid |

O tom, kterou databázi stránka používá, rozhoduje `ctx.db_choice` (`teaching` / `mine`). Obsahové stránky
používají výukovou databázi, playground si ji nechá vybrat.

**SQLite:**
- šablona `data/cinema.db` (vytvoří se ze všech datasetů);
- sandbox = kopie souboru v `data/sandboxes/<user>.db`; kopie příkladu `data/sandboxes/<user>/<klíč>.db` (vše v `data/`,
  aby šla aplikace přenést; `%TEMP%` se už nepoužívá). Čas posledního použití = čas souboru, `run` / `open_session`
  ho obnoví (`os.utime`), protože čtení ho nemění. Úklid smaže i soubory `<user>__*.db` ze starších verzí;
- dočasná kopie se všemi datasety = kopie souboru šablony (rychlé), ne stavba ze skriptů;
- přepsání souboru databáze je atomické (`copy_database` / `create_database`: jedinečný `.tmp`, `os.replace`
  s opakováním, když soubor drží jiný proces);
- s více uživateli (`restricted`) `set_authorizer` zakáže `ATTACH`, `load_extension` a nebezpečné PRAGMA;
- timeout přes progress handler, limit řádků `max_rows`;
- česká collation `cs` (`db/collation.py`).

**PostgreSQL:** výuková data jsou ve schématu `<pg_schema>`, sandboxy ve schématech `<pg_schema>_sb_<user>`,
kopie příkladů ve schématech `<pg_schema>_sb_<user>__<klíč>_<hash>` (klíč zkrácený na limit 63 znaků, hash
rozliší klíče lišící se jen znaky, které název schématu neunese). Časy použití kopií jsou v tabulce
`<pg_schema>_meta.copy_usage` (vlastní schéma, aby se studentovi neukázala mezi tabulkami); podle ní pracuje úklid
i statistiky.
Engine nikdy nesahá mimo tato schémata.

**Oddělení uživatelů v PostgreSQL** (`postgres_engine.py`, fáze 4):
- každý uživatel má přihlašovací roli `<pg_schema>_u_<uid>` (`NOSUPERUSER NOCREATEROLE NOINHERIT`, limit 20
  spojení), která vlastní jeho sandbox a kopie; výukové schéma vlastní `<pg_schema>_teach`. Heslo role = HMAC
  hesla administrátora DB (nikde se neukládá);
- všechno, co sahá na objekty uživatele (běh, nahrání dat, obnovení, počty řádků, živá relace), běží na spojení
  **přihlášeném jako role**, nikdy přes `SET ROLE` (uživatel by mohl `RESET ROLE`). Administrátor DB jen zakládá
  schémata (`CREATE SCHEMA … AUTHORIZATION`), přejmenovává a maže – nikdy nespouští kód uživatele (pohledy,
  triggery, funkce);
- nové naplnění schématu: role naplní dočasné `<pg_schema>_tmp_<hex>`, administrátor ho přejmenuje na místo
  (`_replace_schema`); schémata ze starší verze se roli předají při prvním použití (`_hand_over`);
- timeout: `statement_timeout` plus hlídač na straně klienta (`_Watchdog`, `cancel_safe` po timeout + 2 s),
  protože uživatel si `statement_timeout` může změnit;
- živá relace (konzole A/B, scénáře): `lock_timeout` 30 s (`LOCK_WAIT_MS`), `statement_timeout` aspoň 32 s;
  hlídač se při vypršení zeptá `pg_stat_activity` (`wait_event_type = 'Lock'`) a relaci, která čeká na zámek,
  nechá čekat dál (nejdéle `LOCK_WAIT_MS`). Uváznutí ukončí PostgreSQL sám (`deadlock detected`);
- po nahrání ukázkových dat a po obnovení dat běží `ANALYZE` schématu, aby plány `EXPLAIN` v příkladech byly
  stejné při každém běhu;
- výuková DB: každý běh končí ROLLBACK; příkaz, který transakci ukončí (COMMIT i schovaný za komentářem, ABORT),
  skončí chybou (`skip_leading_comments`, kontrola stavu transakce);
- administrátor DB musí být superuser, nebo mít CREATEROLE (PG16+: `GRANT role TO CURRENT_USER WITH SET TRUE`).
  Jinak `engine.isolated` je False a více uživatelů nejde zapnout.

**Kopie příkladů a cvičení** (`docs/DB_PLAN.md`, fáze 1):
- klíč: příklad `<id stránky>.<id příkladu>`, cvičení `exercise.<id cvičení>` (`app/copies.py`);
- „Editovat příkaz“ → `SqlEditor(copy_key=…)`: Spustit běží v kopii (`ui/copies.get_copy`), vedle Spustit tlačítko
  **Reset databáze** (`reset_button`, vysvětlení kopie v tooltipu). Výsledek v kartě příkladu se dál počítá nad výukovou DB;
- cvičení: Spustit v kopii, **Zkontrolovat** vždy nad výukovou DB (s ROLLBACKem);
- konzole A/B: obě relace v kopii příkladu; Reset databáze nejdřív relace ukončí. Engine si pamatuje kopie otevřené
  v živé relaci (`OpenLocations`) a úklid je přeskočí;
- okna tabulek a datový model ukazují poslední použitou kopii na stránce (`ctx.view_db`, v záhlaví „tvoje kopie“);
  panel Tabulky v kartě ukáže kopii, pokud už existuje;
- úklid: `app/copies.py` – počet dní v `data/site.json` (`copies_max_age_days`, výchozí web 7, lokálně 0 = nikdy),
  časovač 30 s po startu a pak každých `limits.copies_cleanup_interval_h` hodin (`run.io_bound`, nikdy při načtení
  stránky); výsledek posledního úklidu v `copies_last_cleanup`. Nastavení: uživatel „Smazat všechny moje kopie“,
  administrátor dny, „Uklidit teď“, souhrn.

### 4.2 Ukázkové databáze (datasety)
Ukázkové databáze jsou ve složkách `app/db/datasets/<název>/`:

| soubor | obsah |
|---|---|
| `dataset.yaml` | pořadí, název a popis (cs/en) |
| `sqlite.sql`, `postgres.sql` | struktura |
| `data.sql` | data, společná pro oba enginy |
| `erd_layout.yaml` | výchozí rozmístění tabulek v diagramu |

Tabulky datasetu = `CREATE TABLE` v `sqlite.sql`. Nová ukázková databáze je jen nová složka, Python se nemění.
Funkce `dataset_of(tabulka)` vrací dataset tabulky (pro filtr „Zobrazit“, seskupení v panelu tabulek a diagram).

## 5. Obsah

`content/loader.py` načte `content/menu.yaml` a `content/topics/**/<id>.yaml` a obsah validuje:
- povinná pole a dvojjazyčné texty;
- známé tabulky;
- typy boxů;
- pravidla zvýraznění;
- žádné prázdné texty.

**Konceptuální diagramy** (`content/diagram.py`, `static/cm.js`): stránka má `diagrams: {id: …}`, text ji
vkládá řádkem `{{er:id}}`. Loader diagramy zvaliduje, uloží do `diagram.REGISTRY` pod `<stránka>/<id>` a ve
všech dvojjazyčných textech přepíše `{{er:id}}` na `{{er:<stránka>/<id>|<jazyk>}}` (jazyk je známý jen tady).
`markdown.render` z toho udělá `<div class="cm-host" data-model="…">` s modelem v daném jazyce a `cm.js` ho
nakreslí (MutationObserver jako u ERD). Notace: `barker` (Data Modeler, výchozí), `ie` (vraní noha), `uml`,
`chen`; ISA a XOR oblouk jen v `barker`. Entity jde přetáhnout (neukládá se), ⤢ otevře velký náhled, v režimu
local ⧉ zkopíruje souřadnice (`window.stCmAuthor`, nastavuje `theme.install(author=…)`). Barvy jsou CSS
proměnné, tmavý režim přes `body--dark`. Nezávisí na databázi.

**Relační schéma v obsahu** (`content/relschema.py`): zápis jako v testu – `rel(#klíč, *povinný, nepovinný)` a
`r[a] ⊆ s[b]`; `#` se vykreslí jako podtržení (sousední klíčové atributy jedním podtržením), cizí klíče modře.
Použití: blok ```` ```relschema ```` v Markdownu, nebo diagram `notation: relational` (`diagram._parse_relational`),
který ukáže text a vedle něj obrázek relačního modelu. Obrázek kreslí `erd.js` v režimu `static` (stejná notace
jako datový model z DB, ale bez databáze: žádné klikání, zvýraznění ani ukládání poloh; sloupec může mít `uq`
→ značka `U` a vztah 1:1). Model staví `diagram.relational_model`. Parser hlásí neznámé relace a atributy,
cizí klíč, který neodkazuje na celý klíč, a klíč nezapsaný souvisle; loader kontroluje i bloky v textech
(`relschema.check_texts`).

Chybný soubor aplikaci nezastaví: stránka místo obsahu ukáže chybu (kód E4001). `tests/test_content.py`
vyžaduje nulový počet chyb. Formát popisuje `docs/CONTENT.md` (a `SPEC.md`, kap. 7).

**Příklady:** `tables.py` spočítá výsledky nad výukovou databází (cache) a aplikuje pravidla
`highlight.py`. Podmínky pravidel vyhodnocuje databáze (`SELECT *, (podmínka) AS _hl FROM (…)`), nikdy
Python z obsahu. Výjimka: `cells.contains` (prostý text, ne kód) porovnává Python – pro výstup `EXPLAIN`.

**Rozdíl PostgreSQL × SQLite:** `Example.for_engine(name)` / `Exercise.for_engine(name)` vrátí položku tak,
jak běží na daném enginu (na SQLite nahradí pole z bloku `sqlite:`). Volá se na jednom místě v každé cestě:
`tables.prepare_topic`, `checker.check`, karty příkladu a cvičení, procvičování. Červený rámeček kreslí
`ui/boxes.render_sqlite_diff`.

**Scénáře dvou relací** (`tables.run_scenario`): čerstvá kopie dat (`_scenario`), dvě živé relace, každý krok
běží ve vlákně (`ThreadPoolExecutor`, 2 vlákna). Krok, který do 0,5 s neskončí, čeká na zámek: scénář pokračuje
druhou relací a po každém dalším kroku (0,4 s) zkontroluje, zda čekající krok skončil (`waited_until` = po kterém
kroku). Další příkaz zablokované relace počká, až její předchozí krok skončí (nejdéle 30 s). Na SQLite krok
skončí po 0,3 s chybou *database is locked* (dřív, než ho scénář označí jako čekající). Výsledek je v cache
podle enginu a kroků; běh scénářů je serializovaný zámkem.

**Cvičení:** `checker.py` spustí řešení studenta i referenční řešení se zapnutým rollbackem a porovná
počet sloupců a hodnoty (čísla normalizovaně, názvy sloupců ne). Pořadí řádků porovnává jen u
`check: ordered`. U DML cvičení se porovná výsledek `check_query` po provedení příkazu. RA řešení se
nejdřív přeloží do SQL (`app/ra`).

## 6. Relační algebra

- **`ra/parser.py`** zná notaci RA Query editoru:
  - selekce `R(podmínka)`, projekce `R[a, b->c]`;
  - spojení `*` a `[podmínka]`, polospojení a antispojení `<*`, `*>`, `!<*`, `<p]`, `!<p]`;
  - množinové operace `× ∪ ∩ \ ÷`, kroky `X := …`.

  Binární operace se vyhodnocují zleva doprava.
- **`ra/translate.py`** překládá RA do čitelného SQL (SELECT DISTINCT, NATURAL JOIN, EXISTS, dvojité NOT EXISTS
  pro dělení, WITH pro kroky). RA se tedy spouští jako SQL přes normální Engine.
- **`ra/from_sql.py`** převádí opačně, SQL → RA (playground). Nepodporované konstrukce hlásí klíčem
  `sql2ra.err.*`, ORDER BY ignoruje s poznámkou.
  - **Kvalifikátory:** v RA editoru odvozená relace odpovídá i na jména svých zdrojů (`X := pat[pid]` zná
    `X.pid` i `pat.pid`, viz `translate.relation`). Převodník proto u každého sloupce sleduje, na jaká jména
    odpovídá (`Entry.quals`). Kdyby `pat.pid` odpovídalo dvěma relacím, převod začne znovu a tabulka `pat`
    dostane vlastní proměnnou (`pat2 := pat`); když to nepomůže, hlásí `sql2ra.err.ambiguous`.

## 7. Uživatelské rozhraní – důležité mechanismy

- **Menu** (`layout._menu`) je plain HTML (`<details>`): filtr, stav otevření v `localStorage` a sekce
  **Oblíbené** nahoře. Hvězdička na konci řádku se ukáže při najetí myší. Stejná hvězdička je za nadpisem
  stránky (`fav_star_html`). `stFav` v JS přepne všechny hvězdičky, upraví seznam a pošle `fav_toggle`.
  Oblíbené jsou v `app.storage.user["favorites"]` (web: `favorites:u<id>`). `stMenuRestore` rozbalí cestu
  k aktuální stránce a posune menu, aby byla uprostřed.
- **Karty příkladů a cvičení** nesou `data-erd-tables` (tabulky jejich SQL). Tlačítka z `card_tools.py`:
  - **Tabulky:** rozdělí kartu na levý sloupec se seznamem tabulek a pravý s obsahem (elementy se
    přesunou přes `element.move`);
  - **ERD:** otevře plovoucí datový model se zvýrazněnými tabulkami karty.
- **Tlačítka** na kartách, v editorech a v playgroundu vytváří `buttons.st_button(label, icon, on_click, kind=…)`:
  `primary` (Spustit), `positive` (Zkontrolovat), `outline` (ostatní), `negative`, `flat`. Velikost, písmo a tvar
  dává třída `st-btn`. V tmavém režimu se barva mění přes proměnnou `--q-primary` na tlačítku, protože
  `.text-primary` Quasaru je `!important` v dřívější vrstvě CSS a obyčejné `!important` ho nepřebije.
  Nové tlačítko v obsahu stránky = vždy `st_button`, ne `ui.button`.
- **Kvíz** (`Exercise.type == "quiz"`, `quiz_card.py`): `render_exercise` ho předá `render_quiz` se stejnými
  callbacky (`on_solved`, `on_checked`), takže stránka tématu, *Všechna cvičení* i *Smíšený test* ho zobrazí bez
  dalších úprav. Možnosti se míchají při každém vykreslení; vybrané se pamatují podle indexu v YAML. Přepínače
  jsou `ui.checkbox` s ikonami rádia (jedna odpověď) nebo zaškrtávátka (více). Pokrok: `progress.record(id,
  json vybraných indexů, ok)`. Kvíz nemá `solution` ani tabulky (žádné tlačítko Tabulky / ERD); testy příkladů ho
  vynechávají, validaci pokrývá `tests/test_quiz.py`.

  Klik na název v seznamu vloží text do editoru **té karty** (`stInsertName` v `theme.py`).
- **Plovoucí okna** (`table_window.py`) se přesouvají a mění velikost v prohlížeči. Výsledná geometrie
  se posílá na server (`tw_moved`), aby nový render okno neposunul. Okno datového modelu si geometrii
  pamatuje v `app.storage.user["erd_window"]`.
- **Datový model (ERD)** se kreslí v prohlížeči (`static/erd.js`). Server pošle model
  (`erd.erd_model`: tabulky, sloupce, cizí klíče s kardinalitami, pozice) v `data-model` a
  MutationObserver ho vykreslí.
  - Čáry jsou esíčka z řádku FK do řádku PK, u tabulek nad sebou tvar „C“.
  - **Notace Data Modeleru** (stejná jako konceptuální diagramy, 12/2026): zaoblené obdélníky, u sloupců
    `P` / `F` / `PF` a `*` (NOT NULL) / `o`; polovina čáry u tabulky s FK je plná, když je FK NOT NULL, polovina
    u odkazované tabulky je vždy čárkovaná (SQL neumí vynutit, že rodič má potomky); vraní noha u strany s FK
    (kromě 1:1), příčka, když je FK součástí PK (identifikační vztah). Rozměry tabulek jsou stejné jako dřív,
    uložená rozmístění platí. Barvy jsou CSS proměnné v `theme.py` (světlý i tmavý režim).
  - Kardinality se odvozují z omezení:
    - odkazovaná strana: max 1; min 1, když je FK NOT NULL nebo součást PK;
    - strana s FK: min 0; max 1, když je FK celý PK.

    UNIQUE se zatím nečte.
  - Zvýraznění (oranžově) = tabulky aktivního editoru nebo karty.
  - Tabulky jdou přetáhnout. Posun se uloží uživateli (`erd_pos`), tlačítko ↺ ho zruší.
  - Výchozí rozmístění nastavuje administrátor v `/erd-editor`. Automatické rozmístění počítá Graphviz
    `dot` v prohlížeči: závislé tabulky vlevo, nejvýš 3 tabulky ve sloupci.
- **Vkládání názvů:** `stInsertName(table, column)` vybere editor v tomto pořadí: editor karty, ve které se
  klikalo → aktivní editor → naposledy použitý → jediný viditelný. Shift+klik vloží `tabulka.sloupec`.
- **Tmavý režim** řídí jen aplikace (`body--dark`). Pozadí stránky je nastavené výslovně, protože prohlížeč
  v tmavém režimu OS by průhlednou stránku podbarvil černě.

## 8. Jeden uživatel / více uživatelů, účty, role, pokrok

- **Přepínač** (`AppState.multi_user`): `mode = "web"` (konfigurace, proměnná `SQLTRAINER_MODE`, stack na NAS)
  více uživatelů vynutí; jinak je zapíná a vypíná administrátor v *Nastavení → Více uživatelů*
  (`app/users_mode.py`, UI `ui/users_section.py`), uloženo v `data/site.json` (`multi_user`,
  `single_user_account`). `AppState.apply_users()` podle toho nastaví `auth` (`PasswordAuth` / `NoAuth`),
  otevře `data/app.db` a přísnější autorizátor SQLite (`restricted`). Bez restartu.
  - **Zapnutí poprvé** (`enable_first`): účet administrátora z formuláře; pokrok (`progress.json`) a databáze
    jednoho uživatele přejdou na něj (`engine.rename_user("local", "u<id>")`: SQLite přejmenuje soubor a složku
    kopií, PostgreSQL schémata, záznamy o kopiích a předá je roli nového uživatele).
  - **Vypnutí** (`disable`): účty zůstanou; `NoAuth` vrací uživatele s účtem administrátora, který vypnul
    (`single_user_account`), takže se pracuje s jeho daty. **Znovu zapnout** jde jen přihlášením administrátora.
  - Více uživatelů vyžaduje oddělení dat v databázi (`engine.isolated`, kap. 4.1); jinak zapnutí odmítne.
- **Účty** (`accounts.py`): `data/app.db` (SQLite), tabulky `users` a `progress`.
  - Login, **e-mail** (povinný pro nové účty, jedinečný bez ohledu na velikost písmen – částečný unikátní index;
    vygenerovaný první administrátor ho může mít prázdný a doplní ho na stránce účtu), heslo jako hash scrypt
    (n=2^14). Přihlášení loginem nebo e-mailem.
  - `teacher_id`: učitel studenta (výchozí první aktivní administrátor). Odchod učitele (smazání, změna role na
    studenta) předá jeho studenty prvnímu administrátorovi. Starší `app.db` se doplní při otevření (`_migrate`).
  - Session token se při změně hesla nebo zablokování změní, a tím odhlásí ostatní prohlížeče.
  - Throttling: 5 chybných pokusů na jméno, 30 na IP adresu, zámek na 5 min.
  - Musí zůstat aspoň jeden aktivní administrátor.
  - Import CSV vygeneruje hesla; sloupec `teacher` = login učitele; učitel importuje jen své studenty
    (`only_students`).
- **První administrátor** (stack, `mode = "web"`) vznikne z `SQLTRAINER_ADMIN_USER` / `_PASSWORD` / `_EMAIL`.
  Bez hesla se založí s vygenerovaným heslem, které se vypíše do logu a při prvním přihlášení se musí změnit.
- **Role a stránky:**
  - student: výuka, cvičení, vlastní databáze;
  - učitel: navíc `/students` („Moji studenti“): jen vlastní studenti a jejich pokrok, zakládání a import
    studentů (přiřadí se mu), úpravy, nové heslo, blokování (ne mazání);
  - admin: navíc `/users` (všechny účty, role, učitel, mazání), nastavení DB, editor rozmístění, e-mail pro
    chybové hlášky, přepínač více uživatelů.
- **Úklid:** „moje databáze“ účtů se nemaže; kopie příkladů nepoužité N dní ano (časovač v aplikaci, `app/copies.py`).
  Smazání účtu smaže jeho databázi, všechny kopie i jeho roli v PostgreSQL (`drop_sandbox`).

## 9. Chybové hlášky

Technické chyby (ne chyby ve studentově SQL) mají **jedinečný kód** `E####` (`app/errors.py`, tabulka
v `docs/OPERATIONS.md`). Každé místo v kódu má vlastní kód, i když je text stejný. Test
`tests/test_errors.py` hlídá, že každý kód je registrovaný a použitý právě jednou.

Hláška obsahuje výzvu kontaktovat administrátora s uvedením kódu. E-mail nastaví administrátor v Nastavení
(uloží se do `data/site.json`). Neočekávané výjimky v událostech stránky zachytí `main._on_exception` (E9001).
Hlášky databáze (např. `no such table`) zůstávají v jazyce databáze, tedy anglicky.

## 10. Aktualizace, Docker, CI

- **`updater.py`:**
  - git klon: `git fetch` + fast-forward;
  - ZIP: porovná soubory s posledním commitem přes git blob hash (repozitář je veřejný) a stáhne jen
    změněné.

  Nikdy nepřepíše `config.toml`, `data/` ani `.venv`.
- **Docker:**
  - `python:3.12-slim`, `tzdata`, `tini` (PID 1), `postgresql-client-19` z PGDG (jen `pg_dump` / `pg_restore`
    pro `python -m app.backup`);
  - **PostgreSQL v image** = stejný přibalený server jako na Windows (`app/db/bundled.py`): programy pro Linux
    se stáhnou už při sestavení do `/app/runtime` (sticky 1777: přechod na novou hlavní verzi stahuje starou),
    cluster v `data/postgres/`. `SQLTRAINER_DOCKER=1` (`config.in_docker`): bez zálohy na SQLite, v Nastavení
    chybí volba SQLite a „Přístup z jiných počítačů“ (rozhoduje mapování portu), rozmístění diagramu do `data/`;
  - entrypoint doplní uživatele `PUID` do `/etc/passwd` (initdb ho hledá), nastaví vlastníka `data/` na
    `PUID:PGID` a spustí aplikaci bez roota (`setpriv`; PostgreSQL pod rootem neběží);
  - healthcheck `GET /healthz` (běh nad výukovou DB); `stop_grace_period: 30s` pro čisté zastavení PostgreSQL;
  - `NICEGUI_STORAGE_PATH=/app/data/.nicegui`, takže přihlášení přežije restart.
  - `docker-compose.yml` = Docker pro sebe (jeden uživatel, port jen na 127.0.0.1, svazek);
    `portainer-stack.yml` = NAS (`SQLTRAINER_MODE=web`, první administrátor z proměnných).
- **CI** (`.github/workflows/docker.yml`): při každém pushi do `master` proběhne pytest, pak kouřový test image
  (amd64: start s jedním i více uživateli, `/healthz`, záloha), pak se sestaví image pro amd64 a arm64 a nahraje
  do `ghcr.io/darkkono/dbs_czu:latest` (+ `sha-…`, tagy `v*` → verze).
  Portainer stack (`portainer-stack.yml`) image jen stahuje.

## 11. Testy

`pytest` (konfigurace v `pytest.ini`) testuje:
- **obsah:** validaci, menu podle SPEC a všechny příklady a řešení (na všech třech databázích, viz níže). Výsledky se porovnávají se
  studijním dokumentem, pokud příklad nemá `doc_check: false`;
- **RA:** parser, překlad, round trip a převod SQL → RA;
- **engine:** sandboxy, read-only výuková DB, datasety, kolace, limity;
- **checker, transakce;**
- **účty:** hesla, role, throttling, CSV;
- **konceptuální diagramy** (`test_diagram.py`): validace, vkládání do Markdownu, stránka `er-model`;
- **relační schéma** (`test_relschema.py`): parser, podtržení složeného klíče, chyby, diagram `relational`;
- **chybové kódy, updater, bootstrap:** soubory se dají zkompilovat, CRLF ve `start.bat`, LF v entrypointu.

**Tři databáze** (`docs/DB_PLAN.md`, fáze 6): fixture `any_engine` (`tests/conftest.py`) pustí stejný test na
`sqlite`, `pg_bundled` (engine sestavený `build_engine` cestou přibaleného serveru, `FakeBundled` vrátí údaje
testovacího serveru) a `pg_external` (engine z nastavení externího serveru). Oba PostgreSQL běží na serveru
z `SQLTRAINER_TEST_PG_*`, každý ve vlastním schématu (`sql_trainer_t_bundled`, `sql_trainer_t_external`); bez
proměnných se přeskočí. Takto běží `test_examples.py` (všechny příklady, scénáře a řešení cvičení),
`test_checker.py` a `test_transactions.py` (modul přepíše fixtures `engine` / `sandbox`). Testy jen pro SQLite
dál používají `engine` (= `sqlite_engine`). `test_engines.py`: přepnutí na externí PostgreSQL a zpět,
nedostupný externí server → SQLite s chybou, červené rámečky jen na SQLite (`boxes.sqlite_diff_kind`).

PostgreSQL testy se spustí jen s `SQLTRAINER_TEST_PG_*` (přibalený server: `python tools/pg_server.py env`
vypíše proměnné ve tvaru pro PowerShell). Celý běh na třech databázích trvá asi 5 minut. `tests/test_bundled.py`: chyby přibaleného serveru bez stahování vždy; skutečný server
(stažení, start, opakované použití, převod 18 → 19, nepovedený převod) jen s `SQLTRAINER_TEST_BUNDLED=1`.
**Před každým commitem musí `pytest` projít.**

## 12. Rozhodnutí a jejich důvody (stručně)

| rozhodnutí | proč |
|---|---|
| NiceGUI místo SPA + API | jeden jazyk (Python), rychlý vývoj, WebSocket stav pro editory |
| obsah v YAML, ne v Pythonu | obsah edituje vyučující; validace a testy hlídají chyby |
| přibalený PostgreSQL jako výchozí lokálně, SQLite jako záloha | studenti píšou dialekt výuky a zkoušky; bez instalace; SQLite vždy funguje |
| přibalený server = obyčejný `PostgresEngine` | jeden kód pro přibalený i externí PostgreSQL; `bundled.py` jen spravuje proces |
| stahuje aplikace, ne `start.py` | Zkusit znovu v Nastavení a přechod na novou verzi potřebují stahování v aplikaci; záloha na SQLite s hláškou v aplikaci |
| výuková DB jen pro čtení + vlastní DB | studenti nic nerozbijí; zapisovat se dá jen do vlastní DB |
| datový model kreslený v prohlížeči | plynulé tažení tabulek; klikání vkládá do editoru |
| Graphviz jen pro výchozí rozmístění, čáry vlastní | esíčka kolmá na tabulky i po ručním přesunu (neato je kreslí rovně) |
| kardinality z omezení | odpovídají skutečné databázi, nejsou natvrdo |
| zvýraznění podle aktivního editoru | stránka má cvičení na různé tabulky; pevné zvýraznění mátlo |
| ukládání v `data/` | `data/` přežije aktualizace (lokálně i jako Docker volume) |
| jedinečné kódy chyb | uživatel nahlásí číslo → vede právě na jedno místo v kódu |
