# Chyby nalezené v původních prezentacích (L6–L8)

Seznam slouží pro informaci. Ve výukovém dokumentu `SQL_Lectures_6-8_Study_Material.docx` (a tedy i v obsahu aplikace) jsou tyto věci už opravené.

## Lecture 6 – SQL I
- Slide 3: uvádí „QML“, správný termín je **DQL** (Data Query Language).
- Slide 2: v seznamu standardů chybí 1989, 2016 a 2023, místo 2005 má být **2006**. Věta „Does not allow acronyms“ nedává smysl.
- Q6 používá `Customers` a `ID_number`, ale ve schématu je `Customer(customer_n, …)`.
- Q7, druhá varianta: chybí `=` v `M.year 1939` (syntaktická chyba). Podmínka `director = 'Frič'` nic nenajde, protože v datech je „Frič M.“.
- Q8: komentář je zapsaný jako `- -` (s mezerou), správně je `--`.

## Lecture 7 – SQL II
- „COUNT(*) adds NULL“ je nepřesné. COUNT(*) počítá řádky, žádné hodnoty NULL nesčítá.
- Q16: tvrzení, že výsledek je „implicitně řazený podle agregačního sloupce“, neplatí. GROUP BY pořadí negarantuje (PostgreSQL často používá hashování).
- Pořadí zpracování u Q17 je špatně. HAVING se vyhodnocuje před SELECT: FROM → WHERE → GROUP BY → HAVING → SELECT → DISTINCT → ORDER BY.
- Q20, Q21: `COUNT(name_m)` počítá představení, ne filmy (Performance obsahuje datum, film může běžet víckrát). Správně `COUNT(DISTINCT name_m)`.
- Q25: `C.customer_n`, ale Cinema tento sloupec nemá.
- Q26: `' not'` bez mezery na konci dá výsledek „notshown“.
- Q27: CASE bez ELSE, ceny mezi 10 a 100 dostanou NULL.
- Ekvivalent COALESCE přes CASE nemá `END`.
- Tvrzení, že LIKE je lepší používat místo `=`, je špatně: pro přesnou shodu `=`, LIKE se vzorem začínajícím `%` nevyužije index.
- `EXISTS(ℵ)` nevrací FALSE, ale **TRUE**: řádek (byť samé NULL) existuje.
- `UNIQUE (poddotaz)` a `UNION CORRESPONDING` PostgreSQL ani Oracle neimplementují.
- `> ALL` a `> MAX` se liší pro prázdnou množinu (ALL → TRUE, MAX → NULL) a pro NULL v poddotazu.
- Q38 nedělá to, co slibuje: vrátí kino, jen když se *všechna* představení v databázi konají v něm. Chybí skutečné dělení přes dvojité NOT EXISTS, přestože slide 33 „multiple negation“ zmiňuje.
- Množinové operace: „similar number of attributes“ → má být **stejný** počet. „UNION ALL doesn't order the result“: řazení negarantuje ani UNION.
- Chybí Q23 (číslování skáče Q22 → Q24).

## Lecture 8 – DML, DDL, DCL, TCL
- Schéma je jiné než v L6/L7 (Customer s `birthDate_n`, Loan, Program).
- `CREATE TABLE … (birthDate_n CHAR(10), count SMALLINT) AS SELECT` v PostgreSQL neprojde (u AS SELECT nelze uvádět typy). `Number` je typ z Oracle.
- Ve view je sloupec `c_ct`, který neexistuje. „verb[WITH CHECK OPTION]verb“ je pozůstatek z LaTeXu.
- Příklad s Brandem:
  - v RA je `S := R / Program[…]`, ale musí to být rozdíl `−`, ne dělení,
  - Movie nemá sloupec ACTOR,
  - příklad WITH používá schéma BOAT, které se v kurzu nikde nevyskytuje.
- Tabulka SHOW:
  - u `DATE date, NOT NULL` přebývá čárka,
  - FOREING je překlep (má být FOREIGN),
  - `Char_Varying` není platný typ.
- Text uvádí „4 possibilities of reaction“, ale vypsaných je 5.
- `CASCADE CONSTRAINTS` je syntaxe Oracle, PostgreSQL používá `CASCADE`.
