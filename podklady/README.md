# Podklady pro SQL Trainer

Ze souborů v této složce se přebírá obsah. Nic tu neměň, slouží jen ke čtení.

| Soubor | Popis |
|---|---|
| `cinema_sample_db.sql` | Schéma a data ukázkové databáze (PostgreSQL). Stejný soubor leží i v nadřazené složce. |
| `chyby_v_prezentacich.md` | Chyby nalezené v původních slidech (v dokumentu už opravené). |
| `docx_generator/content.json` | **Celý obsah výukového dokumentu jako data**: seznam bloků v pořadí dokumentu. Výsledky dotazů jsou už spočítané v PostgreSQL. |
| `docx_generator/c01.py … c21.py` | Zdrojové skripty kapitol dokumentu: texty, SQL, pravidla zvýraznění, cvičení s řešeními. |
| `docx_generator/lib.py` | Pomocné funkce generátoru (spouštění SQL, zvýraznění `keep_drop`, `group_fill`, cvičení). |
| `docx_generator/render.js` | Převod `content.json` do .docx (docx-js). Vzhled tabulek, boxů a barev. |
| `docx_generator/build.py`, `make.sh` | Spuštění generátoru. Potřebuje PostgreSQL databázi `cinema` s českou ICU collation. |

## Struktura `content.json`

Pole bloků. Typy (`t`):

| `t` | Pole | Význam |
|---|---|---|
| `h1`, `h2`, `h3` | `text` | nadpisy (h1 = kapitola) |
| `p` | `text` | odstavec. Inline značky: `**tučně**`, `` `kód` ``, `~kurzíva~`, `[g]zvýraznění[/g]` (barvy g/r/y/b/o/p/t/gr) |
| `bullets` | `items`, `numbered` | seznam |
| `code` | `sql`, `title`, `plain` | SQL blok. `{{g|…}}` = barevně zvýrazněná část SQL, `plain` = chybová hláška |
| `table` | `cols`, `rows`, `caption`, `rowfill`, `cellfill`, `strike`, `note` | tabulka. `rowfill` = barva řádku (klíč barvy nebo null), `cellfill` = `"řádek,sloupec": barva`, `strike` = indexy přeškrtnutých řádků, NULL hodnoty = `null` |
| `side` | `tables` | několik tabulek vedle sebe (zdroj → výsledek) |
| `callout` | `kind`, `title`, `body` | box: remember / warning / oracle / tip / why / idea. `body` = odstavce nebo seznamy |
| `task` | `text` | zadání příkladu („Task:“) |
| `label` | `text` | popisek tabulky |
| `pagebreak` | – | konec stránky (ignorovat) |

Barvy: `g` zelená, `r` červená, `y` žlutá, `b` modrá, `o` oranžová, `p` fialová, `t` tyrkysová, `gr` šedá, `k` sytě žlutá.

Cvičení: v `content.json` je zadání jako odstavec `**Exercise X.Y.** …` a řešení v kapitole „Solutions to Exercises“ (code + table). Ve skriptech `c*.py` je to přehledněji: volání `exercises(číslo, název, [(zadání, sql, poznámka), …])`.
