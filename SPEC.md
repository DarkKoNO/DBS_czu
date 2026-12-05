# SQL Trainer – zadání projektu

Interaktivní webová aplikace pro výuku SQL v předmětu **Databáze** (PEF ČZU, katedra informačního inženýrství).
Nahrazuje dlouhý výukový dokument `SQL_Lectures_6-8_Study_Material.docx` (123 stran): obsah zůstává, jen je rozdělený do stránek a doplněný o možnost si všechno hned vyzkoušet.

Autor zadání / vyučující: Ing. Jakub Konopásek, Ph.D.
Stav: původní schválené zadání. **Aktuální stav projektu, rozhodnutí a změny oproti zadání jsou v `docs/STATUS.md`**,
technická dokumentace v `docs/ARCHITECTURE.md` (kde se zadání a STATUS liší, platí STATUS).

---

## 1. Cíl a uživatelé

Kdo aplikaci používá:

- **Studenti** (bakalářský stupeň, výuka v angličtině i češtině), kteří se učí SQL od úplných základů. Vysvětlení musí být co nejjednodušší, „pro úplné začátečníky“, vždy s příkladem: zdrojová tabulka → příkaz → výsledná tabulka, barevně zvýrazněno.
- **Vyučující**, který aplikaci promítá na přednášce a dává ji studentům jako výukový materiál.

Aplikace musí fungovat ve **dvou režimech** (kap. 9):

1. **local**: student si ji stáhne a spustí na svém počítači (`start.bat` / `start.sh`).
2. **web**: běží na serveru (např. Docker na NAS) a studenti dostanou URL. Později se doplní přihlášení.

Hlavní požadavek: **jednoduché, ale snadno rozšiřitelné**. Nová stránka obsahu = jeden YAML soubor + jeden řádek v menu, bez psaní Pythonu.

---

## 2. Technologie (schváleno)

| Oblast | Volba |
|---|---|
| Jazyk | Python ≥ 3.11 (kvůli `tomllib`) |
| UI | **NiceGUI** (aktuální stabilní verze, zamknout v `requirements.txt`) |
| Obsah | YAML (`pyyaml`), text v Markdownu |
| Výchozí DB | **SQLite** (stdlib `sqlite3`), soubor `.db` |
| Volitelná DB | **externí PostgreSQL** (`psycopg` 3, binary) |
| Testy | `pytest` |
| Web nasazení | `Dockerfile` + `docker-compose.yml` |

Databáze je schovaná za rozhraním `Engine`, takže další dialekty (Oracle, DuckDB) půjde doplnit jedním souborem.

---

## 3. Spouštění (bootstrap)

`start.py` používá **jen standardní knihovnu** a dělá tohle:

1. Zkontroluje verzi Pythonu (≥ 3.11). Při nižší verzi vypíše srozumitelnou chybovou hlášku.
2. Pokud neexistuje `.venv`, vytvoří ho (`python -m venv .venv`).
3. Pokud chybí balíčky z `requirements.txt` (nebo se soubor změnil – uložit si jeho hash), spustí `pip install -r requirements.txt` uvnitř venv.
4. Spustí aplikaci interpretem z venv (`.venv/Scripts/python.exe` na Windows, `.venv/bin/python` jinde).
5. V režimu `local` otevře prohlížeč.

K tomu `start.bat` (Windows, dvojklik) a `start.sh` (Linux/macOS), které jen zavolají `python start.py`.
Hlavní cílová platforma pro režim `local` je **Windows**. Všechny cesty řešit přes `pathlib`.

---

## 4. Rozložení stránky

Stránka má **dva sloupce** a horní lištu:

- **Horní lišta**: název aplikace, drobečková navigace (např. `Queries › WHERE`), vyhledávání v obsahu, přepínač jazyka, tlačítko *Playground*, ikona *Settings*.
- **Levý sloupec – menu**: skupiny podle druhů příkazů (kap. 6), podmenu = jednotlivé příkazy/témata. Aktivní položka je zvýrazněná, skupiny se dají sbalit. V režimu local se u položky zobrazuje ✓, když má student vyřešená všechna cvičení stránky.
- **Pravý sloupec – obsah**. Na každé stránce tytéž bloky v tomto pořadí:
  1. **ERD datového modelu**: sbalitelný panel nahoře. Tabulky, které stránka používá (`tables:` v YAML), jsou zvýrazněné.
  2. **Teorie**: krátký výklad v Markdownu. Delší část v rozbalovacím bloku „More detail / Podrobněji“.
  3. **Vysvětlující příklady**: zadání → (zdrojová tabulka) → SQL → výsledek s barevným zvýrazněním. Tlačítka *Run* (spustí znovu) a *Edit and run* (zkopíruje SQL do editoru, kde ho lze měnit).
  4. **Cvičení na vyzkoušení**: zadání, prázdný SQL editor, *Run*, *Check*, *Hint*, *Solution*. Stav vyřešeno / nevyřešeno.

### 4.1 ERD
- SVG generované v Pythonu **z metadat databáze** (tabulky, sloupce, PK, FK). Po přidání tabulky do schématu se diagram aktualizuje sám.
- Pozice boxů jsou v konfiguraci (`app/db/erd_layout.yaml`). Tabulka bez pozice se umístí automaticky (jednoduchá mřížka).
- Box tabulky: název, sloupce, ikona PK / FK. Čáry FK mezi tabulkami.
- **Kliknutí na tabulku** otevře plovoucí okno (4.2). Implementace: SVG `<g>` s JS `emitEvent('table_click', name)` → `ui.on(...)`.
- Teorie na přednášce popisuje lecture notaci schématu (podtržený PK). Stačí jednoduchý relační diagram, crow's foot není nutný.

### 4.2 Plovoucí okno tabulky
- Otevírá se kliknutím na tabulku v ERD **nebo na název tabulky v textu**. V obsahu se odkaz zapisuje `[[movie]]` a renderer z něj udělá klikací „chip“.
- Okno je **plovoucí a přetahovatelné**, **více oken současně** (pro porovnání), zavírá se křížkem a lze ho minimalizovat.
- Obsah: sloupce s typem a ikonou PK / FK, data (stránkování nebo scroll od ~50 řádků) a počet řádků.
- Zobrazuje **aktuální data sandboxu uživatele**. Po INSERT ve cvičení se okno obnoví (tlačítko refresh + automaticky po úspěšném DML/DDL).

### 4.3 SQL editor a výsledky
- `ui.codemirror` s režimem SQL. Spuštění klávesou Ctrl+Enter.
- Výsledek jako tabulka (`ui.table`). NULL se zobrazuje šedou kurzívou `NULL`.
- U DML/DDL hláška „3 rows affected“ / „OK“.
- Chyby DB se zobrazují srozumitelně, červeně, s původní hláškou databáze. Žádný traceback.
- Limit vrácených řádků (config) a timeout dotazu (config).
- Více příkazů oddělených `;` se spustí postupně, zobrazí se výsledek posledního SELECTu.

### 4.4 Barevné zvýraznění (stejné jako v dokumentu)
| Barva | Význam |
|---|---|
| zelená | řádek prošel podmínkou |
| červená + přeškrtnuto | řádek vypadl |
| žlutá | nová / změněná / důležitá hodnota |
| modrá, oranžová, fialová, tyrkysová … | skupiny (GROUP BY) nebo duplicity, **stejný klíč = stejná barva ve všech tabulkách stránky** (barvy přiřazovat podle seřazených klíčů) |
| šedá kurzíva `NULL` | chybějící hodnota |

Stejná barva se dá použít i v SQL textu příkladu: zápis `{{g|year < 1940}}` obarví tuto část SQL zeleně. Před spuštěním se značky odstraní.

Pravidla zvýraznění se v YAML zapisují **jako SQL podmínka**, kterou vyhodnotí databáze (např. `rows: "year < 1940"`). Implementace: obalit zdrojový dotaz `SELECT *, (podmínka) AS _hl FROM (...)`. Díky tomu v obsahu není žádný Python.

### 4.5 Boxy v teorii
Typy: `remember` (modrá), `warning` (červená), `oracle` (fialová – rozdíl v Oracle), `tip` (zelená), `idea` / „In plain words“ (šedá). Navíc **`engine`** (např. „V SQLite funguje jinak“), viz kap. 8.3.

---

## 5. Stránka Nastavení (Settings)

Stránka je přístupná z horní lišty. V režimu `web` vidí sekce označené (admin) jen administrátor.

1. **Jazyk** rozhraní a obsahu (cs / en / další podle `i18n/`).
2. **Zobrazení**: velikost písma (normální / velká – **pro promítání**), světlý / tmavý režim.
3. **Databáze** (admin ve web režimu):
   - *Lokální SQLite* (výchozí): cesta k souboru, tlačítko **Vytvořit novou lokální SQLite databázi** (vytvoří soubor ze `schema.sql` + `data.sql`).
   - *Externí PostgreSQL*: host, port, databáze, uživatel, heslo, **schéma** (výchozí `sql_trainer`), tlačítka **Otestovat připojení** a **Inicializovat ukázková data** (vytvoří tabulky v zadaném schématu). Nikdy nemazat nic mimo toto schéma a před inicializací existujícího schématu se zeptat.
   - Heslo neukládat do `config.toml` v čitelné podobě. Použít proměnnou prostředí (`SQLTRAINER_PG_PASSWORD`) nebo samostatný soubor `secrets.toml` mimo git.
4. **Obnova dat**, každá akce s potvrzovacím dialogem:
   - **Obnovit původní data**: vrátí data, struktura zůstane.
   - **Obnovit původní strukturu i data**: smaže a znovu vytvoří ukázkové tabulky.
   - **Smazat moje vlastní objekty**: tabulky a views, které uživatel vytvořil v sandboxu.
   - **Obnovit vše**: sandbox do výchozího stavu.
5. **Pokrok**: vymazat pokrok, export / import pokroku (JSON).
6. **O aplikaci**: verze, režim, engine, cesta k DB.

---

## 6. Menu (schváleno)

Názvy jsou v YAML lokalizované. ID stránek jsou anglická, používají se v URL `/topic/<id>`.

```
Start                                   group: start
  How to use this site                  how-to-use      (legenda barev, ovládání)
  What is SQL                           what-is-sql     (podjazyky, standardy, dialekty)
  Sample database                       sample-db       (ERD + všechny tabulky)
Basics                                  group: basics
  Syntax rules                          syntax          (velikost písmen, uvozovky, komentáře, ;)
  Data types                            data-types
  NULL and three-valued logic           null
  Query processing order                processing-order
  Relational algebra → SQL              ra-to-sql
Queries – DQL (SELECT)                  group: dql
  SELECT and FROM                       select-from     (sloupce, *, aliasy, výrazy)
  DISTINCT                              distinct
  WHERE                                 where           (porovnání, AND/OR/NOT, priorita)
  BETWEEN, IN, LIKE, IS NULL            predicates
  ORDER BY                              order-by
  LIMIT / FETCH FIRST                   limit           (nové – nebylo v přednáškách)
  JOIN – inner                          join-inner      (ON, USING, NATURAL, aliasy, více tabulek)
  JOIN – outer, cross, self-join        join-outer      (vizuální srovnání typů JOIN)
  Aggregate functions                   aggregates
  GROUP BY and HAVING                   group-by
  Subqueries                            subqueries
  EXISTS, ANY / ALL                     quantifiers
  "For all" queries (division)          division        (dvojité NOT EXISTS krok za krokem)
  UNION, INTERSECT, EXCEPT              set-operations
  CASE, COALESCE, CAST                  expressions
  WITH (CTE)                            cte
Changing data – DML                     group: dml
  INSERT                                insert
  UPDATE                                update
  DELETE                                delete
  UPSERT (ON CONFLICT)                  upsert
Structure – DDL                         group: ddl
  CREATE TABLE                          create-table
  Integrity constraints                 constraints
  Foreign keys and referential actions  foreign-keys
  ALTER TABLE                           alter-table
  DROP and TRUNCATE                     drop
  CREATE VIEW                           views
  CREATE INDEX                          indexes         (nové)
Transactions – TCL                      group: tcl
  COMMIT and ROLLBACK                   commit-rollback
  SAVEPOINT                             savepoint
  Autocommit and DDL                    autocommit
Permissions – DCL                       group: dcl
  Users and roles                       users-roles
  GRANT and REVOKE                      grant-revoke
  Setup scenario                        dcl-setup       (databáze, role, uživatelé, práva)
System catalog                          group: catalog
  System catalog                        catalog
Practice                                group: practice
  All exercises                         all-exercises   (filtr podle kapitoly, odškrtávání)
  Mixed test                            mixed-test      (náhodný výběr cvičení)
  Cheat sheet                           cheat-sheet
  PostgreSQL vs Oracle vs SQLite        dialects
Playground                              /playground     (volná SQL konzole)
Settings                                /settings
```

Stránky, které ještě nemají obsah, se v menu zobrazí šedě se štítkem „připravuje se / coming soon“ a otevřou jednoduchou zástupnou stránku.

---

## 7. Formát obsahu

Jedna stránka = jeden soubor `content/topics/<group>/<id>.yaml`. Pořadí v menu určuje `content/menu.yaml`.

### 7.1 `content/menu.yaml`
```yaml
groups:
  - id: start
    title: {en: Start, cs: Začínáme}
    topics: [how-to-use, what-is-sql, sample-db]
  - id: basics
    title: {en: Basics, cs: Základy}
    topics: [syntax, data-types, null, processing-order, ra-to-sql]
  - id: dql
    title: {en: "Queries – DQL (SELECT)", cs: "Dotazy – DQL (SELECT)"}
    topics: [select-from, distinct, where, ...]
  ...
```

### 7.2 Stránka (příklad)
```yaml
id: distinct
group: dql
title: {en: "Removing duplicates: DISTINCT", cs: "Odstranění duplicit: DISTINCT"}
tables: [movie]                       # zvýrazní se v ERD
lecture: "L6, slide 7"                # odkaz na přednášku (nepovinné)

theory:
  en: |
    An SQL table is not a set – the same row can appear more than once.
    `DISTINCT` removes duplicate rows. Data come from [[movie]].
  cs: |
    Tabulka v SQL není množina – stejný řádek se může objevit vícekrát. ...
more:                                  # rozbalovací "Podrobněji"
  en: |
    ...
boxes:
  - type: remember
    text: {en: "DISTINCT applies to the whole row ...", cs: "DISTINCT platí pro celý řádek ..."}

examples:
  - id: distinct-1
    task: {en: Select unique pairs (director, year)., cs: Vyberte jedinečné dvojice (režisér, rok).}
    source:                            # nepovinné – zdrojová tabulka nad příkazem
      sql: SELECT director, year FROM movie
      caption: {en: Before DISTINCT, cs: Před DISTINCT}
      highlight:
        - groups: [director, year]     # obarví skupiny, jen duplicity
          only_duplicates: true
    sql: SELECT DISTINCT director, year FROM movie ORDER BY director, year;
    result:
      caption: {en: After DISTINCT, cs: Po DISTINCT}
      highlight: []
    layout: side-by-side               # zdroj a výsledek vedle sebe (malé tabulky)
    after:                             # text pod příkladem (nepovinné)
      en: "..."

exercises:
  - id: distinct-ex-1
    task: {en: "Which different years appear in the table [[movie]]? Newest first.", cs: "..."}
    solution: SELECT DISTINCT year FROM movie ORDER BY year DESC;
    check: ordered                     # ordered | unordered (výchozí)
    hint: {en: Use DISTINCT and ORDER BY ... DESC., cs: ...}
    note: {en: ..., cs: ...}           # vysvětlení po vyřešení (nepovinné)
```

### 7.3 Typy zvýraznění (`highlight`)
| Klíč | Význam |
|---|---|
| `rows: "<SQL podmínka>"`, `color: green`, `else: removed` | barva řádků podle podmínky. `else: removed` = ostatní řádky červeně a přeškrtnuté |
| `groups: [sloupce]`, `only_duplicates: bool` | barevné skupiny podle hodnot sloupců |
| `cells: {column: x, where: "<SQL podmínka>", color: yellow}` | barva jednotlivých buněk |

Případně další typy přidat registrací ve `highlight.py` (registry pattern).

### 7.4 Lokalizace
- Texty v obsahu: `{en: ..., cs: ...}`. Když požadovaný jazyk chybí, použije se `en`, a když chybí i ten, první dostupný jazyk.
- Texty rozhraní: `i18n/en.yaml`, `i18n/cs.yaml` (klíč → text). **Nový jazyk = nový soubor v `i18n/` + nový klíč v obsahu.** Seznam jazyků se načte ze složky `i18n/`.
- SQL kód, názvy tabulek a data se nepřekládají (data jsou česká a zůstávají).

### 7.5 Validace obsahu
`content/loader.py` při startu ověří YAML (povinná pole, unikátní ID, existence stránek z menu, existence tabulek v `tables:`). Chybu ohlásí srozumitelně s názvem souboru a pole. Kvůli chybě v obsahu aplikace nesmí spadnout: vadná stránka se zobrazí s chybovým hlášením.

---

## 8. Databáze

### 8.1 Ukázková databáze
Kino a půjčovna. Schéma i data přesně podle `podklady/cinema_sample_db.sql` (PostgreSQL syntaxe). Pro aplikaci vytvořit:
- `app/db/schema/postgres.sql`, `app/db/schema/sqlite.sql`: struktura,
- `app/db/data.sql`: data (společná, pokud to jde).

Tabulky: `cinema, movie, customer, employee, actor, copy, rental, reservation, performance, movie_cast`.
Proti přednáškám jsou dvě změny: `Cast` → `movie_cast` (CAST je klíčové slovo) a `date` → `perf_date`.

### 8.2 Rozhraní Engine
```python
class Engine(Protocol):
    name: str                                   # "sqlite" | "postgres"
    def run(self, sql: str, session: Sandbox) -> list[StatementResult]: ...
    def tables(self, session) -> list[TableInfo]: ...   # pro ERD a plovoucí okna
    def create_sandbox(self, user_id: str) -> Sandbox: ...
    def reset(self, session, what: ResetKind) -> None: ...
    def supports(self, feature: str) -> bool: ...       # "any_all", "dcl", "check_option", ...
```
- **Dvě instance dat:**
  - *pristine* (jen pro čtení): na ní běží vysvětlující příklady, takže výsledek vždy odpovídá textu.
  - *sandbox* uživatele: cvičení, playground, plovoucí okna.
- SQLite sandbox = kopie souboru šablony do `data/sandboxes/<user_id>.db`. PostgreSQL sandbox = vlastní schéma `sandbox_<user_id>` (search_path) nebo transakce s ROLLBACK, podle toho, co bude jednodušší a bezpečné.

### 8.3 SQLite – rozdíly, které je potřeba ošetřit
| Problém | Řešení |
|---|---|
| Česká abeceda (Č až za Z) | vlastní collation registrovaná v Pythonu (`create_collation`) jako výchozí pro textové sloupce (`COLLATE cs`) a/nebo `ORDER BY` |
| FK se nekontrolují | `PRAGMA foreign_keys = ON` při každém připojení |
| `LIKE` nerozlišuje velikost písmen | `PRAGMA case_sensitive_like = ON` (chování jako v PostgreSQL) |
| `32000/25` = celočíselné dělení | v datech mít `salary`/`price` jako REAL nebo v příkladech `/ 25.0`, vysvětlit v boxu `engine` |
| `ANY/ALL`, `WITH CHECK OPTION`, `MERGE`, DCL, `information_schema`, `ALTER … ADD CONSTRAINT/TYPE`, updatable views | v YAML příkladu/cvičení `engines: [postgres]`. V SQLite se zobrazí SQL + **uložený výsledek** (`stored_result:`) se štítkem „ukázka z PostgreSQL – v SQLite nelze spustit“ |
| Datum | text ISO `YYYY-MM-DD` |

Bezpečnost SQLite v režimu web: `set_authorizer` zakáže `ATTACH`, `DETACH`, nebezpečné `PRAGMA` a `load_extension`. Timeout přes `set_progress_handler`.

### 8.4 PostgreSQL
- `psycopg` 3. Každý dotaz s `SET LOCAL statement_timeout`.
- V režimu web se připojovat rolí s minimálními právy (jen vlastní schémata).
- DCL příklady (role, GRANT) spouštět jen v transakci s ROLLBACK, aby nevznikaly skutečné role. Takhle je dělal generátor dokumentu (`podklady/docx_generator/c19.py`).

---

## 9. Konfigurace a režimy

Soubor `config.toml` (načítá `app/config.py`, výchozí hodnoty v kódu, přepsatelné proměnnými prostředí `SQLTRAINER_*`):

```toml
mode = "local"            # "local" | "web"

[server]
host = "127.0.0.1"        # web: "0.0.0.0"
port = 8080
open_browser = true       # jen local
storage_secret = ""       # web: povinné (NiceGUI app.storage.user)

[ui]
default_language = "cs"
font_scale = 1.0

[database]
engine = "sqlite"         # "sqlite" | "postgres"
sqlite_path = "data/cinema.db"
pg_host = ""
pg_port = 5432
pg_database = ""
pg_user = ""
pg_schema = "sql_trainer"
# heslo: env SQLTRAINER_PG_PASSWORD nebo secrets.toml

[limits]
query_timeout_s = 5
max_rows = 500

[auth]                    # jen web; v kroku 1 jen připravené rozhraní
provider = "none"         # "none" | později "password" | "oidc" ...
admins = []
```

Chování podle režimu:

| | local | web |
|---|---|---|
| uživatel | jeden (`local`) | každý prohlížeč / později přihlášený uživatel má vlastní ID |
| sandbox | jeden soubor | per uživatel, úklid starých sandboxů (config: stáří ve dnech) |
| ukládání pokroku | **automaticky** do `data/progress.json` | `app.storage.user` (cookie), po zavedení přihlášení per účet |
| nastavení DB | dostupné | jen admin |
| přihlášení | ne | rozhraní `AuthProvider` připravené, implementace později |

---

## 10. Kontrola cvičení (checker)

- Spustí řešení studenta i referenční řešení (obojí v sandboxu, po kontrole ROLLBACK, aby kontrola neměnila data) a porovná výsledky.
- Výchozí `unordered`: porovnání jako multimnožina řádků. `ordered`: musí sedět i pořadí.
- Názvy sloupců se neporovnávají (alias je věc studenta), porovnává se počet sloupců a hodnoty. Čísla porovnávat normalizovaně (`80` == `80.0`).
- U cvičení s DML (INSERT/UPDATE/DELETE): YAML má `check_query:`, který se spustí po řešení, a porovnává se jeho výsledek.
- Zpětná vazba konkrétně: „Správně ✓“ / „Máš o 2 řádky víc“ / „Chybí 1 řádek“ / „Jiný počet sloupců (3 místo 2)“ / „Správné řádky, ale špatné pořadí“. Volitelně zobrazit rozdílné řádky.

---

## 11. Architektura (struktura projektu)

```
sql_trainer/
  start.py  start.bat  start.sh
  requirements.txt  config.toml  Dockerfile  docker-compose.yml
  README.md                     # jak spustit local / web (cs + en)
  app/
    main.py                     # NiceGUI app, routing (/, /topic/<id>, /playground, /settings)
    config.py                   # načtení config.toml + env
    i18n.py                     # překlady, výběr jazyka
    progress.py                 # ukládání pokroku (local soubor / web storage)
    auth.py                     # AuthProvider rozhraní (NoAuth v kroku 1)
    db/
      engine.py                 # rozhraní Engine, Sandbox, výsledky, chyby
      sqlite_engine.py
      postgres_engine.py
      schema/sqlite.sql  schema/postgres.sql  data.sql
      erd_layout.yaml
    content/
      model.py                  # dataclasses: Group, Topic, Example, Exercise, Highlight
      loader.py                 # načtení + validace YAML
      markdown.py               # [[table]] odkazy, {{g|…}} značky
    ui/
      layout.py                 # horní lišta, levé menu, pravý sloupec
      topic_page.py             # složí stránku z bloků
      erd.py                    # SVG ERD + kliknutí
      table_window.py           # plovoucí okno tabulky
      sql_editor.py             # editor + spuštění + výsledek
      result_table.py           # vykreslení výsledku + zvýraznění
      example_card.py
      exercise_card.py
      boxes.py                  # remember / warning / oracle / tip / idea / engine
      settings_page.py
      playground_page.py
    checker.py
    highlight.py                # registry typů zvýraznění
  content/
    menu.yaml
    topics/start/*.yaml  topics/basics/*.yaml  topics/dql/*.yaml ...
  i18n/
    en.yaml  cs.yaml
  data/                         # runtime (gitignore): cinema.db, sandboxes/, progress.json
  tests/
    test_content.py             # validace všech YAML
    test_examples.py            # spustí všechny příklady a řešení na SQLite (a PG, je-li dostupný)
    test_checker.py
    test_engine_sqlite.py
```

Pravidla:
- UI komponenty nepracují s databází přímo, jen přes `Engine`.
- Obsah neobsahuje Python. Co nejde vyjádřit v YAML, řeší se novým typem bloku / zvýraznění v kódu.
- Kód a komentáře anglicky. Komunikace s vyučujícím česky.

---

## 12. Kvalita

- `pytest` musí projít před předáním každého kroku.
- **Každý příklad a každé řešení cvičení se v testech skutečně spustí.** Rozbitý obsah se tak odhalí hned. (Dokument vznikal stejně: všechny výsledky byly spočítané v PostgreSQL.)
- Před předáním aplikaci reálně spustit a projít stránky v prohlížeči.

---

## 13. Podklady (složka `podklady/`)

| Soubor | Co obsahuje / k čemu je |
|---|---|
| `../SQL_Lectures_6-8_Study_Material.docx` | hotový výukový dokument (EN), schválený obsahově – **hlavní zdroj textů** |
| `cinema_sample_db.sql` | schéma + data ukázkové DB (PostgreSQL) |
| `docx_generator/content.json` | celý obsah dokumentu jako strukturovaná data (bloky h1/h2/p/code/table/callout/task) **včetně spočítaných výsledků a barev**. Nejlepší zdroj pro převod do YAML. |
| `docx_generator/c01.py … c21.py` | zdrojové skripty kapitol: texty, SQL příkladů, pravidla zvýraznění, cvičení s řešeními (`exercises(...)`) |
| `docx_generator/lib.py`, `render.js`, `build.py`, `make.sh` | generátor dokumentu (Python + docx-js, výsledky z PostgreSQL). Inspirace pro zvýraznění (`keep_drop`, `group_fill`) a dvě souběžné session (`c18.py`). |
| `chyby_v_prezentacich.md` | seznam chyb nalezených v původních slidech (pro informaci, v obsahu už opravené) |
| `../Lecture 6/7/8 *.pptx` | původní přednášky (**neměnit**) |

Mapování menu → kapitoly dokumentu / skripty:

| Menu | Dokument | Skript |
|---|---|---|
| how-to-use | kap. 1 | c01.py `chapter_legend` |
| what-is-sql | kap. 2 | c01.py `chapter_sql` |
| sample-db | kap. 3 | c01.py `chapter_db` |
| syntax | kap. 1 „How SQL commands are written“ + kap. 2 | c01.py |
| data-types | kap. 17.2 | c17.py |
| null | kap. 5 | c05.py |
| processing-order | 4.13 + 9.5 | c04.py, c09.py |
| ra-to-sql | kap. 7 | c07.py |
| select-from | 4.1–4.3, 4.12 | c04.py |
| distinct | 4.4 | c04.py |
| where, predicates, order-by | 4.5–4.11 | c04.py |
| join-inner, join-outer | kap. 6 | c06.py |
| aggregates | kap. 8 | c08.py |
| group-by | kap. 9 | c09.py |
| subqueries | kap. 10 | c10.py |
| quantifiers, division | kap. 11 | c11.py |
| expressions | kap. 12 | c12.py |
| set-operations | kap. 13 | c13.py |
| cte | kap. 14 | c14.py |
| insert, update, delete, upsert | kap. 15 | c15.py |
| views | kap. 16 | c16.py |
| create-table, constraints, foreign-keys, alter-table, drop | kap. 17 | c17.py |
| commit-rollback, savepoint, autocommit | kap. 18 | c18.py |
| users-roles, grant-revoke, dcl-setup | kap. 19 | c19.py |
| catalog | kap. 20 | c20.py |
| cheat-sheet, dialects | příloha B | c21.py |

Cvičení: v dokumentu jsou na konci kapitol a řešení jsou v kapitole „Solutions“. V aplikaci se zařadí ke stránkám podle tématu. Česká verze textů zatím neexistuje, je potřeba ji přeložit. Překlad má být jednoduchý, srozumitelný a terminologicky přesný (projekce, selekce, spojení, poddotaz, agregační funkce, integritní omezení, transakce …).

---

## 14. Plán kroků

### Krok 1 – základ aplikace + první obsah (TEĎ)
Infrastruktura:
- bootstrap (`start.py`, `.bat`, `.sh`, automatický venv + instalace), `config.toml` s režimy local/web,
- rozložení stránky (lišta, menu se **všemi** položkami z kap. 6, nehotové jako „coming soon“),
- ERD se zvýrazněním a kliknutím, plovoucí okna tabulek (více najednou, přetahování),
- SQL editor, výsledky, zvýraznění, příklady (*Run*, *Edit and run*), cvičení (*Run*, *Check*, *Hint*, *Solution*), checker,
- Playground, Settings (jazyk, velikost písma, DB: lokální SQLite + externí PostgreSQL, reset dat/struktury/vlastních objektů, pokrok),
- i18n cs/en, ukládání pokroku v režimu local,
- engine SQLite (plně) + PostgreSQL (připojení, inicializace, spouštění dotazů),
- `Dockerfile` + `docker-compose.yml` pro režim web,
- testy (kap. 12), `README.md`.

Obsah (cs + en): **Start** (3 stránky), **Basics** (5 stránek), **DQL: SELECT and FROM, DISTINCT**.

**Po kroku 1 se zastavit.** Vyučující aplikaci vyzkouší a upraví a teprve pak se pokračuje.

Akceptační kritéria kroku 1:
- Na čistém Windows s Pythonem 3.11+ stačí dvojklik na `start.bat`, aplikace se nainstaluje, spustí a otevře v prohlížeči.
- Kliknutí na tabulku v ERD i na `[[odkaz]]` v textu otevře plovoucí okno s daty.
- Všechny příklady na hotových stránkách dají stejný výsledek jako v dokumentu (včetně barev).
- Cvičení se dají vyřešit a *Check* správně pozná správné i špatné řešení.
- Reset v Nastavení vrátí data i strukturu.
- Přepnutí jazyka změní rozhraní i obsah.
- `pytest` projde.

### Krok 2 a další (později, po schválení kroku 1)
Postupně doplnit obsah: DQL (zbytek) → DML → DDL → TCL → DCL → Catalog → Practice. Transakce: simulace dvou session (dvě připojení) v UI. Přihlášení pro režim web.

---

## 15. Mimo rozsah (zatím)
- Skutečná implementace přihlášení (jen rozhraní).
- Oracle engine.
- Hodnocení / export výsledků studentů pro vyučujícího.
