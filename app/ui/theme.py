"""Global CSS and JavaScript (added once for all pages)."""
from nicegui import ui

CSS = r"""
:root { --head: #1F4E79; --accent: #2E75B6; --font-scale: 1; }
body { font-size: calc(15px * var(--font-scale)); }
/* explicit page background: a browser in the OS dark mode may paint a transparent page black (black text on
   black); the app's own light / dark setting decides, not the operating system */
html, body.body--light { background: #fff; color: #1d1d1d; color-scheme: light; }
body.body--dark { background: #121212; color: #e6e6e6; color-scheme: dark; }
html:has(body.body--dark) { background: #121212; }
.content-col { max-width: 1100px; width: 100%; margin: 0 auto; }
/* type scale: page title 2em > section 1.5em > heading in text 1.2em > card title 1.08em > text 1em */
.content-col h1 { font-size: 2em; font-weight: 650; margin: .3em 0 0; line-height: 1.2; letter-spacing: normal; color: var(--head); }
body.body--dark .content-col h1 { color: #cfe3f7; }
.page-subtitle { font-size: .82em; color: #7a8794; margin: .1em 0 .8em; }
/* Quasar sets big line-heights and letter-spacing on h1-h3; reset them */
.st-md h2 { font-size: 1.2em; font-weight: 650; margin: 1.3em 0 .4em; line-height: 1.3; letter-spacing: normal; }
.st-md h3 { font-size: 1.05em; font-weight: 650; margin: 1em 0 .3em; line-height: 1.3; letter-spacing: normal; }
.st-md p { margin: .45em 0; line-height: 1.55; }
.st-md ul, .st-md ol { margin: .4em 0 .6em 1.4em; line-height: 1.5; }
.st-md ul { list-style: disc; } .st-md ol { list-style: decimal; }
.st-md code, .tw-window code { background: rgba(127,127,127,.13); color: #7B2C00; padding: 0 .25em; border-radius: 3px;
  font-family: Consolas, 'Courier New', monospace; font-size: .93em; }
body.body--dark .st-md code { color: #f0a070; }
.st-md a { color: #1F4E79; text-decoration: underline; text-underline-offset: 2px; }
.st-md a:hover { color: #2e75b6; }
body.body--dark .st-md a { color: #7fb0ff; }
body.body--dark .st-md a:hover { color: #a9caff; }
.st-md pre { line-height: 1.2; overflow-x: auto; margin: .5em 0; padding: .5em .7em;
  background: rgba(127,127,127,.08); border-radius: 4px; }
.st-md pre code { background: none; padding: 0; display: block; font-size: .9em; }
.st-md table { border-collapse: collapse; margin: .6em 0; font-size: .93em; }
.st-md th { background: var(--head); color: #fff; text-align: left; padding: 4px 10px; font-weight: 600; }
.st-md td { border: 1px solid #A6A6A6; padding: 3px 10px; vertical-align: top; }
.section-title { font-size: 1.5em; font-weight: 650; margin: 1.8em 0 .5em; color: var(--head);
  border-bottom: 2px solid #d3e0ee; padding-bottom: .2em; display: flex; align-items: center; gap: .5em;
  line-height: 1.3; letter-spacing: normal; }
.section-count { font-size: .55em; font-weight: 700; background: #e4edf7; color: var(--head); border-radius: 10px;
  padding: .1em .65em; line-height: 1.5; }
.practice-summary { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: .35em 1.6em; margin-top: .6em; }
.ps-row { display: grid; grid-template-columns: minmax(0, 1fr) 90px 3.6em; align-items: center; gap: .6em; font-size: .9em; }
.ps-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ps-bar { height: 8px; background: #e4edf7; border-radius: 4px; overflow: hidden; }
.ps-bar > span { display: block; height: 100%; background: #548235; }
.ps-num { text-align: right; color: #6b7785; font-variant-numeric: tabular-nums; }
.practice-topic { color: inherit; text-decoration: none; }
.practice-topic:hover { text-decoration: underline; }
.test-score { font-size: 1.1em; font-weight: 600; margin: .8em 0 .2em; color: var(--head); }
.test-done { color: #548235; margin-left: .6em; }
body.body--dark .ps-bar { background: #23384f; }
body.body--dark .test-score { color: #9cc3ea; }
body.body--dark .text-purple-8 { color: #c9a6f0 !important; }
.section-info { font-size: .9em; color: #6b7785; margin: -.2em 0 .4em; }
body.body--dark .section-title { color: #9cc3ea; border-color: #34465c; }
body.body--dark .section-count { background: #23384f; color: #cfe3f7; }

/* SQL code */
pre.sql-code { background: #F5F5F5; border: 1px solid #D0D0D0; border-left: 5px solid var(--head);
  padding: .55em .9em; margin: .5em 0; font-family: Consolas, 'Courier New', monospace; font-size: .95em;
  white-space: pre-wrap; color: #000; border-radius: 3px; }
body.body--dark pre.sql-code { background: #1e1e1e; color: #ddd; border-color: #444; border-left-color: #5b9bd5; }
.sq-k { color: #0033B3; font-weight: bold; } .sq-s { color: #A31515; } .sq-c { color: #2E7D32; font-style: italic; }
.sq-n { color: #B85C00; } .sq-q { color: #6A1B9A; }
body.body--dark .sq-k { color: #79b8ff; } body.body--dark .sq-s { color: #f19c8c; } body.body--dark .sq-c { color: #8bc48a; }
pre.sql-error { background: #FDECEC; border: 1px solid #f3b6b6; border-left: 5px solid #C00000; color: #C00000;
  padding: .5em .9em; white-space: pre-wrap; font-family: Consolas, monospace; font-size: .93em; margin: .4em 0; }
body.body--dark pre.sql-error { background: #3a1d1d; color: #ff9a9a; border-color: #803030; }

/* colours (same as the study document) */
.hl-g { background: #D9EAD3 !important; } .hl-r { background: #F8D7DA !important; } .hl-y { background: #FFF2CC !important; }
.hl-b { background: #DDEBF7 !important; } .hl-o { background: #FCE4D6 !important; } .hl-p { background: #E8DDF3 !important; }
.hl-t { background: #CFEDEB !important; } .hl-gr { background: #E7E6E6 !important; } .hl-k { background: #FFE699 !important; }
.hl-mark { border-radius: 3px; padding: 0 2px; color: #000 !important; font-weight: 600; }
body.body--dark .hl-mark .sq-k { color: #0033B3; } body.body--dark .hl-mark .sq-s { color: #A31515; }
body.body--dark .hl-mark .sq-c { color: #2E7D32; } body.body--dark .hl-mark .sq-n { color: #B85C00; }
body.body--dark .hl-mark .sq-q { color: #6A1B9A; }
body.body--dark [class^="hl-"] td, body.body--dark td[class^="hl-"], body.body--dark td[class*=" hl-"],
body.body--dark tr[class^="hl-"] td { color: #111; }

/* result tables */
.rt-wrap { overflow-x: auto; max-width: 100%; }
table.rt { border-collapse: collapse; font-size: .92em; margin: .2em 0; }
table.rt th { background: var(--head); color: #fff; padding: 4px 10px; text-align: left; font-weight: 600; white-space: nowrap; }
table.rt td { border: 1px solid #A6A6A6; padding: 3px 10px; white-space: nowrap; }
table.rt tr.strike td { text-decoration: line-through; color: #9A9A9A !important; }
table.rt td.num { text-align: right; }
.null { color: #808080 !important; font-style: italic; }
.rt-caption { font-size: .88em; font-weight: 600; color: #555; margin-top: .4em; }
body.body--dark .rt-caption { color: #bbb; }
.rt-empty { font-style: italic; color: #7F7F7F; font-size: .9em; padding: .3em 0; }
.rt-legend { font-size: .85em; color: #555; margin-top: .25em; }
/* the legend wraps at the table width (at least 20em), it never makes the column wider */
.rt-legend { width: 0; min-width: max(100%, 20em); }
.rt-legend::before { content: "▮ "; color: #BF8F00; }
body.body--dark .rt-legend { color: #bbb; }
.rt-msg { font-size: .9em; color: #2E7D32; font-weight: 600; padding: .3em 0; }
.stored-badge { font-size: .8em; background: #E8DDF3; color: #4b2a75; padding: 1px 8px; border-radius: 9px; }

/* boxes */
.box { border-left: 5px solid; padding: .5em .9em; margin: .7em 0; border-radius: 3px; }
.box-title { font-weight: 700; font-size: .8em; letter-spacing: .06em; margin-bottom: .15em; }
.box .st-md p:first-child { margin-top: 0; } .box .st-md p:last-child { margin-bottom: 0; }
.box-remember { border-color: #2E75B6; background: #EAF2FB; } .box-remember .box-title { color: #2E75B6; }
.box-warning { border-color: #C00000; background: #FDECEC; } .box-warning .box-title { color: #C00000; }
.box-oracle { border-color: #7030A0; background: #F4EEFA; } .box-oracle .box-title { color: #7030A0; }
.box-tip { border-color: #548235; background: #EEF6E8; } .box-tip .box-title { color: #548235; }
.box-why { border-color: #BF8F00; background: #FFF8E1; } .box-why .box-title { color: #BF8F00; }
.box-idea { border-color: #1F4E79; background: #F2F2F2; } .box-idea .box-title { color: #1F4E79; }
.box-engine { border-color: #00838F; background: #E0F4F5; } .box-engine .box-title { color: #00838F; }
body.body--dark .box { background: #262a30; }
.tx-waited { font-size: .85em; color: #B26A00; margin-bottom: .15em; }
body.body--dark .tx-waited { color: #ffb74d; }
/* an example / exercise behaves differently on SQLite than on PostgreSQL (shown only on SQLite) */
.sqlite-diff { border: 2px solid #C62828; background: #FDECEC; border-radius: 6px; padding: .45em .8em; margin: .3em 0 .4em; }
.sqlite-diff-title { font-weight: 700; font-size: .8em; letter-spacing: .05em; color: #C62828; text-transform: uppercase;
  margin-bottom: .15em; }
.sqlite-diff .st-md p:first-child { margin-top: 0; } .sqlite-diff .st-md p:last-child { margin-bottom: 0; }
.sqlite-diff-why { font-size: .85em; color: #8E1B1B; margin-top: .3em; }
body.body--dark .sqlite-diff { background: #3a1f22; border-color: #ef5350; }
body.body--dark .sqlite-diff-title { color: #ff8a80; } body.body--dark .sqlite-diff-why { color: #ffb4ab; }
/* the example runs only on SQLite: on PostgreSQL the text says why (neutral) */
.engine-only { border-left: 4px solid #7E57C2; background: #F3EEFA; padding: .35em .8em; margin: .3em 0; border-radius: 3px;
  font-size: .92em; }
body.body--dark .engine-only { background: #2a2433; border-color: #b39ddb; }

/* overview: what / why / when */
.overview { border: 1px solid #c9d9ea; background: #F5F9FD; border-radius: 6px; padding: .6em 1em; margin: .6em 0 .4em; }
.ov-title { font-weight: 700; font-size: .8em; letter-spacing: .06em; color: var(--head); text-transform: uppercase; margin-bottom: .3em; }
.ov-grid { display: grid; grid-template-columns: max-content 1fr; gap: .25em 1em; align-items: baseline; }
.ov-label { font-weight: 600; color: var(--head); white-space: nowrap; }
.ov-text p { margin: 0 0 .2em; }
@media (max-width: 600px) { .ov-grid { grid-template-columns: 1fr; } }
body.body--dark .overview { background: #1f2630; border-color: #34465c; }
body.body--dark .ov-title, body.body--dark .ov-label { color: #9cc3ea; }

/* ERD dialog */
.erd-dialog { width: 92vw; max-width: 1300px !important; }

/* example and exercise cards (same structure, different accent colour) */
.st-card { --card-accent: #2E75B6; padding: .9em 1.2em 1em !important; margin: .9em 0; border-radius: 8px !important;
  border-left: 4px solid var(--card-accent) !important; }
.st-card-exercise { --card-accent: #5B7083; }
body.body--dark .st-card { background: #1d2127; }
.card-head { margin-bottom: .15em; }
.card-badge { display: inline-block; background: var(--card-accent); color: #fff; font-size: .74em; font-weight: 700;
  letter-spacing: .04em; text-transform: uppercase; padding: .2em .65em; border-radius: 4px; white-space: nowrap; }
.card-title { font-size: 1.08em; font-weight: 600; line-height: 1.35; }
.card-title code { font-size: .9em; }
.st-card .st-md p:first-child { margin-top: .2em; }

/* task line */
.task { display: flex; gap: .7em; align-items: baseline; padding: .15em 0; margin: .2em 0; }
.task-label { font-size: .72em; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: #7a8794;
  white-space: nowrap; }
.task-text { font-weight: 500; }
.solved-badge { color: #2E7D32; font-weight: 700; }

/* action buttons (buttons.st_button): one size, font and shape everywhere on the pages */
.st-btn.q-btn { min-height: 2rem; height: 2rem; padding: 0 .8rem; font-size: .875rem !important;
  font-weight: 500; letter-spacing: .01em; line-height: 1; border-radius: 6px; text-transform: none; }
/* outlined icons with a thin line (Material Symbols); the gap on its left = the gap between icon and text */
.st-btn.q-btn .q-icon { font-size: 1.2rem; font-variation-settings: 'FILL' 0, 'wght' 400, 'GRAD' 0, 'opsz' 20; }
.st-btn.q-btn .q-icon.on-left { margin-right: .6rem; }
.st-btn.q-btn:has(.q-icon.on-left) { padding-left: .6rem; }
.st-btn.q-btn--outline::before { border: 1.5px solid currentColor; }
.st-btn.q-btn--flat { padding: 0 .5rem; }
.st-btn.q-btn.disabled { opacity: .45 !important; }
/* dark mode: Quasar's .text-primary / .bg-primary are !important in an earlier layer, so the colour is changed
   through its variable on the button itself */
body.body--dark .st-btn.q-btn--outline, body.body--dark .st-btn.q-btn--flat { --q-primary: #9cc3ea; --q-negative: #ff8a80; }
body.body--dark .st-btn.q-btn--unelevated { --q-primary: #2E75B6; --q-positive: #2E7D32; }
/* a toggle whose panel is open (buttons.set_open): light blue, the colour of the table chips and the active menu item */
/* (Quasar sets the outline background to transparent !important in an earlier layer, which wins, so the fill
   is an inset shadow) */
.st-btn.q-btn.st-btn-on { box-shadow: inset 0 0 0 100px #DDEBF7 !important; }
body.body--dark .st-btn.q-btn.st-btn-on { box-shadow: inset 0 0 0 100px #23384f !important; }

/* quiz */
.quiz-kind { font-size: .72em; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: #7a8794; }
.quiz-question { font-weight: 500; }
.quiz-question p { margin: .2em 0; }
.quiz-instr { font-size: .85em; color: #7a8794; font-style: italic; }
.quiz-opt { padding: .3em .5em; border-radius: 6px; border: 1px solid transparent; }
.quiz-opt:hover { background: rgba(46, 117, 182, .06); }
.quiz-opt-text { cursor: pointer; display: block; padding-top: .1em; }
.quiz-why { font-size: .88em; color: #444; margin-top: .15em; }
.quiz-good { background: #E8F5E9; border-color: #81C784; }
.quiz-bad { background: #FDECEC; border-color: #E57373; }
.quiz-missed { background: #F3FAF3; border: 1px dashed #66BB6A; }
.quiz-wrong { color: #C00000; font-weight: 600; padding: .3em 0; }
body.body--dark .quiz-good { background: #1f3323; border-color: #3f7a45; }
body.body--dark .quiz-bad { background: #3a1d1d; border-color: #803030; }
body.body--dark .quiz-missed { background: #1b261c; border-color: #5a9a5f; }
body.body--dark .quiz-why { color: #ccc; }
body.body--dark .quiz-wrong { color: #ff9a9a; }
body.body--dark .quiz-opt:hover { background: rgba(156, 195, 234, .08); }

/* table chips */
.table-chip { display: inline-block; background: #DDEBF7; color: #1F4E79; border: 1px solid #9fc3e7; border-radius: 10px;
  padding: 0 .55em; font-family: Consolas, monospace; font-size: .92em; cursor: pointer; line-height: 1.45; }
.table-chip:hover { background: #c3dcf3; }
body.body--dark .table-chip { background: #23384f; color: #cfe3f7; border-color: #3c5f85; }

/* menu */
.menu-item { display: flex; align-items: center; gap: .4em; padding: .2em .6em .2em 1.4em; border-radius: 4px;
  color: inherit; text-decoration: none; font-size: .95em; }
.menu-item:hover { background: rgba(46,117,182,.10); }
.menu-item.active { background: rgba(46,117,182,.18); font-weight: 600; color: #1F4E79; }
body.body--dark .menu-item.active { color: #9cc3ea; }
.menu-item.coming { color: #9e9e9e; }
.coming-badge { font-size: .68em; border: 1px solid #bbb; border-radius: 8px; padding: 0 .4em; color: #999; white-space: nowrap; }
.menu-check { color: #2E7D32; font-weight: 700; margin-left: auto; }
.menu-error { color: #C00000; font-weight: 700; margin-left: auto; }
.mnav { font-size: .95em; }
.mnav-filter { width: 100%; box-sizing: border-box; margin: .2em 0 .5em; padding: .35em .6em; border: 1px solid #b8c7d6;
  border-radius: 6px; font: inherit; background: transparent; color: inherit; outline: none; }
.mnav-filter:focus { border-color: #2E75B6; box-shadow: 0 0 0 2px rgba(46,117,182,.18); }
.mnav-none { color: #888; font-size: .9em; padding: .3em .6em; }
.mnav summary { cursor: pointer; list-style: none; display: flex; align-items: center; gap: .35em; user-select: none;
  border-radius: 4px; }
.mnav summary::-webkit-details-marker { display: none; }
.mnav summary::before { content: "▸"; display: inline-block; width: .9em; transition: transform .15s; color: #7F98B5; }
.mnav details[open] > summary::before { transform: rotate(90deg); }
.mnav summary:hover { background: rgba(46,117,182,.08); }
.mnav-sec { margin: .15em 0; }
.mnav-sec > summary { font-weight: 700; font-size: 1.02em; padding: .35em .3em; color: #1F4E79;
  border-bottom: 1px solid rgba(31,78,121,.18); text-transform: none; }
body.body--dark .mnav-sec > summary { color: #9cc3ea; }
.mnav-grp { margin-left: .4em; }
.mnav-grp > summary { font-weight: 600; padding: .2em .3em; }
.mnav-grp > .menu-item { padding-left: 1.9em; }
.mnav-sec > .menu-item { padding-left: 1.95em; font-weight: 600; }   /* a group with one page */
.mnav-count { margin-left: auto; font-size: .72em; font-weight: 400; color: #999; }
.mnav .menu-item .mi-label { flex: 1 1 auto; }
/* favorites: the star appears on hover at the end of the row */
.mi-fav { margin-left: auto; padding: 0 .15em; color: #C9A400; visibility: hidden; cursor: pointer; font-size: 1.05em; line-height: 1; }
.menu-item .menu-check ~ .mi-fav, .menu-item .coming-badge ~ .mi-fav { margin-left: .2em; }
.menu-item:hover .mi-fav { visibility: visible; }
.mi-fav:hover, .h1-fav:hover { transform: scale(1.2); }
.mnav-fav { margin: 0 0 .4em; padding: .2em 0 .35em; border-bottom: 1px solid rgba(127,127,127,.25); }
.mnav-fav-title { font-weight: 700; font-size: .92em; color: #1F4E79; padding: .15em .3em; }
.mnav-fav-title .fav-star { color: #C9A400; }
body.body--dark .mnav-fav-title { color: #9cc3ea; }
.mnav-fav .menu-item { padding-left: 1.2em; }
.mnav-fav-empty { font-size: .8em; color: #999; padding: .1em .6em .2em 1.2em; }
.h1-fav { font-size: .6em; color: #C9A400; cursor: pointer; margin-left: .35em; vertical-align: middle;
  display: inline-block; transition: transform .1s; }

/* relational algebra */
.ra-toolbar { display: flex; flex-wrap: wrap; gap: .35em; margin: .1em 0 .2em; }
.ra-tb-group { display: inline-flex; border: 1px solid #c3d2e1; border-radius: 5px; overflow: hidden; }
.ra-tb { font-family: Consolas, "Cambria Math", monospace; font-size: .95em; min-width: 2.1em; padding: .12em .45em;
  border: 0; border-right: 1px solid #e1e8ef; background: #f6f8fb; color: inherit; cursor: pointer; line-height: 1.5; }
.ra-tb:last-child { border-right: 0; }
.ra-tb:hover { background: #d9e8f6; }
body.body--dark .ra-tb { background: #1f2a36; border-right-color: #34465a; }
body.body--dark .ra-tb-group { border-color: #3c5f85; }
body.body--dark .ra-tb:hover { background: #2b4a6b; }
.ra-op { color: #C55A11; font-weight: 700; }
.ra-set { color: #7030A0; font-weight: 700; }
.ra-logic { color: #2E75B6; font-weight: 600; }
.ra-var { color: #1F4E79; font-weight: 700; }
body.body--dark .ra-var { color: #9cc3ea; }
.ra-br { color: #8a8a8a; }
.ra-step-caption { font-family: Consolas, monospace; font-size: .85em; white-space: pre-wrap; }
.rel-row { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; margin: 6px 0 10px; }
.rel-tab { display: flex; flex-direction: column; align-items: flex-start; }
.rel-cap { font-family: Consolas, monospace; font-size: .85em; font-weight: 600; margin-bottom: 2px; }
.rel-tab table { border-collapse: collapse; font-family: Consolas, monospace; font-size: .85em; margin: 0; }
.rel-tab th, .rel-tab td { border: 1px solid #c8c8c8; padding: 1px 8px; text-align: left; }
.rel-tab th { background: #e8eef5; }
.body--dark .rel-tab th { background: #2b3a4a; }
.body--dark .rel-tab th, .body--dark .rel-tab td { border-color: #555; }
.rel-empty { color: #888; font-style: italic; }
.rel-op { font-family: Consolas, monospace; font-size: 1.3em; font-weight: 600; }
.ra-variant-label { font-size: .82em; font-weight: 600; color: #1F4E79; margin-top: 4px; }
.body--dark .ra-variant-label { color: #9cc3ea; }
.ra-steps > div { max-width: 100%; }

/* ERD */
/* relational schema in the notation of the course (app/content/relschema.py) and its picture (diagram.py) */
.relschema { font-size: 1.02em; line-height: 1.75; margin: 6px 0 10px; padding: 6px 14px; border-left: 3px solid #2e75b6;
  background: rgba(46,117,182,.06); border-radius: 0 6px 6px 0; width: fit-content; max-width: 100%; overflow-x: auto; }
.relschema .rs-rel { font-weight: 700; }
.relschema .rs-key { text-decoration: underline; text-underline-offset: 3px; }
.relschema .rs-star { color: #c62828; font-weight: 700; }
.relschema .rs-fkattr, .relschema .rs-fk { color: #1a4fd6; }
.relschema .rs-gap { height: 4px; }
.body--dark .relschema { background: rgba(127,176,255,.08); border-left-color: #7fb0ff; }
.body--dark .relschema .rs-fkattr, .body--dark .relschema .rs-fk { color: #8db8ff; }
.body--dark .relschema .rs-star { color: #ff8a80; }
.rs-fig { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 28px; margin: 6px 0 12px; }
.rs-fig .rs-pic { flex: 1 1 340px; min-width: 0; }
.rs-fig .relschema { flex: 0 1 auto; margin: 0; }
.rs-fig .erd-host svg { max-height: 420px; }
.rs-fig.rs-fig-stack { display: block; }
.rs-fig.rs-fig-stack .relschema { margin-bottom: 8px; }
.rs-fig.rs-fig-stack .erd-host svg { max-height: 560px; }
.erd-host { position: relative; width: 100%; }
.erd-host svg { display: block; width: 100%; height: auto; max-height: 520px; user-select: none; touch-action: none; }
.tw-body .erd-host svg, .erd-editor .erd-host svg { max-height: none; }
.erd-host .erd-t { cursor: grab; }
.erd-host .erd-t:active { cursor: grabbing; }
/* colours as the conceptual diagrams (app/static/cm.js): notation of SQL Developer Data Modeler */
.erd-host { --erd-fill: #9fdcfb; --erd-edge: #1a3fd6; --erd-title: #0a32c8; --erd-text: #111; --erd-type: #44617a;
  --erd-key: #2a3fd0; --erd-star: #d42a2a; --erd-line: #222; --erd-pk: rgba(255,255,255,.35);
  --erd-hot-fill: #FFE2B8; --erd-hot-edge: #C55A11; --erd-hot-line: #C00000; --erd-view: #c9d6e2; }
.body--dark .erd-host { --erd-fill: #1f3a52; --erd-edge: #7fb0ff; --erd-title: #a9caff; --erd-text: #e8e8e8; --erd-type: #9fb4c8;
  --erd-key: #8fb4ff; --erd-star: #ff7a7a; --erd-line: #d0d0d0; --erd-pk: rgba(255,255,255,.07);
  --erd-hot-fill: #5a3618; --erd-hot-edge: #ff9a4d; --erd-hot-line: #ff7a5a; --erd-view: #33414e; }
.erd-host .erd-box { fill: var(--erd-fill); stroke: var(--erd-edge); stroke-width: 1.2; }
.erd-host .erd-isview .erd-box { fill: var(--erd-view); stroke-dasharray: 5 3; }
.erd-host .erd-hot .erd-box { fill: var(--erd-hot-fill); stroke: var(--erd-hot-edge); stroke-width: 2.2; }
.erd-host .erd-tname { fill: var(--erd-title); font-size: 13px; }
.erd-host .erd-hot .erd-tname { fill: var(--erd-hot-edge); font-weight: 700; }
.erd-host .erd-open rect { fill: transparent; stroke: var(--erd-edge); stroke-width: .8; opacity: .6; }
.erd-host .erd-open text { fill: var(--erd-title); }
.erd-host .erd-open:hover rect { fill: rgba(127,176,255,.3); opacity: 1; }
.erd-host .erd-row { fill: transparent; }
.erd-host .erd-pkrow { fill: var(--erd-pk); }
.erd-host .erd-key { fill: var(--erd-key); font-weight: 700; }
.erd-host .erd-star { fill: var(--erd-star); }
.erd-host .erd-cn { fill: var(--erd-text); }
.erd-host .erd-ct { fill: var(--erd-type); }
.erd-host .erd-ln { fill: none; stroke: var(--erd-line); stroke-width: 1.3; }
.erd-host .erd-ln-hot { stroke: var(--erd-hot-line); stroke-width: 2; }
.erd-host .erd-dash { stroke-dasharray: 6 4; }
.erd-host .erd-col:hover > .erd-row { fill: rgba(46,117,182,.18); }
.erd-host .erd-name:hover text { text-decoration: underline; }
.erd-host .erd-edge:hover path { stroke-width: 2.4; }
.erd-hl { position: absolute; left: 4px; top: 2px; font-size: 11px; color: #C55A11; background: rgba(255,255,255,.85);
  padding: 0 6px; border-radius: 4px; z-index: 1; pointer-events: none; }
.erd-reset { position: absolute; right: 4px; top: 2px; border: 1px solid #9fc3e7; background: #fff; color: #1F4E79;
  border-radius: 4px; cursor: pointer; padding: 0 7px; font-size: 14px; line-height: 20px; z-index: 1; }
.body--dark .erd-hl { color: #ffb37a; background: rgba(30,30,30,.85); }
.body--dark .erd-reset { background: #1d1d1d; color: #a9caff; border-color: #4a6a8a; }

/* playground: schema panel + editors */
.sql2ra-note { font-size: .85em; background: rgba(46,117,182,.08); border-left: 3px solid #2E75B6; padding: 3px 8px;
  margin-bottom: 4px; border-radius: 3px; }
.card-layout { align-items: stretch !important; }
.card-main { flex: 1 1 auto; min-width: 0; }
.card-schema { width: 230px; flex: 0 0 230px; position: sticky; top: 64px; align-self: flex-start;
  max-height: calc(100vh - 90px); overflow: auto; }
@media (max-width: 700px) { .card-layout { flex-wrap: wrap !important; } .card-schema { width: 100%; flex-basis: 100%; position: static; max-height: 260px; } }
.pg-schema { width: 250px; flex: 0 0 250px; position: sticky; top: 64px; max-height: calc(100vh - 80px); overflow: auto; }
.pg-main { flex: 1 1 auto; min-width: 0; }
@media (max-width: 900px) { .pg-layout { flex-wrap: wrap !important; } .pg-schema { width: 100%; flex-basis: 100%; position: static; max-height: 260px; } }
.schema-panel { font-size: .86em; border: 1px solid rgba(127,127,127,.3); border-radius: 6px; padding: 4px 6px; }
.schema-panel .sp-hint { font-size: .85em; opacity: .7; margin-bottom: 4px; }
.schema-panel .sp-note { font-size: .85em; color: #9C5700; margin-bottom: 4px; }
.schema-panel summary { cursor: pointer; user-select: none; }
.schema-panel .sp-group > summary { font-weight: 700; color: #1F4E79; margin: 2px 0; }
.body--dark .schema-panel .sp-group > summary { color: #9cc3ea; }
.schema-panel .sp-table { margin-left: 6px; }
.schema-panel .sp-table > summary { display: flex; align-items: center; gap: 4px; padding: 1px 2px; border-radius: 4px; }
.schema-panel .sp-table > summary::before { content: '▸'; opacity: .6; width: .8em; }
.schema-panel .sp-table[open] > summary::before { content: '▾'; }
.schema-panel .sp-table > summary::-webkit-details-marker { display: none; }
.schema-panel .sp-table > summary { list-style: none; }
.schema-panel .sp-table > summary:hover { background: rgba(46,117,182,.12); }
.schema-panel .sp-tname { font-family: monospace; font-weight: 600; flex: 1 1 auto; }
.schema-panel .sp-count { font-size: .8em; opacity: .6; }
.schema-panel .sp-view { font-size: .75em; opacity: .7; font-style: italic; }
.schema-panel .sp-btn { border: none; background: transparent; cursor: pointer; padding: 0 3px; font-size: 1em;
  color: inherit; opacity: .65; border-radius: 3px; }
.schema-panel .sp-btn:hover { opacity: 1; background: rgba(46,117,182,.2); }
.schema-panel ul { list-style: none; margin: 0 0 3px 1.1em; padding: 0; }
.schema-panel .sp-col { display: flex; justify-content: space-between; gap: 6px; cursor: pointer; padding: 0 4px;
  border-radius: 3px; font-family: monospace; }
.schema-panel .sp-col:hover { background: rgba(46,117,182,.15); }
.schema-panel .sp-pk { text-decoration: underline; font-weight: 600; }
.schema-panel .sp-ctype { opacity: .6; font-size: .85em; white-space: nowrap; }

/* floating table windows */
.tw-layer { position: fixed; inset: 0; pointer-events: none; z-index: 3000; }
.tw-window { position: fixed; pointer-events: auto; min-width: 280px; max-width: 92vw; padding: 0 !important;
  box-shadow: 0 6px 24px rgba(0,0,0,.28) !important; border: 1px solid #8aa9c9; }
.tw-header { background: var(--head); color: #fff; cursor: move; padding: 2px 4px 2px 10px; user-select: none;
  flex-wrap: nowrap; border-radius: 4px 4px 0 0; }
.tw-body { padding: 6px 8px; overflow: auto; resize: both; max-height: 60vh; min-height: 60px; width: 520px; }
.tw-body-erd { max-height: calc(100vh - 90px); }
/* visible grip over the native resize corner of the body (the native one is hard to notice) */
.tw-window { overflow: visible; }
.tw-window.tw-min::after { display: none; }
.tw-window::after { content: ""; position: absolute; right: 2px; bottom: 2px; width: 14px; height: 14px;
  pointer-events: none; opacity: .75;
  background: linear-gradient(135deg, transparent 0 45%, var(--accent) 45% 52%, transparent 52% 64%,
                                       var(--accent) 64% 71%, transparent 71% 83%, var(--accent) 83% 90%, transparent 90%); }
.tw-meta { font-size: .8em; color: #666; }
.tw-colhead { font-weight: 600; } .tw-coltype { font-weight: 400; font-size: .78em; opacity: .85; }
/* transactions: sessions A (blue) and B (orange) */
.tx-badge { display:inline-block; min-width:1.6em; text-align:center; font-weight:700; border-radius:4px;
  padding:0 .35em; color:#fff; }
.tx-badge.tx-a { background:#2E75B6; } .tx-badge.tx-b { background:#C55A11; }
table.tx-timeline tr.tx-a td:first-child { border-left:4px solid #2E75B6; }
table.tx-timeline tr.tx-b td:first-child { border-left:4px solid #C55A11; }
table.tx-timeline { width:100%; }
table.tx-timeline > tbody > tr > td { vertical-align:top; white-space:normal; }
table.tx-timeline td.tx-cmd { min-width:18em; }
table.tx-timeline pre.tx-sql { margin:0; padding:.15em .4em; white-space:pre-wrap; font-size:.9em; }
.tx-value { font-family:monospace; font-weight:600; }
.tx-msg { color:#555; font-size:.9em; }
.tx-error { color:#b00020; font-family:monospace; font-size:.85em; }
.tx-locked { color:#C55A11; font-weight:600; }
.tx-console { display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:1rem; }
.tx-pane { border-top:4px solid #2E75B6; padding-top:.4rem; }
.tx-pane.tx-b { border-top-color:#C55A11; }
"""

JS = r"""
<script>
(function () {
  // floating windows: drag by the header, resize by the corner of the body; the final geometry is sent to
  // the server (tw_moved), which keeps it, so that a re-render does not move the window back
  let drag = null, active = null;
  function topZ() {
    let z = 3000;
    document.querySelectorAll('.tw-window').forEach(function (w) { z = Math.max(z, parseInt(w.style.zIndex) || 0); });
    return z;
  }
  document.addEventListener('pointerdown', function (e) {
    const win = e.target.closest('.tw-window');
    active = win;
    if (!win) return;
    if (parseInt(win.style.zIndex) < topZ()) win.style.zIndex = topZ() + 1;
    const head = e.target.closest('.tw-header');
    if (!head || e.target.closest('button')) return;
    const r = win.getBoundingClientRect();
    drag = { win: win, dx: e.clientX - r.left, dy: e.clientY - r.top };
    e.preventDefault();
  });
  document.addEventListener('pointermove', function (e) {
    if (!drag) return;
    const x = Math.max(0, Math.min(window.innerWidth - 80, e.clientX - drag.dx));
    const y = Math.max(0, Math.min(window.innerHeight - 30, e.clientY - drag.dy));
    drag.win.style.left = x + 'px'; drag.win.style.top = y + 'px';
  });
  document.addEventListener('pointerup', function () {
    const win = active;
    drag = null; active = null;
    if (!win || !win.isConnected) return;
    const body = win.querySelector('.tw-body');
    const visible = body && body.offsetParent !== null;
    const box = win.getBoundingClientRect();     // style.left may be a min() expression
    emitEvent('tw_moved', { id: win.id, x: Math.round(box.left), y: Math.round(box.top),
      z: parseInt(win.style.zIndex) || 0,
      w: visible ? Math.round(body.getBoundingClientRect().width) : 0,
      h: visible ? Math.round(body.getBoundingClientRect().height) : 0 });
  });
  window.sqlTrainerScale = function (s) { document.documentElement.style.setProperty('--font-scale', s); };

  // ---------------------------------------------------------------- menu: open state + filter
  const KEY = 'stMenuOpen';
  let filtering = false;
  function stored() { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { return {}; } }
  window.stNorm = function (t) { return (t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); };
  window.stMenuRestore = function () {
    const st = stored();
    document.querySelectorAll('.mnav details[data-key]').forEach(function (d) {
      const k = d.dataset.key;
      if (d.querySelector('.menu-item.active')) { d.open = true; return; }
      if (k in st) d.open = st[k];
    });
    // the current page in the menu tree (not its copy among the favorites) in the middle of the menu
    const a = document.querySelector('.mnav-tree .menu-item.active');
    if (!a) return;
    let sc = a.parentElement;
    while (sc && sc !== document.body &&
           !(sc.scrollHeight > sc.clientHeight && /auto|scroll/.test(getComputedStyle(sc).overflowY))) sc = sc.parentElement;
    if (sc && sc !== document.body) {
      const r = a.getBoundingClientRect(), s = sc.getBoundingClientRect();
      if (r.top < s.top + 40 || r.bottom > s.bottom - 40) sc.scrollTop += (r.top - s.top) - (s.height - r.height) / 2;
    }
  };
  // favorite pages: the star toggles the page everywhere (menu, favorites, heading) and is saved on the server
  window.stFav = function (ev, id) {
    if (ev) { ev.preventDefault(); ev.stopPropagation(); }
    const sel = '[data-fav="' + CSS.escape(id) + '"]';
    const box = document.querySelector('.mnav-fav');
    const on = !document.querySelector(sel + '.on');
    document.querySelectorAll(sel).forEach(function (s) {
      s.classList.toggle('on', on);
      s.textContent = on ? '★' : '☆';
      if (box) s.title = on ? box.dataset.remove : box.dataset.add;
    });
    if (box) {
      const list = box.querySelector('.mnav-fav-list');
      if (on) {
        const src = document.querySelector('.mnav-tree a.menu-item[data-id="' + CSS.escape(id) + '"]');
        if (src) {
          const c = src.cloneNode(true);
          c.classList.remove('active'); c.classList.add('fav-copy'); c.hidden = false;
          list.appendChild(c);
        }
      } else {
        list.querySelectorAll('a[data-id="' + CSS.escape(id) + '"]').forEach(function (x) { x.remove(); });
      }
      box.querySelector('.mnav-fav-empty').hidden = list.children.length > 0;
    }
    emitEvent('fav_toggle', { id: id, on: on });
  };
  document.addEventListener('toggle', function (e) {
    const d = e.target;
    if (filtering || !d.matches || !d.matches('.mnav details[data-key]')) return;
    const st = stored(); st[d.dataset.key] = d.open; localStorage.setItem(KEY, JSON.stringify(st));
  }, true);
  window.stMenuFilter = function (input) {
    const nav = input.closest('.mnav');
    const words = stNorm(input.value).split(/\s+/).filter(Boolean);
    filtering = words.length > 0;
    let any = false;
    nav.querySelectorAll('.menu-item').forEach(function (a) {
      const ok = words.every(function (w) { return a.dataset.s.indexOf(w) >= 0; });
      a.hidden = filtering && !ok;
      if (ok) any = true;
    });
    nav.querySelectorAll('details[data-key]').forEach(function (d) {
      if (filtering) {
        const visible = Array.from(d.querySelectorAll('.menu-item')).some(function (a) { return !a.hidden; });
        d.hidden = !visible;
        d.open = visible;
      } else {
        d.hidden = false;
      }
    });
    nav.querySelector('.mnav-none').hidden = !filtering || any;
    if (!filtering) stMenuRestore();
  };
  window.stMenuKey = function (e, input) {
    if (e.key === 'Escape') { input.value = ''; stMenuFilter(input); }
    if (e.key === 'Enter') {
      const first = Array.from(input.closest('.mnav').querySelectorAll('.menu-item')).find(function (a) { return !a.hidden; });
      if (first) window.location.href = first.getAttribute('href');
    }
  };

  // ---------------------------------------------------------------- RA editor: insert a symbol at the cursor
  // the editor the user worked in last (a click in the schema panel inserts there)
  let lastEditor = null;
  function rememberEditor(e) {
    const cm = e.target && e.target.closest && e.target.closest('.nicegui-codemirror');
    if (cm) lastEditor = cm;
  }
  ['focusin', 'pointerdown', 'keydown'].forEach(function (t) { document.addEventListener(t, rememberEditor, true); });
  // insert a table / column name into the editor where the cursor was last; with several editors on the
  // page and none used yet, there is no sensible target (returns false)
  window.stInsertName = function (table, column) {
    const visible = function (el) { return el && el.isConnected && el.offsetParent !== null; };
    const active = document.activeElement && document.activeElement.closest &&
      document.activeElement.closest('.nicegui-codemirror');
    let host = visible(active) ? active : (visible(lastEditor) ? lastEditor : null);
    // a click in the table list of an example / exercise card goes to the editor of that card
    const src = window.event && window.event.target;
    const card = src && src.closest && src.closest('.st-card');
    const own = card && card.querySelector('.nicegui-codemirror');
    if (visible(own)) host = own;
    if (!host) {
      const all = [...document.querySelectorAll('.nicegui-codemirror')].filter(visible);
      const pg = all.filter(function (el) { return el.closest('.pg-main'); });
      host = pg.length === 1 ? pg[0] : (all.length === 1 ? all[0] : null);
    }
    if (!host) return false;
    const ev = window.event;
    const text = column ? ((ev && ev.shiftKey) ? table + '.' + column : column) : table;
    raInsert(parseInt(host.id.replace(/\D/g, '')), text, -1);
    return true;
  };
  // data model: a click on a name inserts it; without an editor it shows the table instead
  window.stErdInsert = function (table, column) {
    if (!stInsertName(table, column)) emitEvent('table_click', table);
  };
  window.raInsert = function (id, text, caret) {
    const comp = getElement(id);
    const view = comp && comp.editor;
    if (!view) return;
    const sel = view.state.selection.main;
    const pos = sel.from + (caret === undefined || caret < 0 ? text.length : caret);
    view.dispatch({ changes: { from: sel.from, to: sel.to, insert: text }, selection: { anchor: pos } });
    view.focus();
  };
})();
</script>
"""


def install(author: bool = False) -> None:
    """author: local mode – conceptual diagrams offer copying the entity positions (cm.js)."""
    ui.add_css(CSS, shared=True)
    ui.add_head_html(JS, shared=True)
    # the data model (app/static/erd.js; served by main.py); the version makes the browser load a new file
    from .. import __version__
    ui.add_head_html(f'<script src="/static/erd.js?v={__version__}-{_js_stamp("erd.js")}" defer></script>', shared=True)
    # conceptual (E-R) diagrams in the content (app/static/cm.js)
    if author:
        ui.add_head_html('<script>window.stCmAuthor = true;</script>', shared=True)
    ui.add_head_html(f'<script src="/static/cm.js?v={__version__}-{_js_stamp("cm.js")}" defer></script>', shared=True)


def _js_stamp(name: str) -> str:
    from pathlib import Path
    try:
        return str(int((Path(__file__).resolve().parent.parent / "static" / name).stat().st_mtime))
    except OSError:
        return "0"
