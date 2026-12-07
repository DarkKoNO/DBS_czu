# Stav projektu (k 7. 12. 2026, verze 0.5.7)

Záznam toho, co je hotové, co chybí a co se s vyučujícím dohodlo. Při další práci ho aktualizujte. Přehled
obsahu se generuje příkazem `python tools/content_report.py` (tabulka na konci).

## 1. Hotové funkce aplikace

**Výuka:**
- stránky témat: „V kostce“, teorie, boxy, příklady s barevným zvýrazněním jako ve studijním dokumentu,
  cvičení s kontrolou, nápovědou a řešením;
- **kvíz** (`type: quiz`) pro teorii bez SQL: jedna nebo více správných odpovědí, vysvětlení u možností
  i celkové, Zkusit znovu / Řešení; počítá se do pokroku, *Všech cvičení* i *Smíšeného testu*;
- **konceptuální (E-R) diagramy** v obsahu (`diagrams:`, `{{er:id}}`): notace Data Modeleru (atributy `# * o U`,
  plná / čárkovaná půlčára, vraní noha, identifikační vztah, ISA, XOR oblouk) a pro srovnání vraní noha (IE), UML
  a Chen; světlý i tmavý režim, zvětšení ⤢, přesun entit, v režimu local kopírování souřadnic ⧉;
- **relační schéma** v obsahu: textový zápis jako v testu (```` ```relschema ````: klíč podtržený, `*` povinné,
  `R[a] ⊆ S[b]`, cizí klíče modře) a diagram `notation: relational` = text + obrázek relačního modelu v notaci
  Data Modeleru (`P`/`F`/`U`, kreslí `erd.js` v režimu `static`, bez databáze); loader hlídá neznámé atributy,
  cizí klíč na celý klíč a souvislý zápis složeného klíče;
- vyhledávání;
- procvičování: všechna cvičení a smíšený test.

**Relační algebra:**
- parser a překlad do SQL;
- RA editor s panelem symbolů;
- převod SQL → RA v playgroundu.

**Playground:**
- SQL a RA na jedné stránce;
- výběr databáze: výuková (jen čtení) nebo moje;
- filtr ukázkové databáze;
- panel tabulek a sloupců, klik vloží název do editoru;
- tlačítko ERD.

**Databáze:**
- **výuková DB:** jen pro čtení, každý příkaz končí ROLLBACK;
- **moje databáze:** trvalá; „Vymazat a nahrát…“ nahraje vybrané ukázkové databáze (strukturu, nebo i data);
- **kopie příkladů a cvičení:** trvalé pro uživatele a příklad (viz níže);
- **ukázkové databáze jako složky:** Kino (cinema), Nemocnice (hospital), Normalizace (normalization, tabulky `nf_`),
  Transakce (transactions, tabulky `tx_`), Fyzické uložení (physical, tabulky `ph_` s 5 000 / 10 001 řádky);
- **přibalený PostgreSQL** (výchozí lokálně, `database.engine = "bundled"`, 6. 12. 2026, `docs/DB_PLAN.md`
  fáze 2 + 3): balíček zonky z Maven Central (SHA-1 pevně v kódu + zveřejněný `.sha1`), programy v `runtime/`
  (v cestě s diakritikou per počítač v `%LOCALAPPDATA%\SQLTrainer\runtime`, viz kap. 4), data v
  `data/postgres/<verze>/`, port 54329 (náhradní 54330–54339), jen 127.0.0.1, vygenerované heslo, hlášky
  anglicky; při pádu aplikace další start najde běžící server; záloha na SQLite vždy s oznámením (konzole,
  hláška jednou za start, Nastavení + Zkusit znovu), kódy E7001–E7012; přechod na novou hlavní verzi kopií
  uživatelských schémat v Pythonu (`app/db/pg_transfer.py`, balíček nemá `pg_dump`), starý cluster jako
  `<verze>.zaloha`; ruční start / stop `tools/pg_server.py`;
- **SQLite** (záloha) a **externí PostgreSQL** (pokročilé, beze změny).

**Datový model (ERD):**
- **vykreslení:** v plovoucím okně, kreslí ho prohlížeč; tabulky jde přetahovat, čáry jsou esíčka
  z řádku FK do PK;
- **notace Data Modeleru** (jako konceptuální diagramy): `P`/`F`, `*`/`o` u sloupců, plná / čárkovaná
  půlčára, vraní noha, příčka u FK v PK; světlý i tmavý režim;
- **kardinality:** odvozené z omezení;
- **tlačítka u karet:** u každého příkladu a cvičení jsou tlačítka **Tabulky** (panel vlevo v kartě) a
  **Diagram** (plovoucí ERD); oranžově se zvýrazní tabulky aktivního editoru nebo karty. Vše v `app/ui/buttons.py`:
  - pořadí jen na jednom místě: `EXAMPLE_ORDER` = Diagram, Tabulky, Editovat příkaz;
    `EXERCISE_ORDER` = Spustit, Zkontrolovat, Diagram, Tabulky, Přeložit do SQL, Nápověda, Řešení;
  - barvy: akce (Spustit, Zkontrolovat) plná modrá, ostatní bílé s modrým obrysem; přepínač s otevřeným panelem
    (Editovat příkaz, Tabulky, Nápověda, Řešení) je světle modrý, má text „Zavřít …“ a ikonu ✕ (`set_open`);
  - ikony Material Symbols Outlined (součást NiceGUI, fungují offline; `st_button` přidá prefix `sym_o_`),
    tenká čára, text tloušťky 500, mezera vlevo od ikony = mezera mezi ikonou a textem;
  - karty cvičení mají šedomodrý akcent (#5B7083), nadpis Oblíbené je modrý (hvězdička zlatá); zelená zůstává jen
    jako „správně / vyřešeno“ (✓, hláška Správně, pruh pokroku) a u rámečku Tip;
- **rozmístění:**
  - výchozí rozmístění nastavuje administrátor v editoru (Graphviz automaticky + ruční úpravy);
  - uživatel si tabulky může posunout pro sebe, ↺ vrátí výchozí;
- **okno:** zapamatuje si polohu a velikost.

**Menu:**
- víceúrovňové, s filtrem;
- **Oblíbené:** hvězdička v menu i u nadpisu;
- po otevření stránky se menu rozbalí a posune na aktuální položku.

**Jeden uživatel / více uživatelů** (6. 12. 2026, `docs/DB_PLAN.md` fáze 4):
- aplikace (Windows i Docker) začíná s jedním uživatelem bez přihlášení; *Nastavení → Více uživatelů* zapne
  účty: kdo zapíná, stane se administrátorem a jeho dosavadní pokrok a databáze přejdou na jeho účet; vypnutí
  (admin) vrátí jednoho uživatele s daty administrátora, účty zůstanou; `mode = web` (NAS) je vynucuje;
- přístup z jiných počítačů (`server.host`) jen s více uživateli; tajemství cookies se vygeneruje do `data/`;
- účet: login, **e-mail** (povinný, jedinečný, přihlášení i e-mailem), heslo, role student / **učitel** / admin,
  **učitel studenta** (výchozí administrátor; při odchodu učitele přejdou studenti na administrátora);
- učitel: menu **Moji studenti** (`/students`): své studenty a jejich pokrok, zakládání, import CSV, nové heslo,
  blokování; admin: **Uživatelé** (`/users`) se sloupcem učitel; CSV se sloupcem `teacher`;
- vynucená změna hesla, throttling, odhlášení při změně hesla nebo zablokování; kódy E2008–E2010.

**Bezpečnost PostgreSQL** (6. 12. 2026): SQL každého uživatele běží pod jeho vlastní přihlašovací rolí (vlastní
sandbox a kopie), výukové schéma vlastní zvláštní role; aplikace nikdy nespouští kód uživatele jako administrátor DB
(pohledy, triggery); timeout hlídá i klient; COMMIT schovaný za komentářem / ABORT ve výukové DB skončí chybou.
Testy `tests/test_pg_isolation.py`. Bez oddělení (DB bez práva zakládat role) nejde více uživatelů zapnout.

**Provoz:**
- bootstrap pro Windows (venv mimo OneDrive, nabídka instalace Pythonu);
- aktualizace z GitHubu: git i ZIP; repozitář je **veřejný**, ZIP aktualizace je ověřená vyučujícím; dotaz na
  aktualizaci ukazuje jen počet souborů ke stažení (soubory ke smazání se mažou bez výpisu);
- **kopie příkladů a cvičení** (6. 12. 2026, `docs/DB_PLAN.md` fáze 1): každý uživatel má pro každý příklad /
  cvičení vlastní trvalou kopii DB, vzniká líně při prvním Spustit (editor příkladu, Spustit u cvičení, konzole A/B);
  tlačítko Reset databáze vedle Spustit (popis kopie v tooltipu, od 0.5.1); Zkontrolovat nad původními daty; okna tabulek ukazují kopii; úklid časovačem v aplikaci
  (Nastavení: dny, Uklidit teď, poslední úklid; uživatel: Smazat moje kopie); vše v `data/` (`%TEMP%` zrušen);
  varování při běhu z OneDrive; kódy E6001–E6007. Ověřeno na SQLite i na přibaleném PostgreSQL 19
  (celý `pytest` s `SQLTRAINER_TEST_PG_*`, 6. 12. 2026);
- Docker (6. 12. 2026):
  - jen PostgreSQL (přibalený server jako na Windows, programy už v image), bez SQLite; nenaběhne-li, kontejner
    skončí s kódem;
  - `docker-compose.yml` pro sebe (jeden uživatel, port na 127.0.0.1), `portainer-stack.yml` pro NAS (více
    uživatelů, první admin z proměnných);
  - běží bez roota (tini, entrypoint doplní uživatele PUID), healthcheck; záloha `python -m app.backup` (pg_dump);
  - GitHub Actions: pytest → kouřový test image (jeden i více uživatelů, záloha) → image pro amd64 a arm64 do GHCR.
    Lokálně ověřeno v Docker Desktop (build, start, záloha, web mód, restart).
- **GitHub Codespaces** (0.5.7, 7. 12. 2026): `.devcontainer/` – při vytvoření instalace (`start.py --prepare`),
  při připojení automatický start a otevření portu 8080 v prohlížeči; odkaz `codespaces.new` v README. Ověřeno
  v Dockeru na obrazu `devcontainers/python:3.12` (Linux amd64: přibalený PostgreSQL běží, dotaz v Playgroundu);
  v samotném Codespaces neověřeno (bod 27).

**Chyby:**
- jedinečné kódy `E####`;
- výzva kontaktovat administrátora;
- e-mail administrátora se nastavuje v Nastavení.

**O aplikaci a verze:**
- stránka **O aplikaci** (`content/topics/about/about.yaml`, poslední v menu): autoři Ing. Jakub Konopásek, Ph.D.,
  a Ing. Josef Pavlíček, Ph.D. (KII PEF ČZU), kontakty podle stránky „Členové katedry“, odkaz na GitHub;
- pod ní seznam změn z `CHANGELOG.md` / `CHANGELOG.en.md` (v kořeni repozitáře, tedy i na GitHubu);
  verze v `app/__init__.py`, test hlídá shodu; pravidlo v `CLAUDE.md`;
- odkazy v textech jsou podtržené a vnější se otevírají v nové záložce.

**Vzhled:**
- světlý i tmavý režim aplikace (nezávislý na OS);
- velikost písma pro projektor;
- čeština i angličtina.

## 2. Obsah – souhrn

- **Soupis všech prezentací** (5. 12. 2026): `docs/CONTENT_PLAN.md` – co která prezentace obsahuje, kde je to
  v aplikaci, co chybí, rozhodnutí s vyučujícím a plán po fázích (každá fáze = nový chat).
- **SQL** (sekce SQL, přednášky L6–L8 a studijní dokument): **všechny stránky podle SPEC jsou hotové**
  (DQL, DML, DDL, TCL, DCL, katalog, procvičování). Nově **Lab 6** jako stránka `sql-hospital`
  (SQL nad databází hospital: 4 příklady, 21 cvičení).
- **Relační algebra** (Lecture 3 and 4, Lab 3, Lab 4, MidTermTest, výklad hospital): **hotová** včetně
  procvičování (25 cvičení). Prezentace v `Přednášky všechny/` jsou s podklady RA a SQL shodné, nic nechybí.
- **Úvod** (fáze 2, 5. 12. 2026): `what-is-dbs` a `dbs-architecture` hotové (Lecture -1, L2 slide 3–4,
  L11 slide 2, 5), každá s 2 příklady a 6 otázkami kvízu. Věcné nepřesnosti ve slidech jsou v
  `docs/CONTENT_PLAN.md`, kap. 5.
- **Všechny fáze obsahu (1–8) jsou hotové**, žádná stránka není ve stavu „připravuje se“.
- **Konceptuální modelování** (fáze 3, 5. 12. 2026): kreslení E-R diagramů (4 notace) a stránka `er-model`
  (proč model, entita × instance, atributy a IO, vztah, slovní a grafický zápis, srovnání notací, konceptuální ×
  relační schéma; 7 otázek kvízu). Datový model (ERD) v RA a SQL je překreslený do notace Data Modeleru.
  Markdown nově nebere `_` jako kurzívu (`code-friendly`): opravuje `name_c`, `manager_name` na stránce
  Ukázková databáze.
- **Kardinalita, slabé entity, ISA** (fáze 4, 5. 12. 2026): stránky `er-cardinality` (1:1, 1:N, M:N, parcialita,
  čtení větou, 4 notace, plnění DB s povinným členstvím na obou stranách, atributy vztahu a rozklad M:N, rekurzivní
  vztah, řešené úlohy Lab 1 a Lab 2: DUNA, knihovna, autopůjčovna, pacient–lůžko, videopůjčovna, T1, T2) a
  `er-weak-isa` (slabá entita – obě situace, ISA a její rozklad s obloukem XOR, ISA × role, XOR obecně, smyčky Zebra
  a Shop s dodatečnými IO, ZOO z MidTermu); každá 7 otázek kvízu, většina s diagramem. Kreslení: víc rekurzivních
  vztahů jedné entity (smyčky v různých rozích), větší rozestup souběžných vztahů, `[[` v datech diagramu (oblouk)
  se už nečte jako odkaz na tabulku. Nové nálezy ve slidech (L2, Lab 1, Lab 2, MidTerm) jsou v `docs/CONTENT_PLAN.md`,
  kap. 5, a v dokumentu pro autora slidů.
- **Převod E-R → relace** (fáze 5, 5. 12. 2026): dvě stránky (schváleno). `er-to-relational`: postup, zápis podle testu
  (klíč podtržený, `*` u každého povinného atributu mimo klíč – slidy ji vynechávají), silná entita, 1:1 ve 3 variantách,
  1:N ve 2, rekurzivní vztah, M:N (prostý, rozklad silnou i slabou entitou, odkaz na `movie_cast` a `performance`),
  ztracená informace, rady z Lab 7; řešené Lab 5 Person, Driver–Car, Cinema–Program; 7 příkladů, 1 cvičení SQL,
  6 otázek kvízu. `er-to-relational-advanced`: slabá entita (obě situace), migrace složeného klíče, ISA ve 3 variantách
  s tabulkou výhod, víc vztahů mezi entitami, smyčky (Region–Place–Rabbit z MidTermu), řešené Lab 5 Zoo (cvičení),
  Badge–Name–Testing, Hotels, Bank; 5 příkladů, 1 cvičení SQL, 6 otázek kvízu. Každý případ: E-R diagram „před“,
  relační schéma textem i obrázkem „po“, SQL. 17 nových nálezů ve slidech (L5, Lab 5, MidTerm) je v
  `docs/CONTENT_PLAN.md`, kap. 5.
- **Normalizace** (fáze 6, 5. 12. 2026): pět stránek (schváleno, pátá navíc na přání vyučujícího).
  `functional-dependencies`: dva přístupy k návrhu, anomálie vložení / aktualizace / smazání na tabulce PROGRAM
  (spustitelné SQL), FZ jako IO, triviální FZ, ověření FZ v datech `GROUP BY … HAVING COUNT(DISTINCT …) > 1`.
  `closure-keys`: Armstrongovy axiomy × pravidla FD1–FD4 ze slidů, odvození krok po kroku, algoritmus uzávěru X⁺
  s tabulkou kroků, nadklíč, klíč, postup hledání všech klíčů, řešené Lab 8 Task 1 a 2. `normal-forms`: 1NF–BCNF,
  u každé tabulka s porušením, jak ho poznat, oprava rozdělením (diagram relačního modelu + SQL), 4NF informativně,
  rozhodovací tabulka. `decomposition`: ztrátová × bezztrátová (Heathova podmínka, SQL `EXCEPT`), zachování FZ,
  algoritmus BCNF, syntéza 3NF, rozbor R_I–R_VII ze slidu 7. `normalization-practice`: e-shop z jedné tabulky
  krok za krokem do 3NF, migrace dat a kontrola. Celkem 23 příkladů, 46 cvičení (15 SQL, 31 kvíz). Nová ukázková
  databáze `normalization` (12 tabulek `nf_`). Opraveno: v tmavém režimu byly řetězce a čísla uvnitř zvýraznění
  (`hl-mark`) málo čitelné (týkalo se všech stránek). 9 nových nálezů ve slidech (L9, Lab 8) je v
  `docs/CONTENT_PLAN.md`, kap. 5. Návrh typu cvičení na FZ s automatickou kontrolou je tamtéž (kap. 4, fáze 6).
- **Teorie transakcí** (fáze 7, 5. 12. 2026): pět stránek (`isolation-levels` navíc). `acid`: proč transakce, začátek
  a konec, stavový diagram (aktivní → částečně potvrzená → potvrzená / chybná → zrušená), ACID s mechanismem u každé
  vlastnosti. `schedules`: zápis r/w, sériový × uspořádatelný rozvrh, konflikty RW/WR/WW, precedenční graf, ztracená
  aktualizace a špinavé čtení na letenkách, zotavitelný rozvrh, kaskádový rollback. `isolation-levels`: čtyři anomálie,
  úrovně 0–3 a SQL standard, PostgreSQL / Oracle / SQLite, MVCC. `locking`: zámky S/X a matice, legální ≠ uspořádatelný
  (slide 20), 2PL a striktní 2PL, uváznutí a graf čekání, granularita. `recovery`: druhy poruch, žurnál, WAL, checkpoint,
  časová osa T1–T5 s UNDO/REDO, srovnání Oracle / PostgreSQL / SQLite. Příklady běží ve **dvou relacích nad SQLite**
  (neviditelný nepotvrzený zápis, zámek čtenáře blokuje commit zapisujícího, uváznutí dvou zapisujících, `BEGIN IMMEDIATE`,
  porušené CHECK uvnitř transakce). Celkem 9 příkladů, 32 cvičení (2 SQL, 30 kvíz). Nová ukázková DB `transactions`.
- **Fyzická vrstva** (fáze 8, 5. 12. 2026): nová skupina v menu se čtyřmi stránkami. `physical-storage`: bloky,
  tablespace / segment / extent / blok (Oracle), ROWID, přístup asociativní × adresou (`EXPLAIN QUERY PLAN`), heap,
  IOT (`WITHOUT ROWID`), cluster. `index-btree`: struktura B-/B+-stromu (definice opravená proti slidu 18), výška,
  rovnost, rozsah, funkce a složený index (kdy se index nepoužije), selektivita. `index-bitmap`: bitmapy jako sloupce
  `CASE`, AND/OR/NOT, počítání, kdy bitmapu ano a kdy ne (OLTP × DSS). `query-processing`: parse / bind / execute /
  fetch, bind proměnné, optimalizátor podle ceny, plán spojení s indexem a bez něj, materializovaný pohled,
  denormalizace. Celkem 14 příkladů, 25 cvičení (5 SQL, 20 kvíz). Nová ukázková DB `physical` (`ph_title` 5 000 řádků,
  `ph_copy` 10 001 řádků, generované v SQL).
- **Závěr (fáze 8):** `how-to-use` popisuje celý předmět a strukturu zkoušky (BIE-DBS Cookbook, slide 5–6) s odkazy
  na stránky; *Smíšený test* už bere i otázky kvízu z teorie. Opraveno: bloky ```` ```text ```` (ASCII diagramy) měly
  mezery mezi řádky a pozadí u každého řádku; v tmavém režimu byla zvýrazněná čísla v tabulkách výsledků
  (`td.num.hl-*`) bílá na světlém pozadí (týkalo se všech stránek). 13 nových nálezů ve slidech (Lecture 10: 7, Lecture 11: 6)
  je v `docs/CONTENT_PLAN.md`, kap. 5.
- **Obsah pro PostgreSQL** (fáze 5 `docs/DB_PLAN.md`, 6. 12. 2026, verze 0.5.0): PostgreSQL je hlavní databáze,
  texty i výsledky příkladů platí pro něj.
  - **Červený rámeček na SQLite:** nový blok `sqlite:` v YAML (příklad i cvičení): `diff` (cs + en, povinné)
    popisuje rozdíl; volitelně vlastní SQL / kroky / řešení / texty pro SQLite. Rámeček se ukáže jen při běhu na
    SQLite; na PostgreSQL mají příklady jen pro SQLite neutrální poznámku. Test hlídá, že každý příklad / cvičení
    omezené na jeden engine má `sqlite.diff`. Převedeno 13 boxů `type: engine` (alias ve WHERE, ALTER TYPE,
    odložené IO, DROP, TRUNCATE, aktualizovatelný pohled, CHECK OPTION, MERGE, agregace, CAST, GROUP BY, FETCH FIRST,
    ALL).
  - **Scénáře transakcí:** kroky běží každý ve vlastním vlákně; na PostgreSQL krok **opravdu čeká** na zámek a
    časová osa ukáže „⏳ čekal na zámek, dokončeno po kroku n“. Hlavní kroky jsou chování PostgreSQL (zámky řádků),
    původní kroky SQLite jsou v `sqlite.steps` s popisem rozdílu: `tx-lock`, `sch-interleaved`, `lock-deadlock`
    (skutečné uváznutí, oběť A), `lock-immediate` (`SELECT … FOR UPDATE`), `iso-repeatable`, `iso-phantom`
    (READ COMMITTED → REPEATABLE READ). Konzole A/B na PG čeká až 30 s (hlídač prodlužuje časový limit, dokud relace
    čeká na zámek) a ukáže „⏳ čeká…“.
  - **Fyzická vrstva a indexy:** `EXPLAIN (COSTS OFF)` místo `EXPLAIN QUERY PLAN` (SQLite verze v `sqlite.sql`),
    zvýraznění řádku plánu (`contains`), `ctid` místo ROWID, `SET enable_seqscan = off` tam, kde malá tabulka
    vede k Seq Scan; po nahrání dat běží `ANALYZE` (stabilní plány). IOT (`WITHOUT ROWID`) zůstává jen SQLite.
  - **Katalog:** `information_schema` / `pg_indexes` s `current_schema()`, verze pro SQLite v `sqlite.sql`.
  - **DCL:** box „proč“ – uživatel v kopii nemá CREATEROLE, CREATE ROLE / USER skončí chybou oprávnění (záměr).
  - Porovnání všech příkladů SQLite × PG: kromě omezených příkladů se liší jen pořadí řádků u dotazů bez ORDER BY.
- **Ověření na všech databázích** (fáze 6 `docs/DB_PLAN.md`, 6. 12. 2026): automatická část hotová.
  - testy příkladů, scénářů, cvičení, kontroly řešení a transakcí běží na **SQLite, přibaleném i externím
    PostgreSQL** (`any_engine`, asi 4 000 testů jen v `test_examples.py`); všechny prošly;
  - nové testy: přepnutí na externí PostgreSQL a zpět, nedostupný externí server → SQLite s oznámením (E1002),
    záloha při selhání přibaleného serveru (už dřív), červené rámečky jen na SQLite;
  - v prohlížeči ověřeno: SQLite (rámečky, světlý i tmavý režim, 1600 px), přibalený PostgreSQL (časová osa
    s čekáním, uváznutí, konzole A/B, zvýraznění plánu). **Externí PostgreSQL v prohlížeči neověřen**
    (přepnutí by změnilo místní `config.toml`); pokrývá ho `test_engines.py` – zbývá ručně při závěrečném
    testování vyučujícím, spolu s nasazením na NAS.
- **Další krok:** závěrečné ruční testování a nasazení na NAS (vyučující), zadání v `docs/NEXT_CHAT_BRIEF.md`.

## 3. Otevřené body

| # | bod | poznámka |
|---|---|---|
| 1 | **nasazení na NAS** přes Portainer | připravené (README, `portainer-stack.yml`, PostgreSQL v image), image ověřený lokálně v Docker Desktop, na NAS zatím nenasazené |
| 2 | ~~okna tabulek na stránce o transakcích ukazují výukovou DB, ne kopii konzole~~ | **vyřešeno fází 1**: okna ukazují poslední použitou kopii (v záhlaví „tvoje kopie“) |
| 3 | ~~konzole transakcí ve dvou záložkách jednoho uživatele sdílí kopii~~ | **záměr**: kopie je jedna pro uživatele a příklad (schváleno) |
| 4 | diagram nečte UNIQUE (vztah 1:1 jen když je FK celý PK) | v ukázkových DB nevadí |
| 5 | ~~webová verze v Dockeru po posledních změnách neověřená~~ | **fáze 4**: image s PostgreSQL ověřený lokálně (start, přihlášení, záloha); UI v Dockeru projít při nasazení na NAS |
| 6 | ~~PostgreSQL: nahrávání datasetů do vlastní DB~~ | **ověřeno fází 6**: `test_engines.py::test_load_datasets_into_own_database` na všech třech databázích; mazání účtu `test_copies.py` |
| 7 | mobil: panel tabulek v kartě na úzké obrazovce | CSS je, neověřené |
| 8 | throttling podle IP za reverse proxy | limit 30 pokusů na IP by platil pro proxy; doplnit čtení skutečné adresy podle použité proxy |
| 9 | ~~`config.toml` v gitu~~ | **vyřešeno v 0.5.3**: v gitu jen `config.example.toml`, `config.toml` vzniká při prvním startu; Nastavení nezapisuje proměnné prostředí (0.5.2) |
| 10 | ~~přibalený PostgreSQL zůstával běžet po zavření okna aplikace~~ | **vyřešeno v 0.5.3**: hlídač `app/db/pg_watchdog.py` (od 0.5.4 bez okna), ověřeno tvrdým zabitím aplikace; od 0.5.5 zavření prohlížeče aplikaci ukončí (`app/browser_exit.py`) |
| 11 | GitHub Actions: akce `docker/*` hlásí Node 20 | GitHub je spouští na Node 24, funguje; při další verzi akcí aktualizovat |
| 10 | stránky a obsah „připravuje se“ | viz kap. 2 a `docs/CONTENT_PLAN.md` |
| 11 | ~~převod SQL → RA: nejednoznačný atribut (`pat.pid` × `missing.pid`)~~ | **opraveno 5. 12. 2026**: převodník sleduje kvalifikátory odvozených relací a kolidující tabulce dá vlastní proměnnou (`pat2 := pat`); týká se i `IN` nad stejnou tabulkou a CTE použitého dvakrát |
| 12 | věcné chyby v Lab 6, Lecture -1, Lecture 2, Lab 1, Lab 2, MidTermTest, Lecture 11, Lecture 5, Lab 5, Lecture 9, Lab 8 a Lecture 10 (67 nálezů) | `docs/CONTENT_PLAN.md`, kap. 5; souhrn pro autora slidů je v dokumentu [Nesrovnalosti v prezentacích](https://claude.ai/artifact/48uZhPz5FZgw55JHapx3Zj) (předat kolegovi); v aplikaci opravené |
| 14 | stránka `er-model` na mobilu | diagramy se zmenší na šířku stránky (čitelné přes ⤢) |
| 15 | obrázek relačního schématu (`notation: relational`) nemá zvětšení ⤢ | na mobilu malý; tabulky jde přetáhnout |
| 16 | ~~`insert.yaml`: změny po „Editovat příkaz“ se vracely ROLLBACKem~~ | **vyřešeno fází 1**; upraveny i texty v „Jak používat tento web“, COMMIT/ROLLBACK a ACID |
| 18 | ~~kopie příkladů na PostgreSQL neověřené~~ | **vyřešeno 6. 12. 2026**: celý `pytest` na přibaleném PostgreSQL 19 prošel (kromě bodu 17) |
| 19 | přibalený PostgreSQL: přechod na novou hlavní verzi kopíruje jen běžné objekty | tabulky, data, klíče, CHECK, indexy, pohledy (i materializované), sekvence, identity, funkce, triggery, collation; doménu, enum, pravidla, politiky, dědičnost, partitioning odmítne **před** zápisem (E7011, běží dál stará verze). Test 18 → 19 v `tests/test_bundled.py` (`SQLTRAINER_TEST_BUNDLED=1`) |
| 20 | přibalený PostgreSQL neověřený na macOS, pod účtem administrátora a s antivirem jiným než Defender | balíčky a SHA-1 pro macOS / Linux jsou v kódu; Windows 11 (běžný uživatel, Defender) ověřen; Linux amd64 ověřen v Dockeru (image i obraz pro Codespaces) |
| 21 | data přibaleného PostgreSQL ve složce OneDrive | v tomto projektu funguje (testy, aplikace); OneDrive synchronizuje cluster (stovky souborů, WAL omezený na 128 MB) – trvá doporučení přesunout aplikaci mimo OneDrive |
| 17 | ~~`test_postgres_examples` padá na transakčních scénářích; scénáře se na PostgreSQL chovají jinak~~ | **vyřešeno fází 5**: test ověřuje i scénáře (časovou osu, `expect_error`); scénáře mají verzi PG i SQLite; `tx-ddl` se chová stejně (DDL se vrací ROLLBACKem v obou) |
| 26 | scénáře na PG: krok, který čeká na zámek, se pozná po 0,5 s | při velmi pomalém serveru by se pomalý (nečekající) krok mohl označit jako „čekal“; na přibaleném PG nenastává |
| 22 | přechod na novou hlavní verzi PG (`pg_transfer`) běží jako superuser | při kopírování dat by se mohly vyhodnotit funkce uživatele v CHECK / generovaných sloupcích; riziko jen při upgradu, opravit (kopírovat pod rolí uživatele) |
| 23 | PostgreSQL: běh v kopii otevírá 2 spojení (SCRAM), asi 70 ms | stačí; při zátěži pool spojení per role |
| 24 | v Dockeru se `config.toml` nepřenáší (není ve svazku) | nastavení přes proměnné prostředí a `data/site.json`; zatím nevadí |
| 25 | učitel: zatím jen přehled pokroku | testy / zadání pro studenty jsou další rozvoj |
| 27 | Codespaces ověřené jen v Dockeru na stejném obrazu | po pushi jednou otevřít codespace z README a zkontrolovat automatické otevření karty a běh dotazů přes přesměrovaný port |
| 13 | ~~tlačítka s obrysem mají v tmavém režimu nízký kontrast~~ | **opraveno**: všechna tlačítka na stránkách jdou přes `buttons.st_button` (stejná velikost, písmo, bez verzálek), v tmavém režimu světlá barva |

## 4. Rozhodnutí s vyučujícím (výběr)

| rozhodnutí | |
|---|---|
| výuková DB bez resetu, jen pro čtení; zápis jen do „Moje databáze“ s vymazáním a nahráním ukázkových DB kdykoli | ano |
| ~~web jen s přihlášením; učitel vidí seznam jen ke čtení~~ → jeden uživatel výchozí, více uživatelů přepínačem (admin = kdo zapne); e-mail povinný; učitel má své studenty (menu Moji studenti, zakládá je); v Dockeru jen PostgreSQL ve stejném image (fáze 4, 6. 12. 2026) | ano |
| datový model varianta B6 (Graphviz rozmístění, esíčka, ruční přesun); rozmístění Kina podle vyučujícího | ano |
| zvýraznění v diagramu podle aktivního editoru; u cvičení tabulky z řešení (záměrná nápověda) | ano |
| tlačítka Tabulky a ERD u každé karty; tlačítko v záhlaví zrušené | ano |
| oblíbené v menu, hvězdička i u nadpisu | ano |
| chybové hlášky dvojjazyčně (UI v jazyce uživatele, hlášky databáze anglicky), kód chyby a kontakt na admina | ano |
| repozitář GitHub `DarkKoNO/DBS_czu`, větev `master`, veřejný | ano |
| nasazení na NAS přes Portainer stack z GitHubu (image z GHCR) | ano |
| teorie bez SQL: cvičení typu kvíz s vysvětlením; E-R diagramy vlastním kreslením v notaci Data Modeleru | ano |
| doplňování obsahu po fázích, každá v novém chatu (`docs/CONTENT_PLAN.md`) | ano |
| cílový dialekt PostgreSQL: trvalé kopie DB pro příklady, přibalený PostgreSQL lokálně (SQLite záloha), PG na NAS (`docs/DB_PLAN.md`, 6. 12. 2026) | ano |
| formát E-R diagramů v YAML a vzory; ERD v RA a SQL ve stejné notaci Data Modeleru; srovnání notací na `er-model` | ano (fáze 3) |
| normalizace: 4 stránky podle plánu + `normalization-practice` (praktický příklad krok za krokem), ukázková DB `normalization`; typ cvičení na FZ jen jako návrh | ano (fáze 6) |

## 5. Pokrytí obsahu (výstup `tools/content_report.py`)

| Sekce | Skupina | id | Stránka | Stav | Přednáška | Příklady | Cvičení |
|---|---|---|---|---|---|---|---|
| Základy DBS | Úvod | `how-to-use` | Jak používat tento web | hotovo | Study material, chapter 1; BIE-DBS Cookbook, slides 5–6 | 1 | 1 |
| Základy DBS | Úvod | `what-is-dbs` | Co je databázový systém | hotovo | Lecture -1, slides 3–7, 9 | 2 | 6 |
| Základy DBS | Úvod | `dbs-architecture` | Architektura DBS (ANSI/SPARC) | hotovo | Lecture -1, slide 8; Lecture 2, slides 3–4; Lecture 11, slides 2, 5 | 2 | 6 |
| Základy DBS | Konceptuální modelování | `er-model` | E-R model | hotovo | Lecture 2, slides 2–12, 28; Lab 1, slides 9–10, 12 | 0 | 7 |
| Základy DBS | Konceptuální modelování | `er-cardinality` | Kardinalita a parcialita | hotovo | Lecture 2, slides 13–18, 21–24; Lab 1, slides 10, 12, 14–15; Lab 2, slides 6–11 | 0 | 7 |
| Základy DBS | Konceptuální modelování | `er-weak-isa` | Slabé entity, ISA hierarchie | hotovo | Lecture 2, slides 19–20, 25–27; Lab 1, slides 10–11; Lab 2, slides 2–5; MidTermTest, slide 2 | 0 | 7 |
| Základy DBS | Konceptuální modelování | `er-to-relational` | Převod E-R modelu na relace | hotovo | Lecture 5, slides 10–21, 26; Lab 5, slides 2–5; Lab 7, slide 2 | 7 | 7 |
| Základy DBS | Konceptuální modelování | `er-to-relational-advanced` | Převod slabých entit, ISA a smyček | hotovo | Lecture 5, slides 22–26; Lab 5, slides 4, 6, 8–11; MidTermTest, slide 3 | 5 | 7 |
| Relační algebra | Úvod do relační algebry | `ra-relational-model` | Relační model – základní pojmy | hotovo | Lecture 3 and 4, slides 2–14, 38–40 | 1 | 1 |
| Relační algebra | Úvod do relační algebry | `ra-hospital` | Databáze hospital | hotovo | Lab 3, Lab 4 | 3 | 0 |
| Relační algebra | Úvod do relační algebry | `ra-notation` | Notace, závorky a priority | hotovo | Lecture 3 and 4, slides 15–25; Lab 3 | 3 | 2 |
| Relační algebra | Unární operace | `ra-projection` | Projekce R[A] | hotovo | Lecture 3 and 4, slide 21; Lab 3; study text 4.1 | 4 | 3 |
| Relační algebra | Unární operace | `ra-selection` | Selekce R(podmínka) | hotovo | Lecture 3 and 4, slide 20; Lab 3, Lab 4; study text 4.2 | 6 | 4 |
| Relační algebra | Unární operace | `ra-renaming` | Přejmenování R[A->B] | hotovo | Lecture 3 and 4, slide 23; Lab 3, Lab 4; study text 4.3 | 3 | 2 |
| Relační algebra | Spojení | `ra-product` | Kartézský součin R×S | hotovo | Lecture 3 and 4, slides 17–19; study text 5.1 | 2 | 2 |
| Relační algebra | Spojení | `ra-natural-join` | Přirozené spojení R*S | hotovo | Lecture 3 and 4, slides 22–24; Lab 3, Lab 4; study text 5.2 | 6 | 3 |
| Relační algebra | Spojení | `ra-theta-join` | Θ-spojení R[p]S | hotovo | Lecture 3 and 4, slides 17–19; Lab 4; study text 5.3, 5.4 | 3 | 2 |
| Relační algebra | Množinové operace | `ra-union` | Sjednocení R∪S | hotovo | Lecture 3 and 4, slides 3, 17; study text 6, 6.1 | 3 | 2 |
| Relační algebra | Množinové operace | `ra-intersection` | Průnik R∩S | hotovo | Lecture 3 and 4, slides 3, 17; study text 6.2 | 3 | 2 |
| Relační algebra | Množinové operace | `ra-difference` | Rozdíl R\S | hotovo | Lecture 3 and 4, slides 3, 17; Lab 3; study text 6.3 | 3 | 3 |
| Relační algebra | Polospojení a antispojení | `ra-semijoin` | Přirozené polospojení R<*S, R*>S | hotovo | Lecture 3 and 4, slides 26–28; Lab 3; study text 7.1 | 5 | 3 |
| Relační algebra | Polospojení a antispojení | `ra-antijoin` | Antispojení R!<*S, R!*>S | hotovo | Lecture 3 and 4, slide 29; Lab 3, Lab 4; study text 7.2 | 4 | 2 |
| Relační algebra | Polospojení a antispojení | `ra-theta-semijoin` | Θ-polospojení a Θ-antispojení | hotovo | Lecture 3 and 4, slides 26–29; MidTermTest; study text 7.3, 7.4 | 3 | 2 |
| Relační algebra | Negace a kvantifikátory | `ra-exists` | „Aspoň jeden“ a „žádný“ | hotovo | Lecture 3 and 4, slides 30–35; Lab 4; study text 8, 8.1, 8.2 | 6 | 3 |
| Relační algebra | Negace a kvantifikátory | `ra-only` | „Některý ne“ a „pouze“ | hotovo | Lecture 3 and 4, slides 32, 35; Lab 4; study text 8.3–8.5 | 6 | 3 |
| Relační algebra | Negace a kvantifikátory | `ra-for-all` | „Všechny“ (∀) | hotovo | Lecture 3 and 4, slides 33–37; Lab 4; study text 8.6, 8.7 | 3 | 2 |
| Relační algebra | Dělení | `ra-divide` | Relační dělení R÷S | hotovo | Lecture 3 and 4, slides 3, 33–37; Lab 4; study text 9 | 7 | 4 |
| Relační algebra | Shrnutí a procvičování | `ra-cheat-sheet` | Shrnutí a tahák | hotovo | Lecture 3 and 4, slide 40; study text 10 | 0 | 0 |
| Relační algebra | Shrnutí a procvičování | `ra-practice` | Procvičování | hotovo | Lab 3, Lab 4, MidTermTest | 0 | 25 |
| SQL | Začínáme | `what-is-sql` | Co je SQL | hotovo | L6, slides 2–3 | 1 | 1 |
| SQL | Začínáme | `sample-db` | Ukázková databáze | hotovo | Study material, chapter 3 | 10 | 0 |
| SQL | Základy | `syntax` | Pravidla zápisu | hotovo | L6, slides 2–5 | 3 | 2 |
| SQL | Základy | `data-types` | Datové typy | hotovo | L8 (CREATE TABLE); study material 17.2 | 1 | 1 |
| SQL | Základy | `null` | NULL a tříhodnotová logika | hotovo | L6–L7 (NULL); study material chapter 5 | 5 | 4 |
| SQL | Základy | `processing-order` | Pořadí zpracování dotazu | hotovo | L7 (Q17); study material 4.13 and 9.5 | 2 | 1 |
| SQL | Základy | `ra-to-sql` | Relační algebra → SQL | hotovo | L6; study material chapter 7 | 2 | 2 |
| SQL | Dotazy – DQL (SELECT) | `select-from` | SELECT a FROM | hotovo | L6, Q1–Q3; study material 4.1–4.3, 4.12 | 4 | 3 |
| SQL | Dotazy – DQL (SELECT) | `distinct` | DISTINCT | hotovo | L6, Q2; study material 4.4 | 1 | 3 |
| SQL | Dotazy – DQL (SELECT) | `where` | WHERE | hotovo | L6, Q4–Q6; study material 4.6–4.8 | 3 | 3 |
| SQL | Dotazy – DQL (SELECT) | `predicates` | BETWEEN, IN, LIKE, IS NULL | hotovo | L6, Q7–Q9; study material 4.9–4.11 | 6 | 4 |
| SQL | Dotazy – DQL (SELECT) | `order-by` | ORDER BY | hotovo | L6, Q3; study material 4.5 | 3 | 2 |
| SQL | Dotazy – DQL (SELECT) | `limit` | LIMIT / FETCH FIRST | hotovo |  | 4 | 2 |
| SQL | Dotazy – DQL (SELECT) | `join-inner` | JOIN – vnitřní | hotovo | L6, Q10–Q14; study material 6.1–6.6, 6.8 | 7 | 4 |
| SQL | Dotazy – DQL (SELECT) | `join-outer` | JOIN – vnější, křížové, self-join | hotovo | L6–L7; study material 6.7, 6.9, 6.10 | 9 | 3 |
| SQL | Dotazy – DQL (SELECT) | `aggregates` | Agregační funkce | hotovo | L7, Q15–Q16; study material chapter 8 | 9 | 6 |
| SQL | Dotazy – DQL (SELECT) | `group-by` | GROUP BY a HAVING | hotovo | L7, Q17–Q18; study material chapter 9 | 11 | 6 |
| SQL | Dotazy – DQL (SELECT) | `subqueries` | Poddotazy | hotovo | L7; study material chapter 10 | 12 | 5 |
| SQL | Dotazy – DQL (SELECT) | `quantifiers` | EXISTS, ANY / ALL | hotovo | L7; study material 11.1–11.4, 11.7 | 6 | 4 |
| SQL | Dotazy – DQL (SELECT) | `division` | Dotazy „pro všechny“ (dělení) | hotovo | L7; study material 11.5–11.6, 14.2 | 4 | 2 |
| SQL | Dotazy – DQL (SELECT) | `set-operations` | UNION, INTERSECT, EXCEPT | hotovo | L7; study material chapter 13 | 8 | 4 |
| SQL | Dotazy – DQL (SELECT) | `expressions` | CASE, COALESCE, CAST | hotovo | L7; study material chapter 12 | 8 | 3 |
| SQL | Dotazy – DQL (SELECT) | `cte` | WITH (CTE) | hotovo | Study material chapter 14 | 4 | 2 |
| SQL | Změna dat – DML | `insert` | INSERT | hotovo | L8; study material 15.1 | 7 | 3 |
| SQL | Změna dat – DML | `update` | UPDATE | hotovo | L8; study material 15.2 | 4 | 3 |
| SQL | Změna dat – DML | `delete` | DELETE | hotovo | L8; study material 15.3 | 4 | 3 |
| SQL | Změna dat – DML | `upsert` | UPSERT (ON CONFLICT) | hotovo | Study material 15.4 | 4 | 2 |
| SQL | Struktura – DDL | `create-table` | CREATE TABLE | hotovo | L8; study material 17.1–17.2 | 3 | 2 |
| SQL | Struktura – DDL | `constraints` | Integritní omezení | hotovo | L8; study material 17.3, 17.5 | 7 | 1 |
| SQL | Struktura – DDL | `foreign-keys` | Cizí klíče a referenční akce | hotovo | L8; study material 17.4 | 4 | 1 |
| SQL | Struktura – DDL | `alter-table` | ALTER TABLE | hotovo | L8; study material 17.6 | 5 | 2 |
| SQL | Struktura – DDL | `drop` | DROP a TRUNCATE | hotovo | L8; study material 17.7 | 4 | 2 |
| SQL | Struktura – DDL | `views` | CREATE VIEW | hotovo | L8; study material chapter 16 | 5 | 2 |
| SQL | Struktura – DDL | `indexes` | CREATE INDEX | hotovo |  | 5 | 1 |
| SQL | Transakce – TCL | `commit-rollback` | COMMIT a ROLLBACK | hotovo | L8; study material 18, 18.1–18.2 | 3 | 2 |
| SQL | Transakce – TCL | `savepoint` | SAVEPOINT | hotovo | L8; study material 18.3 | 2 | 1 |
| SQL | Transakce – TCL | `autocommit` | Autocommit a DDL | hotovo | L8; study material 18, 18.4 | 2 | 0 |
| SQL | Oprávnění – DCL | `users-roles` | Uživatelé a role | hotovo | L8; study material 19, 19.1 | 3 | 2 |
| SQL | Oprávnění – DCL | `grant-revoke` | GRANT a REVOKE | hotovo | L8; study material 19.1–19.2 | 5 | 3 |
| SQL | Oprávnění – DCL | `dcl-setup` | Modelový scénář | hotovo | L8; study material 19.3–19.4 | 10 | 2 |
| SQL | Systémový katalog | `catalog` | Systémový katalog | hotovo | L8; study material 20 | 8 | 3 |
| SQL | Procvičování | `all-exercises` | Všechna cvičení | stránka aplikace |  | 0 | 0 |
| SQL | Procvičování | `mixed-test` | Smíšený test | stránka aplikace |  | 0 | 0 |
| SQL | Procvičování | `sql-hospital` | SQL nad databází hospital (Lab 6) | hotovo | Lab 6 | 4 | 21 |
| SQL | Procvičování | `cheat-sheet` | Tahák | hotovo | Study material, Appendix B | 0 | 0 |
| SQL | Procvičování | `dialects` | PostgreSQL vs Oracle vs SQLite | hotovo | Study material, Appendix B; boxes Oracle on the topic pages | 0 | 0 |
| Pokročilé DBS | Normalizace a funkční závislosti | `functional-dependencies` | Funkční závislosti | hotovo | Lecture 9, slides 2–8 | 6 | 9 |
| Pokročilé DBS | Normalizace a funkční závislosti | `closure-keys` | Uzávěr, klíče, Armstrongova pravidla | hotovo | Lecture 9, slides 9–13; Lab 8, slides 3 and 5 | 2 | 8 |
| Pokročilé DBS | Normalizace a funkční závislosti | `normal-forms` | Normální formy (1NF – BCNF) | hotovo | Lecture 9, slides 14–21; Lab 8, slides 2–4 | 6 | 11 |
| Pokročilé DBS | Normalizace a funkční závislosti | `decomposition` | Dekompozice a syntéza | hotovo | Lecture 9, slides 3, 6–7, 15, 17; Lab 8, slides 4–5 | 3 | 8 |
| Pokročilé DBS | Normalizace a funkční závislosti | `normalization-practice` | Normalizace krok za krokem | hotovo | Lecture 9; Lab 8, slide 2 (a complete example in the style of the lab) | 6 | 10 |
| Pokročilé DBS | Teorie transakcí | `acid` | Vlastnosti ACID | hotovo | Lecture 10, slides 2–9, 22 | 2 | 7 |
| Pokročilé DBS | Teorie transakcí | `schedules` | Rozvrhy a uspořádatelnost | hotovo | Lecture 10, slides 12–14, 20 | 2 | 7 |
| Pokročilé DBS | Teorie transakcí | `isolation-levels` | Anomálie a úrovně izolace | hotovo | Lecture 10, slides 13–16 | 3 | 6 |
| Pokročilé DBS | Teorie transakcí | `locking` | Zamykání a 2PL | hotovo | Lecture 10, slides 17–22 | 2 | 6 |
| Pokročilé DBS | Teorie transakcí | `recovery` | Zotavení z chyb | hotovo | Lecture 10, slides 10–11, 22; Lecture 11, slides 4–5 | 0 | 6 |
| Pokročilé DBS | Fyzická vrstva | `physical-storage` | Fyzické uložení, ROWID, organizace tabulek | hotovo | Lecture 11, slides 2–8, 16–17 | 4 | 6 |
| Pokročilé DBS | Fyzická vrstva | `index-btree` | B-strom | hotovo | Lecture 11, slides 9–10, 16, 18, 21 | 4 | 7 |
| Pokročilé DBS | Fyzická vrstva | `index-bitmap` | Bitmapový index | hotovo | Lecture 11, slides 11–15, 21 | 3 | 6 |
| Pokročilé DBS | Fyzická vrstva | `query-processing` | Zpracování a optimalizace dotazu | hotovo | Lecture 11, slides 19–21 | 3 | 6 |
| Nástroje | Playground | `playground` | Playground (SQL a RA) | stránka aplikace |  | 0 | 0 |
| Nástroje | Nastavení | `settings` | Nastavení | stránka aplikace |  | 0 | 0 |

Hotových stránek: 87, připravuje se: 0, stránky aplikace: 4, s chybou: 0; příkladů 349, cvičení 344.
