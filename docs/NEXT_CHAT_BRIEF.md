# Zadání pro další chat

**Stav (5. 12. 2026):** všechny fáze obsahu z `docs/CONTENT_PLAN.md` (1–8) jsou hotové. Žádná stránka není
ve stavu „připravuje se“. Předchozí zadání jsou v `docs/history/`.

Nejdřív přečti `CLAUDE.md`, `docs/STATUS.md` (kap. 3 Otevřené body) a podle tématu `docs/ARCHITECTURE.md`,
`docs/CONTENT.md` nebo `docs/OPERATIONS.md`.

## Možná pokračování (vyučující vybere; nic z toho nestavět bez schválení)

1. **Nasazení na NAS** přes Portainer (STATUS, bod 1 a 5): ověřit webovou verzi v Dockeru po všech fázích
   (editor rozmístění, kvízy, nové datasety `transactions` a `physical`, konzole dvou relací).
2. **Typ cvičení `fd`** s automatickou kontrolou (návrh v `docs/CONTENT_PLAN.md`, kap. 4, fáze 6): uzávěr X⁺,
   všechny klíče, nejvyšší normální forma; kontrola výpočtem v Pythonu, vysvětlení krok po kroku.
3. **Typ cvičení na uspořádatelnost rozvrhu**: student dostane rozvrh (r/w operace dvou až tří transakcí), určí
   konflikty, nakreslí precedenční graf (seznam hran) a rozhodne, zda je rozvrh uspořádatelný / legální / 2PL;
   kontrola výpočtem. Teď to suplují kvízy na stránkách `schedules` a `locking`.
4. **Okna tabulek u konzole dvou relací** (STATUS, bod 2): ukazovat kopii konzole, ne výukovou DB.
5. **Kontrola celé aplikace s vyučujícím**: projít stránky podle struktury zkoušky (`how-to-use`) a sebrat
   připomínky k obsahu.

## Postup
- Větší krok nejdřív navrhni a nech schválit.
- Po práci: `pytest` (před commitem), kontrola v prohlížeči (světlý i tmavý režim, > 1440 px, úzké okno),
  `docs/STATUS.md`, commit a push na `origin master`.
