# Obsah – jak psát a upravovat

Obsah webu je **jen v YAML** v `content/`. Python ani HTML se nepíše. Loader (`app/content/loader.py`) soubory
validuje a test `tests/test_content.py` vyžaduje nulový počet chyb. Každý příklad a řešení se spouští
v `tests/test_examples.py`. Původní popis formátu je v `SPEC.md`, kap. 7; tento dokument je aktuální přehled.

## 1. Postup: nová stránka

1. Najdi v `content/menu.yaml` položku (sekce → skupina → `topics`). Položka bez souboru se v menu ukazuje
   jako „připravuje se“.
2. Vytvoř `content/topics/<skupina>/<id>.yaml`. `id` musí odpovídat položce v menu. Vzor:
   `content/topics/dql/distinct.yaml` (SQL), `content/topics/ra-unary/ra-selection.yaml` (RA).
3. Spusť `python -m pytest tests/test_content.py tests/test_examples.py`.
4. Spusť aplikaci a stránku projdi v prohlížeči: světlý i tmavý režim, šířka nad 1440 px i úzké okno.
5. Pro přehled pokrytí spusť `python tools/content_report.py`.
6. Commit (malý, popisný, anglicky).

## 2. Stránka (`topics/<skupina>/<id>.yaml`)

| klíč | povinné | význam |
|---|---|---|
| `id`, `group` | ano | id stránky (jako v menu) a skupina |
| `title` | ano | `{en: …, cs: …}` |
| `tables` | – | tabulky, se kterými stránka pracuje (dokumentační; zvýraznění v diagramu se počítá z SQL karet) |
| `lecture` | – | odkaz na přednášku / slidy / studijní materiál (zobrazí se pod nadpisem) |
| `overview` | ano* | `what`, `why`, `when` – „V kostce“ (*nepovinné ve skupinách intro, start, practice) |
| `theory` | – | Markdown výklad |
| `more` | – | rozbalovací „Podrobněji“ |
| `boxes` | – | seznam boxů (viz níže) |
| `examples` | – | příklady |
| `after` | – | text za příklady (před cvičeními) |
| `exercises` | – | cvičení |
| `language` | – | `sql` (výchozí) nebo `ra` pro všechny příklady a cvičení stránky |
| `dataset` | – | `cinema` (výchozí) / `hospital` / `normalization` / `transactions` / `physical`: ukázková databáze stránky (diagram, panel tabulek) |
| `diagrams` | – | konceptuální (E-R) diagramy stránky `{id: …}`, do textu se vkládají řádkem `{{er:id}}` (kap. 4a) |
| `changelog` | – | `true` jen u stránky `about`: pod textem zobrazí `CHANGELOG.md` (cs) / `CHANGELOG.en.md` (en) z kořene repozitáře, od první verze dál |
| `show_erd`, `erd_expanded` | – | rozbalený datový model nahoře zobrazí jen stránka s `erd_expanded: true` (stránky o databázi). Jinak se diagram otevírá tlačítkem ERD u karet |

Všechny texty jsou dvojjazyčné `{en: …, cs: …}`. Texty Markdownu mohou obsahovat:
- `[[movie]]`: klikací název tabulky (otevře okno s daty);
- `{{g|text}}`: barevný text (g, r, y, b, o, p, t, gr, k), funguje i v SQL příkladu;
- `` ```sql ``, `` ```ra ``, `` ```rel `` bloky (`rel` = malé abstraktní relace vedle sebe);
- `` ```relschema `` blok: relační schéma zápisem z testu (kap. 4b);
- `<u>…</u>` pro podtržený klíč v krátkém textu (např. v možnosti kvízu).

**Boxy** (`boxes`): `{type: remember|warning|oracle|tip|idea|why|engine, title?: {…}, text: {…}, engine?: sqlite|postgres}`.
Box bez smysluplného obsahu do stránky nedávej (validace hlídá prázdný text).

## 3. Příklad (`examples[]`)

| klíč | význam |
|---|---|
| `id` | jedinečné id (např. `distinct-1`) |
| `task` | zadání (povinné) |
| `title`, `intro` | nadpis karty a úvodní text (bez nadpisů) |
| `sql` / `ra` | dotaz (SQL nebo relační algebra) |
| `source` | tabulka „před“: `{sql|ra, caption, highlight, legend}` |
| `result` | tabulka výsledku: `{caption, highlight, legend}` |
| `layout` | `stacked` (výchozí) nebo `side-by-side` |
| `after`, `boxes` | text a boxy za výsledkem |
| `engines` | např. `[postgres]`: jen pro daný engine. Pro SQLite pak musí mít `stored_result` nebo `sqlite.sql`, vždy `sqlite.diff` |
| `sqlite` | jak se příklad liší na SQLite (viz níže) |
| `stored_result` | uložený výsledek `{columns, rows, error?, message?}` pro engine, kde dotaz nejde |
| `expect_error` | příklad má skončit chybou (ukázka chybné syntaxe) |
| `show_result` | `false` = bez výsledku (např. DCL, které na webu nejde spustit) |
| `doc_check` | `false` = příklad není ve studijním dokumentu (test ho nesrovnává s dokumentem) |
| `steps` | scénář dvou relací (TCL): `[{session: A|B, sql, note?, expect_error?}]` |
| `variants` | RA: další zápisy téhož (`[{ra, note?}]`) |
| `show_steps` | RA: ukázat tabulky mezikroků `X := …` |
| `rows` | očekávaný počet řádků (kontrola) |

**Zvýraznění** (`highlight`), viz `app/highlight.py` a SPEC 7.3:
- `{rows: "<SQL podmínka>", color: green, else: removed}`: obarví řádky splňující podmínku, ostatní přeškrtne;
- `{groups: [sloupce], only_duplicates: true}`: skupiny se stejnými hodnotami mají stejnou barvu;
- `{cells: {column, where, color}}`: jednotlivé buňky;
- `{cells: {column, contains: "Index Scan", color}}`: buňky, jejichž text obsahuje řetězec (nebo některý ze
  seznamu); hodí se pro výstup `EXPLAIN`, kde SQL podmínka nad výsledkem nejde.

**Každá barva musí mít `legend`**, tedy vysvětlení, co je vyznačené a proč. Validace to vynucuje.

**Rozdíl na SQLite** (`sqlite:`, příklad i cvičení). Hlavní databáze je PostgreSQL: `sql`, `steps`, texty a
výsledky platí pro něj. Když se příklad na SQLite chová jinak, dostane blok `sqlite`:

```yaml
sqlite:
  diff: {cs: "SQLite nemá EXPLAIN (…), ukazuje EXPLAIN QUERY PLAN.", en: "…"}   # povinné, červený rámeček
  sql: EXPLAIN QUERY PLAN SELECT …        # příklad: SQL místo `sql` (výsledek bez zvýraznění, pokud chybí result)
  result: {highlight: […], legend: …}     # zvýraznění pro SQL na SQLite
  steps: […]                              # scénář: kroky na SQLite
  title / task / intro / after: {…}       # texty na SQLite
  solution / check_query / hint / note    # cvičení: řešení a texty na SQLite
```

- `diff` se ukáže v **červeném rámečku** jen při běhu na SQLite; na PostgreSQL ho nikdo nevidí.
- Má-li blok `sql`, `steps` nebo `solution`, příklad na SQLite běží s nimi (`doc_check` se pro SQLite vypne,
  `engines: [postgres]` přestane platit). Bez nich je to jen upozornění.
- Příklad `engines: [sqlite]` (jen SQLite, např. `WITHOUT ROWID`) má také `sqlite.diff`; na PostgreSQL se ukáže
  neutrální poznámka „jen SQLite“.
- Test (`test_engine_limited_items_describe_the_difference`) hlídá, že každý příklad / cvičení omezené na jeden
  engine má `sqlite.diff`.
- Box `type: engine` zůstává pro obecné poznámky o rozdílech mezi databázemi, které výsledek příkladu nemění.

**Scénáře** (`steps`) běží ve dvou skutečných relacích. Na PostgreSQL krok, který čeká na zámek, opravdu čeká;
časová osa u něj ukáže, po kterém kroku skončil (typicky po COMMIT druhé relace). Krok s `expect_error: true`
musí skončit chybou (např. `deadlock detected`).

## 4. Cvičení (`exercises[]`)

| klíč | význam |
|---|---|
| `id`, `task`, `solution` | povinné; `solution` je SQL nebo RA |
| `check` | `unordered` (výchozí) / `ordered` (záleží na pořadí řádků) |
| `hint`, `note` | nápověda (tlačítko se ukáže jen když existuje), poznámka po vyřešení |
| `check_query` | DML: dotaz, jehož výsledek se po provedení řešení porovná |
| `engines` | omezení na engine (pak `sqlite.diff` povinné) |
| `sqlite` | rozdíl na SQLite: `diff`, případně `solution`, `check_query`, `task`, `hint`, `note` pro SQLite |
| `doc_check` | jako u příkladu |
| `language` | `ra` pro cvičení v relační algebře |

Kontrola (`app/checker.py`) porovná počet sloupců a hodnoty. Názvy sloupců neporovnává (aliasy jsou na
studentovi), čísla porovnává normalizovaně (80 = 80.0).
V diagramu se při práci v editoru cvičení zvýrazní tabulky z `solution`. Je to záměrná drobná nápověda.

### Kvíz (`type: quiz`)

Pro teorii bez SQL. Je to cvičení jako ostatní (pokrok, *Všechna cvičení*, *Smíšený test*), jen se vybírají
možnosti. **Všechny texty musí být česky i anglicky** (`{cs: …, en: …}`), jinak loader hlásí chybu.

```yaml
exercises:
  - id: dbs-quiz-data-info
    type: quiz
    question: {cs: "Co je **informace**?", en: "What is **information**?"}
    options:                         # aspoň 2; pořadí se při zobrazení míchá
      - text: {cs: "„37,5“", en: "\"37.5\""}
        why: {cs: "Číslo bez souvislostí jsou jen data.", en: "…"}      # nepovinné, ale doporučené
      - text: {cs: "…", en: "…"}
        correct: true
        why: {cs: "…", en: "…"}
    explanation: {cs: "…", en: "…"}  # celkové vysvětlení (po správné odpovědi a u Řešení)
    multiple: true                   # nepovinné; výchozí = víc než jedna správná
    shuffle: false                   # nepovinné; nemíchat (např. možnosti „obě“ / „žádná“)
    hint: {cs: "…", en: "…"}         # nepovinné
```

| klíč | význam |
|---|---|
| `question`, `options` | povinné; možnost má `text`, `correct: true` u správných, `why` |
| `multiple` | zaškrtávátka „vyberte všechny správné“; `false` smí mít jen jednu správnou |
| `explanation`, `hint`, `shuffle` | nepovinné |

Chování: **Zkontrolovat** obarví jen vybrané možnosti a ukáže u nich `why`. Při úplně správné odpovědi se ukáže
`explanation` a cvičení je vyřešené. Při chybě **Zkusit znovu** nebo **Řešení** (všechny možnosti, všechna
`why` a `explanation`). Kvíz nemá `solution` a do `tests/test_examples.py` nepatří; validaci testuje
`tests/test_quiz.py`. Kód je v `app/ui/quiz_card.py`.

## 4a. Konceptuální diagram (`diagrams:`)

Diagram E-R se kreslí v prohlížeči (`app/static/cm.js`), nezávisí na databázi. Definuje se na stránce a do
**dvojjazyčného** textu (teorie, `after`, box, otázka kvízu…) se vloží samostatným řádkem `{{er:<id>}}`.
Vzor: `content/topics/modeling/er-model.yaml`.

```yaml
diagrams:
  cinema-program:
    notation: barker            # barker (Data Modeler, výchozí) | ie (vraní noha) | uml | chen
    caption: {cs: "Kino a program", en: "Cinema and program"}   # nepovinné
    entities:
      - name: Cinema            # text, nebo {cs: Kino, en: Cinema}
        at: [0, 0]              # levý horní roh v px; bez at = automaticky vpravo od ostatních
        attrs: ["# * c_name", "U * address", "o web"]
      - name: Movie
        at: [380, 0]
        attrs: ["# * m_name", "o year"]
      - name: Film              # ISA: podtypy uvnitř nadtypu (jen barker), bez at
        attrs: ["# * id_title"]
        subtypes:
          - {name: Cartoon, attrs: ["* animation_studio"]}
    relationships:
      - id: r1                  # nepovinné (výchozí r1, r2 …), potřeba pro arcs
        ends: [Cinema, Movie]
        card: "1:N"             # "1:1" | "1:N" | "N:1" | "M:N" – v uvozovkách (YAML čte 1:1 jako číslo)
        mandatory: [no, yes]    # povinné členství každé strany (plná / čárkovaná půlčára); výchozí [no, no]
        labels: [has, is_in]    # popisky u stran, nebo name: has_at_program (uprostřed)
        identifying: Movie      # slabá entita (příčka); musí být na straně N a mít mandatory: yes
      - {ends: [Movie, Movie], card: "1:N", name: is_sequel_of}   # rekurzivní vztah (smyčka; ne v chen)
    arcs:                       # XOR oblouk (jen barker): id vztahů se společnou entitou
      - [r2, r3]
```

Víc vztahů mezi stejnými entitami se kreslí souběžně (30 px od sebe, název nad každou čarou). Víc rekurzivních
vztahů jedné entity (Zebra: matka, otec) se kreslí jako smyčky v různých rozích: 1. vpravo dole, 2. vlevo nahoře,
3. vpravo nahoře, 4. vlevo dole. Popisek diagramu (`caption`) je prostý text, ne Markdown. Vzory se slabými entitami,
ISA, XOR a rekurzí: `content/topics/modeling/er-cardinality.yaml`, `er-weak-isa.yaml`.

Cvičení nemá `intro`; diagram ke cvičení dej do textu `after` stránky nad cvičení.

Atribut = příznaky a název: `#` identifikátor (vždy povinný), `*` povinný, `o` nepovinný, `U` unikátní.
Každý atribut musí mít `#`, `*` nebo `o`. Stejný model lze ukázat v několika notacích přes YAML kotvy
(`entities: &e …`, `entities: *e`). Souřadnice: v režimu local entity přetáhni a tlačítko ⧉ zkopíruje
`at` všech entit. Loader hlásí neznámé entity, špatné příznaky, `card` bez uvozovek, chybnou slabou entitu,
XOR bez společné entity a odkaz `{{er:…}}` na neexistující diagram.

## 4b. Relační schéma (`relschema`, `notation: relational`)

Zápis je stejný jako v testu předmětu: klíč podtržený (ve zdroji prefix `#`), každý další povinný atribut `*`,
cizí klíč jako inkluze, názvy malými písmeny, `UNIQUE` ani `CHECK` se nepíšou. Vzor:
`content/topics/modeling/er-to-relational.yaml`.

```relschema
person(#person_id, *person_name, address)
car(#car_id, *type, model, *person_id)
car[person_id] ⊆ person[person_id]
```

Klíčové atributy piš **vedle sebe** (složený klíč se podtrhává vcelku); cizí klíč musí odkazovat na **celý** klíč
druhé relace; místo `⊆` jde psát `<=`. Chyby hlásí loader.

Diagram se stejným schématem jako textem **a** obrázkem (tabulky v notaci Data Modeleru, `P`/`F`/`U`, `*`/`o`):

```yaml
diagrams:
  p11-car-rel:
    notation: relational
    caption: {cs: "…", en: "…"}          # nepovinné
    unique: [car.person_id]              # sloupce UNIQUE: značka U, vztah se nakreslí jako 1:1
    at: {person: [0, 0], car: [300, 0]}  # nepovinné; chybějící tabulky rozmístí Graphviz
    text: false                          # nepovinné: jen obrázek (výchozí text + obrázek vedle sebe)
    schema: |
      person(#person_id, *person_name, address)
      car(#car_id, *type, model, *person_id)
      car[person_id] ⊆ person[person_id]
```

Schéma s víc než 4 relacemi se kreslí pod textem, menší vedle něj. Tabulky jde přetáhnout (neukládá se).

## 5. Menu (`content/menu.yaml`)

Sekce → skupiny → položky `{id, title}`. Speciální stránky aplikace (`playground`, `settings`,
`all-exercises`, `mixed-test`) mají pevné adresy (`loader.SPECIAL_PAGES`). Test `test_menu_has_all_items_of_spec`
hlídá pořadí SQL stránek podle SPEC.

## 6. Ukázkové databáze

Nová ukázková databáze = nová složka `app/db/datasets/<název>/` (`dataset.yaml`, `sqlite.sql`, `postgres.sql`,
`data.sql`, volitelně `erd_layout.yaml`). Rozmístění tabulek v diagramu se nastaví v aplikaci:
*Nastavení → Rozmístění datového modelu*. Názvy tabulek musí být jedinečné napříč datasety.

## 7. Zdroje obsahu

| zdroj | kde | použití |
|---|---|---|
| studijní dokument SQL | `podklady_dokumenty/SQL/SQL_Lectures_6-8_Study_Material.docx` | výsledky příkladů musí odpovídat dokumentu; kopie dat pro testy je v `tests/fixtures/study_material.json` |
| přednášky SQL L6–L8 | `podklady_dokumenty/SQL/*.pptx` | zdroj SQL obsahu |
| relační algebra | `podklady_dokumenty/RA/` (Lecture 3 and 4, Lab 3, Lab 4, MidTermTest, `Relacni_algebra_vyklad_hospital_v2.0.docx`) | zdroj RA obsahu |
| všechny přednášky a laby | `podklady_dokumenty/Přednášky všechny/` | konceptuální modelování, normalizace, transakce, fyzická vrstva (sekce Základy DBS a Pokročilé DBS); Lab 6 = stránka `sql-hospital`. Text a obrázky slidů vytáhne `python tools/extract_slides.py "<část názvu>"` do `data/slides/`. Soupis a plán: `docs/CONTENT_PLAN.md` |
| podklady generátoru dokumentu | `podklady/` (jen lokálně, není v gitu) | `docx_generator/content.json`, skripty c01–c21, seznam chyb ve slidech |

Věcné chyby v podkladech se hlásí vyučujícímu zvlášť (`podklady/chyby_v_prezentacich.md`). Do obsahu se
neopravují potichu.
