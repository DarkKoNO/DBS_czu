# Zadání pro další chat – SQL Trainer, krok 2

Pokračuj v projektu SQL Trainer v tomto adresáři. Nejdřív si přečti `CLAUDE.md` a `SPEC.md` celé, pak `git log`.
Krok 1 je hotový (commit 3f8f07c). Teď je potřeba zapracovat zpětnou vazbu (část A) a pak dodělat zbytek obsahu (část B).

## Část A – opravy po kroku 1 (udělej jako první a ukaž mi je)
1. **Číslování příkladů:** příklady neoznačuj jako „Úkol“, ale „Příklad 1, 2, 3…“ podle pořadí na stránce. Cvičení zůstávají cvičeními.
2. **Datový model stále po ruce:** plovoucí tlačítko „Zobrazit datový model“ vlevo nahoře, nebo celý řádek s ERD přilepený (sticky) nahoře. Student si má připomenout strukturu dat i ve chvíli, kdy je u příkladů dole na stránce.
3. **Žádné prázdné prvky:**
   - Tlačítko **Hint** u cvičení zobrazuj jen tehdy, když cvičení nápovědu má.
   - (Hotovo:) Boxy TIP/REMEMBER a markdownové texty byly v širokém okně neviditelné. Třída `md` kolidovala s vestavěnou třídou Quasaru pro zobrazení podle šířky obrazovky. Je přejmenovaná na `st-md`. U vlastních CSS tříd se proto vyhýbej názvům `xs`, `sm`, `md`, `lg`, `xl`, `row`, `column` a `hidden`. Při kontrole v prohlížeči zkoušej i šířku nad 1440 px.
   - Box, který nemá smysluplný obsah, tam vůbec nedávej.
   - Přidej test nebo validaci v loaderu: box, intro ani after nesmí mít po vykreslení prázdný text.
4. **Teorie na začátku každé stránky:** co to je, k čemu to je, proč to máme a kdy to použít. Úvodní příklady mohou být zakomponované do textu, nebo za ním následovat. Je to důležité hlavně u složitějších témat, ale patří to i k jednoduchým. Příklad pro DISTINCT: „DISTINCT se používá pro vypsání jedinečných hodnot. Může se dát na jeden sloupec nebo na více…“.
5. **Každé barevné zvýraznění tabulky musí mít vysvětlení**, tedy co je vyznačené a proč (titulek nebo text u tabulky). Příklad: u `SELECT director, year FROM movie;` na stránce SELECT and FROM musí být napsané, že barva označuje duplicitní řádky. Zvaž validaci: zvýraznění bez popisu = chyba v testu.

Po části A spusť `pytest`, aplikaci a projdi ji v prohlížeči. Pošli screenshoty stránek *SELECT and FROM* a *DISTINCT* a **počkej na moji zpětnou vazbu**.

## Část B – zbytek obsahu (po schválení A)
Postupně podle `SPEC.md` (kap. 6 a 14), po skupinách, a každou skupinu uzavři commitem:
- **DQL:** WHERE, BETWEEN/IN/LIKE/IS NULL, ORDER BY, agregace, GROUP BY/HAVING, spojení, poddotazy, množinové operace a další položky menu.
- **DML:** INSERT, UPDATE, DELETE (v sandboxu, kontrola přes check_query).
- **DDL:** CREATE/ALTER/DROP, integritní omezení.
- **TCL:** perzistentní session, dvě souběžné session a příklad c18.
- **DCL**, **Katalog**.
- **Procvičování:** všechna cvičení, smíšený test, tahák (cheat sheet), rozdíly dialektů.

## Pravidla
- Obsah jen v YAML; každý příklad a řešení musí projít v `tests/test_examples.py` a odpovídat `SQL_Lectures_6-8_Study_Material.docx`.
- Malé commity. Po každé skupině `pytest` + kontrola v prohlížeči.
- Věcné chyby v podkladech hlas zvlášť, neopravuj je potichu.
