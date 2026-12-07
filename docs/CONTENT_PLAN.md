# Plán obsahu podle prezentací (k 5. 12. 2026)

Soupis všech podkladů v `podklady_dokumenty/Přednášky všechny/`, co z nich aplikace pokrývá a v jakém
pořadí se doplní zbytek. Každá fáze = **jeden nový chat** (kontext jednoho chatu nestačí na víc než jednu
větší skupinu stránek). Zadání fází jsou v kap. 4; `docs/NEXT_CHAT_BRIEF.md` vždy ukazuje na tu příští.

## 1. Jak číst prezentace

Mnoho slidů je jen obrázek (diagramy E-R, tabulky rozvrhů, pravidla FZ). Text a obrázky slidů vytáhne:

```
python tools/extract_slides.py "Lecture 9"
```

Výstup je v `data/slides/<prezentace>/` (`slides.md` + `sNN-*.png`, mimo git). Obrázky si prohlédni nástrojem
Read, text slidů sám nestačí.

## 2. Soupis podkladů → stránky aplikace

Prezentace L3+4, Lab 3, Lab 4, L6, L7, L8 jsou **bajtově shodné** se soubory v `podklady_dokumenty/RA/`
a `podklady_dokumenty/SQL/`, ze kterých je obsah RA a SQL už hotový. `MidTermTest Example.pptx` má stejný
text jako `RA/MidTermTest.pptx`.

| prezentace | témata | stránky v aplikaci | stav |
|---|---|---|---|
| Lecture -1 Introduction | data × informace, DB/DBMS/DBS, vlastnosti DB technologie, přínosy, rozhraní SQL (DDL/DML/TCL/DCL), architektura DBMS, slovník dat | `what-is-dbs`, `dbs-architecture` | **hotovo (fáze 2)** |
| Lecture 2 Conceptual modelling | 3 úrovně pohledu, proč konceptuální model, OO návrh/UML, entita, atribut, IO, kardinalita 1:1/1:N/M:N, parcialita, notace, slabá entita (2 situace), atributy vztahu, rozklad M:N, rekurzivní vztah, ISA, XOR | `dbs-architecture` (úrovně), `er-model`, `er-cardinality`, `er-weak-isa` | `er-model` **hotovo (fáze 3)**, `er-cardinality`, `er-weak-isa` **hotovo (fáze 4)** |
| Lab 1 | Data Modeler, Student/Badge/Teacher, Person–Car, identifikační vztah, DUNA, knihovna, autopůjčovna | `er-model` (Student, notace), `er-cardinality` | **hotovo (fáze 3, 4)** |
| Lab 2 | Employee/Teacher (ISA), role Person–Teacher/Student, Zebra (smyčka), Shop (smyčka a IO), pacient–pokoj, videopůjčovna, T1 budova–místnost–nábytek, T2 rozvrh | `er-weak-isa`, `er-cardinality` | **hotovo (fáze 4)** |
| MidTermTest, slide 2–3 | E-R model ZOO, transformace Region–Place–Rabbit | `er-weak-isa`, `er-to-relational-advanced` | **hotovo (fáze 4, 5)** |
| MidTermTest, slide 4–5 | RA dotazy (e-shop) | `ra-practice` | hotovo |
| Lecture 3 and 4, Lab 3, Lab 4 | relační algebra | sekce Relační algebra | hotovo |
| Lecture 5 Transformation | CREATE/ALTER/DROP, IO, referenční akce, datové typy (→ sekce SQL, hotovo); postup transformace, silná entita, 1:1 (3 varianty parciality), 1:N (2), rekurzivní vztah, M:N (silná / slabá entita), slabá entita, ISA (varianty), migrace klíče, smyčky | `er-to-relational` (postup, zápis, silná entita, 1:1, 1:N, rekurze, M:N), `er-to-relational-advanced` (slabá entita, migrace klíče, ISA, víc vztahů, smyčky) | **hotovo (fáze 5)** |
| Lab 5 | zápis `R(…)`, `R[a] ⊆ S[b]`; Person, Driver–Car, Zoo, Cinema–Program, Badge–Name–Testing, Hotels, Bank | `er-to-relational` (Person, Driver–Car, Cinema–Program), `er-to-relational-advanced` (Zoo, Badge, Hotels, Bank) | **hotovo (fáze 5)**; slide 7 (ukázka Data Modeleru Osoba/Auto/Muž/Žena) vynechán |
| Lab 6 SQL I | 25 dotazů SQL nad databází hospital | `sql-hospital` (SQL › Procvičování) | **hotovo v tomto kroku** |
| L6, L7, L8 | SQL | sekce SQL | hotovo |
| Lab 7 | DDL z Data Modeleru, připojení k PostgreSQL, klienti, Mockaroo, záloha | odstavec v `er-to-relational` (praktické rady: rezervovaná slova, krátké názvy klíčů) | **hotovo (fáze 5)** |
| Lecture 9 Normalization | návrh schématu, kvalita, FZ, odvozování (Armstrong), uzávěr, klíč, 1NF–BCNF, 4NF | `functional-dependencies`, `closure-keys`, `normal-forms`, `decomposition`, `normalization-practice` | hotovo (fáze 6) |
| Lab 8 | 1NF–3NF na příkladech, Task 1 a 2 (klíče, uzávěr, 3NF) | totéž | hotovo (fáze 6) |
| Lecture 10 Transactions | požadavky, transakce, hranice, stavový diagram, ACID, žurnál, obnova, checkpoint, rozvrh, ztráta aktualizace, dirty read, úrovně izolace, zamykání, legální rozvrh, deadlock, 2PL, striktní 2PL | `acid`, `schedules`, `isolation-levels`, `locking`, `recovery` | hotovo (fáze 7) |
| Lecture 11 Physical view | úrovně pohledu, fyzická a logická struktura Oracle, 2/vícevrstvá architektura, heap, IOT, cluster, ROWID, B-strom, B*-strom, bitmapový index, zpracování SQL (parse/bind/execute/fetch), OLTP × DSS, optimalizace | skupina *Fyzická vrstva*: `physical-storage`, `index-btree`, `index-bitmap`, `query-processing` | hotovo (fáze 8) |
| BIE-DBS Cookbook | seznam přednášek a labů, struktura zkoušky, body | `how-to-use` (případně odstavec o zkoušce) | stačí odkaz |

Struktura zkoušky (Cookbook, slide 5–6) potvrzuje, že teorie se zkouší z: konceptuální modelování,
transformace, normální formy, klíče a uzávěr, transakce (diagram, ACID, izolace), fyzické uložení.

## 3. Rozhodnutí s vyučujícím (5. 12. 2026)

| rozhodnutí | |
|---|---|
| typ cvičení u témat bez SQL: **kvíz s vysvětlením** (jedna nebo více správných odpovědí, po odpovědi vysvětlení) | ano |
| FZ s automatickou kontrolou, E-R → CREATE TABLE s kontrolou struktury, řešené příklady po krocích | zatím ne |
| konceptuální E-R diagramy: **vlastní kreslení v notaci Data Modeleru** (jako na slidech), ne Mermaid ani statické obrázky | ano |
| formát diagramů v YAML (`diagrams:`, `{{er:id}}`), vzory schválené (fáze 3) | ano |
| datový model (ERD) v RA a SQL překreslit do stejné notace Data Modeleru, klikání zachovat | ano (fáze 3) |
| na stránce `er-model` srovnání notací: Data Modeler, vraní noha (IE), UML, Chen | ano (fáze 3) |
| každá fáze v novém chatu | ano |
| převod E-R → relace na **dvou** stránkách (`er-to-relational`, `er-to-relational-advanced`) | ano (fáze 5) |
| relační schéma: textový zápis podle testu (klíč podtržený, `*` u každého povinného atributu mimo klíč, složený klíč podtržený vcelku, malá písmena, přejmenování `id_nazevrelace`) **a** obrázek relačního modelu v notaci Data Modeleru | ano (fáze 5) |
| výklad k teorii dopsat (slidy jsou heslovité), vlastními slovy, s příklady na databázi Kino nebo hospital, kde to jde | ano |

## 4. Fáze

Společné pro všechny fáze:
- přečti `CLAUDE.md`, `docs/STATUS.md`, `docs/CONTENT.md` a tuto kapitolu;
- vytáhni slidy (`tools/extract_slides.py`) a **prohlédni obrázky**;
- výklad piš sám a srozumitelně: „V kostce“ (co, proč, kdy), teorie s vlastními příklady, boxy
  (pozor / zapamatuj si / tip), u každé stránky aspoň 3–5 otázek kvízu s vysvětlením odpovědi;
- **česká terminologie** jako v české literatuře (kardinalita, parcialita / povinnost členství, slabá entita,
  identifikační závislost, funkční závislost, uzávěr, klíč, nadklíč, rozvrh, uspořádatelnost, uváznutí…),
  anglický termín v závorce při prvním výskytu;
- věcné chyby ve slidech hlas vyučujícímu zvlášť (kap. 5), neopravuj je potichu;
- po fázi: `pytest`, kontrola v prohlížeči (světlý i tmavý režim, > 1440 px, úzké okno), `docs/STATUS.md`,
  commit, push, a v `docs/NEXT_CHAT_BRIEF.md` přepni na další fázi.

### Fáze 2 – kvíz a Úvod
1. **Nový typ cvičení `quiz`** (nejdřív krátce ukaž návrh formátu YAML a vzhled, nech schválit):
   - otázka, možnosti, správná jedna / více, vysvětlení (celkové i k jednotlivým možnostem), dvojjazyčně;
   - validace v loaderu, vykreslení na stránce tématu, ukládání pokroku jako u ostatních cvičení;
   - zahrnout do *Všechna cvičení* a *Smíšený test* (filtr podle sekce), testy v `tests/`;
   - texty UI do `i18n/cs.yaml` a `i18n/en.yaml`.
2. Stránky `what-is-dbs` (L-1, slide 3–7, 9) a `dbs-architecture` (L-1 slide 8, L2 slide 3–4, L11 slide 2, 5):
   data × informace, DB/DBMS/DBS, nezávislost dat, vlastnosti a přínosy, jazyky SQL s odkazy do sekce SQL,
   ANSI/SPARC (externí / konceptuální / interní úroveň, logická a fyzická nezávislost dat), slovník dat
   (→ stránka `catalog`), typičtí uživatelé, dvou- a vícevrstvá architektura.

### Fáze 3 – kreslení konceptuálního modelu a stránka E-R model
1. **Konceptuální diagram v notaci Data Modeleru** (nejdřív ukaž návrh formátu a 1–2 vykreslené vzory):
   - zápis v YAML na stránce: entity (atributy s příznaky `#` identifikátor, `*` povinný, `o` nepovinný,
     `U` unikátní), vztahy (název, kardinalita, parcialita na každé straně, identifikační), ISA / XOR oblouk;
   - kreslení v prohlížeči podle stávajícího ERD (`app/ui/erd.py`, `app/static/erd.js`, viz `docs/ARCHITECTURE.md`): plná / čárkovaná
     půlčára, vraní noha, příčka identifikačního vztahu, podtypy uvnitř nadtypu; rozmístění ruční v YAML
     (souřadnice), případně automaticky;
   - vlastnosti: světlý i tmavý režim, zvětšení, bez závislosti na DB.
2. Stránka `er-model` (L2 slide 2–12, 28; Lab 1 slide 9–10, 12): proč konceptuální model, entita × instance,
   atributy a jejich IO, vztah, zápis slovní i grafický, notace (Chen × binární / Data Modeler × UML),
   rozdíl konceptuální × relační schéma (žádné FK v konceptu).

### Fáze 4 – kardinalita, slabé entity, ISA
- `er-cardinality` (L2 slide 13–18, 21–24; Lab 1 slide 10, 14–15; Lab 2 slide 6–7, 8–11): 1:1, 1:N, M:N,
  parcialita, různé notace, „jak inicializovat DB s povinným členstvím na obou stranách“, atributy vztahu,
  rozklad M:N, rekurzivní vztah; zadání z labů jako řešené příklady s diagramem.
- `er-weak-isa` (L2 slide 19–20, 25–27; Lab 2 slide 2–5; MidTerm slide 2): slabá entita (obě situace),
  ISA × role (Person–Teacher/Student), XOR, smyčky (Zebra, Shop) a dodatečná IO, ZOO z MidTermu.

### Fáze 5 – převod E-R → relace (hotovo 5. 12. 2026)
- `er-to-relational` (L5 slide 10–26, Lab 5, MidTerm slide 3, Lab 7 slide 2): postup, zápis `R(…)` a
  `R[a] ⊆ S[b]`, každý případ (silná entita, 1:1 ×3, 1:N ×2, rekurzivní, M:N ×2, slabá entita, ISA – varianty
  a jejich výhody, migrace složeného klíče, smyčky) s diagramem před a relacemi + SQL po;
  příklady DDL **spustitelné** (SQL karty `CREATE TABLE`, výsledek v katalogu), odkazy na `create-table`,
  `constraints`, `foreign-keys`. Lab 5 Hotels a Bank jako řešené příklady. Pokud je stránka moc dlouhá,
  navrhni rozdělení na dvě.

### Fáze 6 – normalizace (hotovo 5. 12. 2026)
- `functional-dependencies`, `closure-keys`, `normal-forms`, `decomposition` (L9 celá, Lab 8):
  anomálie (vložení, aktualizace, smazání) na příkladu, FZ jako IO, triviální FZ, Armstrongova pravidla
  a odvozená pravidla, uzávěr množiny atributů X⁺ (algoritmus krok po kroku), klíč, nadklíč, hledání všech
  klíčů (Lab 8 Task 1 a 2 krok po kroku), 1NF–BCNF s příklady porušení a opravy, 4NF jen informativně,
  dekompozice bezztrátová a se zachováním závislostí, syntéza do 3NF.
  Kde to jde, ilustruj na SQL (tabulka s redundancí v Moje databáze, dotaz `GROUP BY … HAVING COUNT(DISTINCT)`
  ověří, zda FZ v datech platí).
- Navíc (schváleno): stránka `normalization-practice` (e-shop od jedné „excelové“ tabulky přes 1NF, 2NF a 3NF,
  u každého kroku proč, jak problém najít a jak tabulku rozdělit; migrace dat `INSERT … SELECT DISTINCT`,
  kontrola bezztrátovosti `EXCEPT`) a ukázková databáze `normalization` (12 tabulek s prefixem `nf_`).
- **Návrh na později (nestavět bez schválení):** nový typ cvičení `type: fd` s automatickou kontrolou – zadání
  `R(a,b,c,…)` a množina F, student zadá uzávěr X⁺, všechny klíče nebo nejvyšší normální formu; kontrola výpočtem
  (uzávěr, hledání klíčů a test NF jsou krátké funkce v Pythonu), vysvětlení krok po kroku jako na stránce
  `closure-keys`. Teď to suplují kvízy s vypočtenými odpověďmi.

### Fáze 7 – transakce (hotovo 5. 12. 2026)
- `acid`, `schedules`, `locking`, `recovery` (L10 celá) a návrh nové stránky `isolation-levels`
  (anomálie a úrovně izolace, L10 slide 13–16; nechat schválit): stavový diagram transakce, ACID,
  rozvrh, sériový / uspořádatelný rozvrh, konflikty, ztráta aktualizace, dirty read, neopakovatelné čtení,
  fantom, úrovně izolace (SQL standard × PostgreSQL × Oracle), zámky S/X, legální rozvrh, 2PL a striktní
  2PL, deadlock, žurnál, checkpoint, obnova (REDO/UNDO). Využij konzoli dvou relací ze stránek TCL
  (`steps`) pro ukázky anomálií.

### Fáze 8 – fyzická vrstva a závěr (hotovo 5. 12. 2026)
- **Nová skupina „Fyzická vrstva“** v Pokročilé DBS (navrhni položky a nech schválit), např.
  `physical-storage` (bloky, ROWID, heap, IOT, cluster), `index-btree` (B-strom, B*-strom, kdy pomáhá),
  `index-bitmap` (bitmapový index, B-strom × bitmap, OLTP × DSS), `query-processing` (parse / bind / execute /
  fetch, plán, `EXPLAIN` v SQLite a PostgreSQL, denormalizace, materializované pohledy). Navázat na `indexes`.
- Závěr: smíšený test i z teorie, `how-to-use` (struktura zkoušky podle Cookbooku), kontrola celé aplikace,
  `docs/STATUS.md`.

## 5. Nalezené nesrovnalosti v podkladech (hlásit vyučujícímu)

Souhrn pro autora slidů (s návrhy oprav a závažností) je v dokumentu
[Nesrovnalosti v prezentacích – Databázové systémy](https://claude.ai/artifact/48uZhPz5FZgw55JHapx3Zj).
Každá další fáze do něj nové nálezy doplní. V obsahu aplikace jsou všechny nálezy opravené.

**Úplný seznam** (tento i chyby z L6–L8, seřazený podle přednášek a cvičení) je v
`podklady/chyby_v_prezentacich.md` (jen lokálně, není v gitu). Nový nález zapsat tam i sem.

Lab 6 (SQL I):
- „patients who were at least on three visits“ má v řešení `having count(did) > 3`, tedy *více než tři*
  (vrátí jen ALLEN a SCOTT); správně `>= 3` (ALLEN, SCOTT, TURNER, JAMES, MILLER).
- „Names of doctors who already had patients“ vrací `d.*` (všechny sloupce), ne jména.
- „Names and addresses of patients with diagnose D3 or D4“ nemá řešení.
- `to_char(pdb, 'YYYY') < 1920` porovnává text s číslem; v PostgreSQL (DBS portál) skončí chybou.
- Poddotaz ve FROM bez aliasu (`… except (select pid, did from vis)))`) PostgreSQL před verzí 16 odmítne.
- Vysvětlení u „visited ALL doctors“ (slide 6–9) mluví o `p.name`, tabulkách `patient`, `doctor`, ale dotaz
  používá `pna`, `pat`, `doc`.
- Dotaz „Patients visited ALL doctor“ vrací na datech hospital **prázdný výsledek** (doktor Simon nemá
  pacienta). Není to chyba, ale je dobré to studentům říct (na stránce `sql-hospital` je to vysvětlené).

Lecture -1 (Introduction):
- Slide 5: „persistent => data are preserved from start transformation till end of transformation“ nepopisuje
  perzistenci. Perzistentní data přežijí program (proces), který je vytvořil; na stránce `what-is-dbs` je to
  napsané takto.
- Slide 3: „row data“ má být „raw data“.
- Slide 7: v příkladech jsou typografické apostrofy (`’Pavlicek’`), které SQL nepřijme, a v `GRANT … TO ’Pavlicek’`
  je jméno uživatele v apostrofech; v PostgreSQL je to identifikátor (`TO pavlicek`), apostrofy jsou chyba syntaxe.

Lecture 11:
- Slide 5 „Two and multilayer architecture“ ukazuje jen klienty a jeden server (dvouvrstvou architekturu);
  vícevrstvá (aplikační server) na obrázku není. Na stránce `dbs-architecture` je dopsaná.

Lecture 2 (Conceptual modelling):
- Slide 24: „the child ID must always be greater than the parent“ není vlastnost rekurzivního vztahu, jen možné
  doplňkové IO některé aplikace.
- Slide 25: u `id_title` chybí `#` (identifikátor), překlep „Dodumentary“, na snímku zůstala poznámka
  „NOTICE: UPDATE DIAGRAM JOSEF“.
- Slide 26: věta „ruled out by the session crossing symbol of the XOR function“ je nesrozumitelná (myšlen XOR oblouk
  přes vztahy).
- Slide 24 (rekurzivní vztah Zoo_animal): polovina čáry u mláděte je plná – každé zvíře musí mít matku v ZOO, první
  zvíře tedy nejde vložit. Obě poloviny mají být čárkované (fáze 4).

Lab 1:
- Slide 9: překlepy „UniverisityBadge“, „bageid“.
- Slide 15: vzorový model autopůjčovny má data (`date_out`, `start_date` …) i `mileage` typu `varchar(256)`.
- Slide 15 (fáze 4): Rent je určená jen vozidlem a zákazníkem (bez vlastního atributu v identifikátoru) – zákazník si
  stejné auto půjčí jen jednou, ač zadání říká „vozidlo se může půjčit mnohokrát“; Reservation obdobně (zákazník +
  typ). Vehicle je zbytečně identifikačně závislé na Vehicle_type; `date_back` a `mileage` jsou povinné, ač do vrácení
  nejsou známé. V aplikaci: Rent `# date_out`, Reservation `# start_date`.

Lab 2 (fáze 4):
- Slide 3: Teacher a Student nemají identifikátor a vztahy k Person nejsou identifikační.
- Slide 4: Zebra – vztahy matka a otec jako 1:1 (matka by měla jen jedno hříbě); mají být 1:N. U `id` chybí `#`.
- Slide 6 („Better solution“): Bed je identifikačně závislé i na Patient, polovina u Bed je plná a vraní noha u Bed –
  každé lůžko musí mít pacienta a pacient může mít víc lůžek. Správně Bed určené pokojem, Patient – Bed 1:1
  nepovinné. Překlep „diagonse“; `number of beds` je v lepším řešení odvoditelný.
- Slide 7: Copy má `* id_copy` bez `#`; „Rezervation“ nemá identifikátor ani identifikační vztahy; atribut
  zaměstnance se jmenuje „attribute“.
- Slide 8: „Buiding“; `department` má být podle zadání unikátní (U); `price`, `capacity` jako varchar; Furniture je
  identifikačně závislý na Room, ač `idnumber` je klíč.
- Slide 10–11: Teacher a Student bez atributů a identifikátoru.

MidTermTest (fáze 4):
- Slide 2, zadání: „elephant ID 1 name John, elephant ID 1 name Adam“ – dva sloni se stejným ID odporují „ID je
  jedinečné v rámci druhu“ (má být ID 2).
- Slide 2, řešení: 1. řešení určuje zvíře jménem a datem narození (zadání dává zvířeti ID), 2. řešení má `# animalid`
  bez identifikačního vztahu (ID by bylo jedinečné v celé ZOO). Zadání odpovídá jen 3. řešení (nickname) nebo slabá
  entita `# id` + Species (tak je to v aplikaci).

Lecture 5 (fáze 5) – obecně: relační zápis na slidech nemá `*` u povinných atributů, test ho ale vyžaduje (v aplikaci
doplněno všude).
- Slide 5: `FOREING KEY` (2×), chybí čárka za `CONSTRAINT PROGRAM_PK PRIMARY KEY (…)`.
- Slide 14: `emp_name` je v diagramu povinné (`*`), v SQL chybí `NOT NULL` i čárka; `type(40)` bez datového typu;
  název omezení `employee_ca_fk`; nadpis „Relational algebra“ místo „Relational notation“.
- Slide 15: relace se v zápisu jmenuje `employee_id`, v SQL `employee_car`; překlepy „displyed“, „tranformation“.
- Slide 16: `num_of_beds` je v diagramu nepovinné (`o`), v SQL `number_of_beds … NOT NULL` (jiný název i povinnost);
  v `ALTER TABLE … REFERENCES room(room_id));` je závorka navíc.
- Slide 18: `peson_manager_fk`, závorka navíc.
- Slide 19: `REFERENCES cinema (cin_id)`, `movie (mov_id)` – sloupce se jmenují `cinema_id`, `movie_id`; „sinema“,
  „loosing“.
- Slide 20: atribut `date` v diagramu × `show_date` v zápisu.
- Slide 21: `CREATE TABLE move`; sloupec `datum`, ale klíč `show_date`; `CONSTRAINT PRIMARY KEY show_pk (…)` je chybná
  syntaxe (správně `CONSTRAINT show_pk PRIMARY KEY (…)`).
- Slide 22: „builidng“; v SQL chybí čárka mezi `room_number integer` a `building_id`.
- Slide 23: „comertial“ / „commertia_space“, „aatributes“; `num_rooms` × `num_room`. V aplikaci je u varianty 1
  doplněný doporučený rozlišovací atribut `place_type`.
- Slide 24: atribut `date` v diagramu × `date_from` v zápisu.

Lab 5 (fáze 5):
- Slide 3: `Car[driver_id] ⊆ Driver[ID]` (velikost písmen); podle pravidla testu se přejmenovaný cizí klíč jmenuje
  `id_driver` (v aplikaci tak, s poznámkou).
- Slide 4: názvy relací `AnimalSpecies`, `AnimalInTheZoo` × diagram `Animals_in_the_zoo` (test chce malá písmena
  a názvy z diagramu); klíčové atributy `zoo_id` a `id` nejsou vedle sebe, takže složený klíč nejde podtrhnout vcelku.
- Slide 6: `Teacher.name` má typ `serial` (jméno jako automatické číslo), `myname: integer`, `score: varchar(256)`.
- Slide 9, 11: názvy relací velkým písmenem (`Hotels`, `Bank` …), test chce malá písmena.

MidTermTest (fáze 5):
- Slide 3: překlep „conisits_of“ v diagramu.

Lecture 9 (fáze 6):
- Slide 7: otázka „which decomposition is best“ (R_I–R_VII) nemá na slidech odpověď. V aplikaci rozbor: nejlepší je
  R_I (3NF, bezztrátová, zachovává FZ); R_II–R_IV ztrácí FZ, R_V je ve 3NF a FZ zachová, R_VI je ztrátová, R_VII není
  ve 3NF.
- Slide 10: nadpis „Armstrong's axioms“, ale vypsaná pravidla FD1–FD4 (triviální, tranzitivita, kompozice,
  dekompozice) jsou jiný úplný systém; klasické Armstrongovy axiomy jsou reflexivita, rozšíření (augmentation),
  tranzitivita. V aplikaci oba systémy s odvozením.
- Slide 18: příklad kina je označený jako tranzitivní závislost, ale jde o částečnou závislost na části klíče
  (porušení 2NF, ne 3NF); slide míchá 2NF a 3NF.
- Slide 19: definice BCNF „atributy primárního klíče musí být nezávislé“ je nepřesná (správně: levá strana každé
  netriviální FZ je nadklíč; slide 20 to má dobře); také 3NF „neklíčové atributy jsou navzájem nezávislé“ je volné.
- Překlepy: „leaded“ (slide 6), „Starotrašnická“ (slide 15), české „a“ v anglickém textu (slide 13), „essense“
  (slide 15, 17).

Lab 8 (fáze 6):
- Slide 2: `Address(zip, name)` – správně `(zip, city)`; překlep „volates“. Poznámka: PSČ → obec v ČR striktně
  neplatí (jedno PSČ může mít víc obcí), v aplikaci je to uvedené.
- Slide 3: „Keys Laboratories“ (překlep).
- Slide 4: „v R1 jen atribut e není klíčový“ – chyba: e je klíč (e → a, z a se odvodí zbytek), neklíčový je d.
  V seznamu FZ relace R1 je navíc d → b, ačkoli b v R1 není.
- Slide 5: „Calculate transitive closure for values FC+“ – nejasné zadání (míněn uzávěr množiny atributů, ne
  tranzitivní uzávěr F).

Lecture 10 (fáze 7):
- Slide 8: překlep „ABorted“ ve stavovém diagramu.
- Slide 14: nadpis rámečku „Chyba transakce“ je česky v anglické prezentaci.
- Slide 16: překlepy „uncommited“, „commited“.
- Slide 16: „inconsistent read“ – SQL standard a literatura používají „non-repeatable read“ (neopakovatelné čtení);
  v aplikaci jsou oba názvy.
- Slide 20: „organizable“ má být „serializable“ (uspořádatelný).
- Slide 20: „Precedent graph“ má být „precedence graph“ (precedenční graf).
- Slide 20: slide naznačuje, že stačí upravit T13 na dvoufázovou; ani T14 ale není dvoufázová a věta o 2PL platí,
  jen když jsou dvoufázové **všechny** transakce rozvrhu. V aplikaci rozebráno na stránce `locking`.

Lecture 11 (fáze 8):
- Slide 18: definice B-stromu řádu m je chybná: „listy a kořen mají aspoň ⌈m/2⌉ potomků“ (listy potomky nemají,
  kořen jich má aspoň 2, ⌈m/2⌉ platí pro ostatní vnitřní uzly). V aplikaci je definice opravená.
- Slide 18: indexy klíčů nesedí (k0 × k1) a podmínky pro podstromy jsou zkomolené.
- Slide 18: jazykové chyby: české „jek“, „ascending order according to the key u“.
- Slide 8 × slide 12: ROK_VYROBY je jednou datum (01.01.2005), jinde rok (2001–2004); v aplikaci je to rok.
- Slide 20: „access to a date“ má být „access to data“.
- Slide 21: poslední odrážka je zkomolená (nedává smysl).
