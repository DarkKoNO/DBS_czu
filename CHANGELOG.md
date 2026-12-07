# Seznam změn

Každá nová verze aplikace sem dostane krátký záznam (nejnovější nahoře). Číslo verze je i v *Nastavení → O aplikaci*.
English version: [CHANGELOG.en.md](CHANGELOG.en.md).

## 0.5.7 – 7. 12. 2026

- **Spuštění v prohlížeči přes GitHub Codespaces** bez instalace: odkaz v README vytvoří prostředí, nainstaluje
  balíčky i PostgreSQL a aplikaci sám spustí a otevře v nové kartě.

## 0.5.6 – 7. 12. 2026

- Okno příkazového řádku po startu česky i anglicky vysvětlí, že musí zůstat otevřené a jak se aplikace ukončí.

## 0.5.5 – 7. 12. 2026

- **Zavřením okna prohlížeče se aplikace ukončí** (asi do 15 sekund) a zavře se i černé okno příkazového řádku.
  Obnovení stránky ani přechod mezi stránkami to nespustí. Platí pro aplikaci na vlastním počítači s jedním
  uživatelem; vypnout jde v `config.toml` (`exit_on_browser_close = false`).

## 0.5.4 – 7. 12. 2026

- Hlídač, který po zavření aplikace zastaví PostgreSQL, už neotevírá vlastní prázdné okno.

## 0.5.3 – 7. 12. 2026

- **PostgreSQL se vždy zastaví** spolu s aplikací, i když zavřeš okno konzole nebo aplikaci ukončíš jinak. Dřív
  mohl zůstat běžet na pozadí.
- `config.toml` je tvoje vlastní nastavení: vznikne při prvním spuštění ze vzoru `config.example.toml` a aktualizace
  ho nemění. Chybné nastavení z verzí 0.3.0–0.5.1 se samo opraví. Kdo má některou z těchto verzí, spustí jednou
  `start.bat --update` (tyto verze samy aktualizace nehledají).

## 0.5.2 – 7. 12. 2026

- Opraveno: po spuštění se zase **otevře okno prohlížeče**, aplikace běží na adrese `http://localhost:8080`
  a při startu se znovu **kontrolují aktualizace**. Od verze 0.3.0 to omylem vypínal přibalený `config.toml`.

## 0.5.1 – 6. 12. 2026

- Vedle **Spustit** je tlačítko **Reset databáze** (vrátí tvou kopii na původní data); vysvětlení, že pracuješ ve
  vlastní kopii, se ukáže po najetí myší.
- U příkladů zmizelo tlačítko **Spustit znovu**: spouštělo jen původní příkaz nad neměnnými daty, takže nic nového
  neukázalo.

## 0.5.0 – 6. 12. 2026

- **Příklady platí pro PostgreSQL:** plány dotazů ukazují `EXPLAIN` PostgreSQL (zvýrazněný Index Scan), fyzická
  adresa řádku je `ctid`, systémový katalog se čte přes `information_schema` a `pg_indexes`.
- **Transakce jako v PostgreSQL:** v časové ose i v konzoli A/B příkaz opravdu **čeká na zámek** druhé relace a
  doběhne po jejím COMMIT. Nové ukázky: skutečné uváznutí, `SELECT … FOR UPDATE`, READ COMMITTED × REPEATABLE READ.
- **Červený rámeček na SQLite:** když aplikace běží na záložní SQLite, každý příklad nebo cvičení, které se tam
  chová jinak, upozorní, co přesně se liší.

## 0.4.0 – 6. 12. 2026

- **Více uživatelů:** v *Nastavení → Více uživatelů* může správce zapnout přihlašování. Kdo ho zapne, stane se
  administrátorem a jeho dosavadní pokrok a databáze mu zůstanou. Funguje na Windows i v Dockeru.
- Každý účet má login, **e-mail** a heslo; přihlásit se jde loginem i e-mailem. Každý student má svého učitele.
- Nová role **učitel**: v menu **Moji studenti** vidí své studenty a jejich pokrok a může je zakládat.
- **Bezpečnost:** v PostgreSQL běží SQL každého uživatele pod jeho vlastní rolí, cizí data ani výukovou databázi
  změnit nemůže.
- **Docker** běží jen s PostgreSQL (přímo v image) a jde v něm spustit i pro sebe (`docker compose up`).
  Záloha: `python -m app.backup`.

## 0.3.0 – 6. 12. 2026

- **Aplikace teď běží na PostgreSQL**, stejně jako výuka a zkouška. PostgreSQL je přibalený: při prvním spuštění
  se sám stáhne (asi 25 MB) a spouští se jen pro aplikaci, na tomto počítači. Nic se neinstaluje a vlastní
  instalaci PostgreSQL to neovlivní. Hlášky databáze jsou anglicky.
- Když se PostgreSQL nepodaří spustit (např. bez internetu při prvním startu), aplikace běží na SQLite a vždy
  napíše proč (kód chyby). V *Nastavení → Databáze* je stav a tlačítko **Zkusit znovu**.
- Nová verze PostgreSQL v budoucích aktualizacích převede tvoje data (Moje databáze, kopie příkladů) sama;
  původní data zůstanou v záloze.

## 0.2.0 – 6. 12. 2026

- **Vlastní kopie databáze pro každý příklad a cvičení:** co spustíš v editoru, zůstává i mezi spuštěními
  (druhý stejný INSERT skončí chybou klíče, COMMIT opravdu platí). Tlačítko **Obnovit data** vrátí původní data.
- **Zkontrolovat** u cvičení porovnává vždy nad původními daty.
- Konzole relací A/B pracuje v kopii příkladu; plovoucí okna tabulek ukazují tvoji kopii.
- Nastavení: přehled a smazání vlastních kopií; administrátor nastaví automatický úklid nepoužívaných kopií.
- Varování, když aplikace běží ze složky OneDrive.
- Nová stránka **O aplikaci** s autory, kontakty a tímto seznamem změn.

## 0.1.0 – 2.–5. 12. 2026 (první verze)

- Výklad, příklady a cvičení: konceptuální modelování, relační algebra, SQL (dotazy, změny dat, tabulky,
  transakce, oprávnění), normalizace, teorie transakcí a fyzická vrstva.
- Editor SQL a relační algebry, kontrola cvičení, převod mezi SQL a relační algebrou, datový model (ERD) a plovoucí
  okna tabulek.
- Procvičování (všechna cvičení, smíšený test), Playground, vyhledávání, oblíbené stránky.
- Lokální režim pro Windows (`start.bat`, aktualizace z GitHubu) i webový režim s účty (Docker, NAS).
- Databáze SQLite, volitelně PostgreSQL; čeština a angličtina; světlý i tmavý režim.
