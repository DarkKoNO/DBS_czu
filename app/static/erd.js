/* Data model (ERD) drawn in the browser.
 *
 * The server puts <div class="erd-host" data-model="{json}"> into the page (app/ui/erd.py); a
 * MutationObserver mounts every such element. Tables can be dragged; the lines are S-curves that leave
 * the foreign key row and enter the primary key row horizontally (a "C" when the tables are above each
 * other); the notation is that of SQL Developer Data Modeler (see edgeSvg), cardinalities come from the constraints.
 *
 * Highlighted (orange) are the tables of the editor the user works in: an exercise / example card carries
 * data-erd-tables="movie,copy"; an editor outside such a card (playground) highlights nothing.
 *
 * model: { key, mode: "view" | "edit", hl: [table], hlTitle, tables: [{name, view, cols: [{n, t, pk, fk}]}],
 *          fks: [{from, col, to, tcol, parentMin1, childMax1}], pos: {table: [x, y]}, custom: bool,
 *          resetTitle }
 * view mode: a click on a name inserts it into the editor (stErdInsert), the ▦ icon opens the table data,
 *            a moved table is sent to the server (event erd_pos) and kept for this user
 * edit mode: the administrator's layout editor (stErdGetPos / stErdAuto)
 * static mode: a relational schema of the content (notation: relational, app/content/diagram.py) – no database,
 *              tables can be moved, nothing is clicked, highlighted or saved; a column may have uq (UNIQUE, mark U)
 */
(function () {
  const G = { bw: 175, hh: 21, rh: 16, icon: 18 };
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const boxH = t => G.hh + G.rh * t.cols.length + 3;
  const byName = (m, n) => m.tables.find(t => t.name === n);

  // ------------------------------------------------------------------ highlight = tables of the active editor
  let active = [];
  function editorActivated(ev) {
    const cm = ev.target && ev.target.closest && ev.target.closest('.nicegui-codemirror');
    if (!cm) return;
    const card = cm.closest('[data-erd-tables]');
    const tables = card && card.dataset.erdTables ? card.dataset.erdTables.split(',').filter(Boolean) : [];
    if (tables.join() === active.join()) return;
    active = tables;
    document.querySelectorAll('.erd-host').forEach(h => {
      if (h._model && h._model.mode === 'view') { h._model.hl = active.slice(); render(h); }
    });
  }
  ['focusin', 'pointerdown'].forEach(t => document.addEventListener(t, editorActivated, true));
  // the ERD button of a card: highlight its tables
  window.stErdSetActive = function (tables) {
    active = (tables || []).slice();
    document.querySelectorAll('.erd-host').forEach(h => {
      if (h._model && h._model.mode === 'view') { h._model.hl = active.slice(); render(h); }
    });
  };

  // ------------------------------------------------------------------ automatic layout (Graphviz dot)
  let vizPromise = null;
  function loadViz() {
    if (!vizPromise) {
      vizPromise = new Promise((resolve, reject) => {
        if (window.Viz) return resolve();
        const s = document.createElement('script');
        s.src = '/static/vendor/viz-standalone.js';
        s.onload = resolve; s.onerror = reject;
        document.head.appendChild(s);
      }).then(() => Viz.instance());
    }
    return vizPromise;
  }
  // columns: tables without a foreign key on the right, every table left of the tables it references;
  // a column with more than maxPer tables is split into columns next to each other
  function columns(m, maxPer) {
    const memo = {}, names = m.tables.map(t => t.name);
    const depth = (n, seen) => {
      if (n in memo) return memo[n];
      seen = seen || {}; seen[n] = 1;
      const ds = m.fks.filter(e => e.from === n && e.to !== n && !seen[e.to] && names.includes(e.to)).map(e => 1 + depth(e.to, seen));
      return (memo[n] = Math.max(0, ...ds));
    };
    const maxD = Math.max(0, ...names.map(n => depth(n)));
    const refs = n => m.fks.filter(e => e.to === n || e.from === n).length;
    const cols = [], colOf = {};
    const near = n => Math.min(99, ...m.fks.filter(e => e.to === n && e.from in colOf).map(e => colOf[e.from]));
    for (let d = maxD; d >= 0; d--) {
      const group = names.filter(n => depth(n) === d).sort((a, b) => near(a) - near(b) || refs(b) - refs(a));
      for (let i = 0; i < group.length; i += maxPer) {
        const c = group.slice(i, i + maxPer);
        c.forEach(n => colOf[n] = cols.length);
        cols.push(c);
      }
    }
    return cols;
  }
  async function autoLayout(m) {
    const viz = await loadViz();
    const q = n => '"' + n.replace(/"/g, '') + '"';
    const L = ['digraph G {', 'graph [rankdir=LR, nodesep=0.3, ranksep=0.9];', 'node [shape=box, fixedsize=true, label=""];'];
    for (const t of m.tables) L.push(`${q(t.name)} [width=${(G.bw / 72).toFixed(3)}, height=${(boxH(t) / 72).toFixed(3)}];`);
    const cols = columns(m, 3);
    cols.forEach(c => L.push(`{ rank=same; ${c.map(q).join('; ')}; }`));
    for (let i = 0; i + 1 < cols.length; i++) L.push(`${q(cols[i][0])} -> ${q(cols[i + 1][0])} [style=invis, weight=0];`);
    for (const e of m.fks) if (byName(m, e.to) && e.to !== e.from) L.push(`${q(e.from)} -> ${q(e.to)};`);
    L.push('}');
    const json = viz.renderJSON(L.join('\n'));
    const H = parseFloat(json.bb.split(',')[3]);
    const pos = {};
    for (const o of json.objects || []) {
      const t = byName(m, o.name);
      if (!o.pos || !t) continue;
      const [x, y] = o.pos.split(',').map(Number);
      pos[o.name] = [Math.round(x - G.bw / 2), Math.round(H - y - boxH(t) / 2)];
    }
    return normalize(pos);
  }
  function normalize(pos) {
    const v = Object.values(pos);
    if (!v.length) return pos;
    const x0 = Math.min(...v.map(p => p[0])), y0 = Math.min(...v.map(p => p[1]));
    const out = {};
    for (const [k, p] of Object.entries(pos)) out[k] = [Math.round(p[0] - x0), Math.round(p[1] - y0)];
    return out;
  }
  // tables without a position (e.g. created by the student): a row below the others
  function placeMissing(m, pos) {
    const missing = m.tables.filter(t => !pos[t.name]);
    if (!missing.length) return pos;
    const placed = m.tables.filter(t => pos[t.name]);
    const x0 = placed.length ? Math.min(...placed.map(t => pos[t.name][0])) : 0;
    let y = placed.length ? Math.max(...placed.map(t => pos[t.name][1] + boxH(t))) + 40 : 0;
    let x = x0, rowH = 0;
    for (const t of missing) {
      if (x - x0 > 4 * (G.bw + 40)) { x = x0; y += rowH + 30; rowH = 0; }
      pos[t.name] = [x, y];
      x += G.bw + 40; rowH = Math.max(rowH, boxH(t));
    }
    return pos;
  }

  // ------------------------------------------------------------------ drawing
  // Notation of SQL Developer Data Modeler (as the conceptual diagrams, app/static/cm.js): the half of the line
  // next to a table is solid when its rows must take part (FK NOT NULL on the child side), dashed when they
  // may not (the parent side: SQL cannot require a parent to have children); a crow's foot at the "many"
  // (FK) end, a bar across the line when the FK is part of the primary key (identifying relationship).
  const mid = (p, q) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
  const P = p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`;
  function edgeSvg(m, pos, e) {
    const ct = byName(m, e.from), pt = byName(m, e.to);
    if (!ct || !pt || !pos[e.from] || !pos[e.to]) return '';
    const ci = Math.max(0, ct.cols.findIndex(c => c.n === e.col)), pi = Math.max(0, pt.cols.findIndex(c => c.n === e.tcol));
    const [cx, cy] = pos[e.from], [px, py] = pos[e.to];
    const y1 = cy + G.hh + G.rh * ci + G.rh / 2, y2 = py + G.hh + G.rh * pi + G.rh / 2;
    const hot = m.hl.includes(e.from) && m.hl.includes(e.to);
    let x1, x2, s1, A, C1, C2, B;
    if (e.from === e.to || Math.abs(px - cx) < G.bw * 0.6) {
      // above each other (or a reference to itself): a "C" on the right side
      x1 = cx + G.bw; x2 = px + G.bw; s1 = 1;
      const d = Math.max(x1, x2) + 30 + Math.min(60, Math.abs(y2 - y1) / 4);
      A = [x1 + 18, y1]; C1 = [d, y1]; C2 = [d, y2]; B = [x2 + 18, y2];
    } else {
      const right = px > cx;
      x1 = right ? cx + G.bw : cx; x2 = right ? px : px + G.bw; s1 = right ? 1 : -1;
      const d = Math.max(40, Math.abs(x2 - x1) / 2), a = 18;
      A = [x1 + s1 * a, y1]; C1 = [x1 + s1 * (a + d), y1]; C2 = [x2 - s1 * (a + d), y2]; B = [x2 - s1 * a, y2];
    }
    // split the curve in the middle (de Casteljau): the child half and the parent half
    const m01 = mid(A, C1), m12 = mid(C1, C2), m23 = mid(C2, B), m012 = mid(m01, m12), m123 = mid(m12, m23), M = mid(m012, m123);
    const half1 = `M${x1},${y1} L${P(A)} C${P(m01)} ${P(m012)} ${P(M)}`;
    const half2 = `M${P(M)} C${P(m123)} ${P(m23)} ${P(B)} L${x2},${y2}`;
    const seg = (x, y, k, u1, v1, u2, v2) => `M${x + k * u1},${y + v1} L${x + k * u2},${y + v2}`;
    let mk = e.childMax1 ? '' : seg(x1, y1, s1, 0, -6, 12, 0) + seg(x1, y1, s1, 0, 6, 12, 0);
    if (e.ident) mk += seg(x1, y1, s1, 14, -7, 14, 7);
    const cls = 'erd-ln' + (hot ? ' erd-ln-hot' : '');
    return `<g class="erd-edge"><title>${esc(e.from + '.' + e.col + ' → ' + e.to + '.' + e.tcol)}</title>` +
      `<path class="${cls}${e.parentMin1 ? '' : ' erd-dash'}" d="${half1}"/>` +
      `<path class="${cls} erd-dash" d="${half2}"/>` +
      (mk ? `<path class="${cls}" d="${mk}"/>` : '') + '</g>';
  }
  let ctx2d = null;
  const textW = (s, px) => {
    if (!ctx2d) ctx2d = document.createElement('canvas').getContext('2d');
    ctx2d.font = `${px}px "Segoe UI", Arial, sans-serif`;
    return ctx2d.measureText(String(s)).width;
  };
  function tableSvg(m, t, x, y) {
    const hot = m.hl.includes(t.name), edit = m.mode !== 'view';        // edit, static: no ▦ icon
    const nameW = G.bw - (edit ? 0 : G.icon);
    let s = `<g class="erd-t${hot ? ' erd-hot' : ''}${t.view ? ' erd-isview' : ''}" data-t="${esc(t.name)}" transform="translate(${x},${y})">`;
    s += `<rect class="erd-box" width="${G.bw}" height="${boxH(t)}" rx="9"/>`;
    s += `<g class="erd-name"><title>${esc(t.name)}</title><rect width="${nameW}" height="${G.hh}" fill="transparent"/>` +
         `<text class="erd-tname" x="${edit ? G.bw / 2 : (G.bw - G.icon) / 2 + 4}" y="15" text-anchor="middle">${esc(t.name)}${t.view ? ' (view)' : ''}</text></g>`;
    if (!edit) {
      s += `<g class="erd-open"><title>▦ ${esc(t.name)}</title><rect x="${G.bw - G.icon - 2}" y="2" width="${G.icon}" height="${G.hh - 4}" rx="3"/>` +
           `<text x="${G.bw - G.icon / 2 - 2}" y="15" font-size="11" text-anchor="middle">▦</text></g>`;
    }
    t.cols.forEach((c, i) => {
      const yy = G.hh + G.rh * i;
      const tip = `${t.name}.${c.n}` + (c.t ? `: ${c.t}` : '') + (c.fk ? ` → ${c.fk[0]}` : '') + (c.nn ? ' NOT NULL' : '') + (c.uq ? ' UNIQUE' : '');
      const key = (c.pk ? 'P' : '') + (c.fk ? 'F' : '') + (c.uq && !c.pk ? 'U' : '');
      // the type shrinks (or is cut) when it does not fit next to the name
      const room = G.bw - 30 - 7 - textW(c.n, 11) - 6;
      let ty = c.t, tpx = 10;
      if (textW(ty, tpx) > room) tpx = 9;
      while (ty.length > 3 && textW(ty, tpx) > room) ty = ty.slice(0, -2) + '…';
      if (textW(ty, tpx) > room) ty = '';
      s += `<g class="erd-col" data-c="${esc(c.n)}"><title>${esc(tip)}</title>` +
           `<rect class="erd-row${c.pk ? ' erd-pkrow' : ''}" x="2" y="${yy}" width="${G.bw - 4}" height="${G.rh}"/>` +
           `<text class="erd-key" x="${key.length > 1 ? 4 : 7}" y="${yy + 12}" font-size="9">${key}</text>` +
           `<text class="erd-star" x="19" y="${yy + 12}" font-size="11">${c.nn ? '*' : 'o'}</text>` +
           `<text class="erd-cn" x="30" y="${yy + 12}" font-size="11"${c.pk ? ' font-weight="700"' : ''}>${esc(c.n)}</text>` +
           `<text class="erd-ct" x="${G.bw - 7}" y="${yy + 12}" text-anchor="end" font-size="${tpx}">${esc(ty)}</text></g>`;
    });
    return s + '</g>';
  }
  function viewBox(m, pos) {
    const ts = m.tables.filter(t => pos[t.name]);
    if (!ts.length) return [0, 0, 200, 60];
    const x0 = Math.min(...ts.map(t => pos[t.name][0])) - 30, y0 = Math.min(...ts.map(t => pos[t.name][1])) - 8;
    const x1 = Math.max(...ts.map(t => pos[t.name][0])) + G.bw + 60, y1 = Math.max(...ts.map(t => pos[t.name][1] + boxH(t))) + 8;
    return [x0, y0, x1 - x0, y1 - y0];
  }

  function render(host) {
    const m = host._model, pos = host._pos;
    const vb = viewBox(m, pos);
    const reset = (m.mode !== 'edit' && host._custom)
      ? `<button type="button" class="erd-reset" title="${esc(m.resetTitle || 'Reset')}">↺</button>` : '';
    // fills the width, but a small diagram is not blown up more than 1.4×
    const caption = (m.hl.length && m.hlTitle)
      ? `<div class="erd-hl">${esc(m.hlTitle.replace('{tables}', m.hl.join(', ')))}</div>` : '';
    host.innerHTML = caption + reset + `<svg viewBox="${vb.join(' ')}" style="max-width:${Math.round(vb[2] * 1.4)}px" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, Arial, sans-serif" font-size="11">` +
      `<g class="erd-edges"></g>${m.tables.filter(t => pos[t.name]).map(t => tableSvg(m, t, ...pos[t.name])).join('')}</svg>`;
    const svg = host.querySelector('svg'), edges = svg.querySelector('.erd-edges');
    const drawEdges = () => { edges.innerHTML = m.fks.map(e => edgeSvg(m, pos, e)).join(''); };
    drawEdges();
    const rb = host.querySelector('.erd-reset');
    if (rb) rb.addEventListener('click', ev => {
      ev.preventDefault();
      host._pos = placeMissing(m, Object.assign({}, m.defaults || {}));
      host._custom = false;
      emitEvent('erd_pos', { key: m.key, pos: null });
      render(host);
    });
    // drag (any part of a table); a press without moving is a click
    svg.addEventListener('mousedown', ev => ev.preventDefault());     // keep the focus in the SQL editor
    svg.querySelectorAll('.erd-t').forEach(g => {
      let d = null;
      g.addEventListener('pointerdown', ev => {
        if (ev.button !== 0) return;
        const mtx = svg.getScreenCTM().inverse(), p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(mtx);
        const n = g.dataset.t;
        d = { mtx, n, ox: p.x - pos[n][0], oy: p.y - pos[n][1], sx: ev.clientX, sy: ev.clientY, moved: false };
        svg.appendChild(g);                       // on top (before the capture: moving the node drops it)
        g.setPointerCapture(ev.pointerId);
        ev.preventDefault();
      });
      g.addEventListener('pointermove', ev => {
        if (!d) return;
        if (!d.moved && Math.hypot(ev.clientX - d.sx, ev.clientY - d.sy) < 4) return;
        d.moved = true;
        const p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(d.mtx);
        pos[d.n] = [Math.round(p.x - d.ox), Math.round(p.y - d.oy)];
        g.setAttribute('transform', `translate(${pos[d.n][0]},${pos[d.n][1]})`);
        drawEdges();
      });
      const finish = ev => {
        if (!d) return;
        const done = d; d = null;
        if (done.moved) {
          if (m.mode === 'view') {
            host._custom = true;
            emitEvent('erd_pos', { key: m.key, pos: pos });
          }
          render(host);                           // new bounds
          return;
        }
        if (m.mode !== 'view' || ev.type !== 'pointerup') return;
        const target = document.elementFromPoint(ev.clientX, ev.clientY) || ev.target;
        if (target.closest && target.closest('.erd-open')) emitEvent('table_click', done.n);
        else {
          const colEl = target.closest && target.closest('.erd-col');
          stErdInsert(done.n, colEl ? colEl.dataset.c : '');
        }
      };
      g.addEventListener('pointerup', finish);
      g.addEventListener('pointercancel', finish);
    });
  }

  async function mount(host) {
    const raw = host.getAttribute('data-model');
    if (!raw || host._raw === raw) return;
    host._raw = raw;
    const m = JSON.parse(raw);
    if (m.mode === 'view') m.hl = active.slice();       // the server does not know the active editor
    host._model = m;
    host._custom = !!m.custom;
    let pos = Object.assign({}, m.pos || {});
    const missing = m.tables.filter(t => !pos[t.name]).length;
    if (missing && missing * 2 > m.tables.length && m.tables.length > 1) {
      try { pos = Object.assign(await autoLayout(m), m.mode === 'edit' ? {} : pos); } catch (e) { /* fallback below */ }
    }
    host._pos = placeMissing(m, pos);
    render(host);
  }

  window.stErdMountAll = function (root) {
    (root || document).querySelectorAll('.erd-host[data-model]').forEach(h => { mount(h); });
  };
  // the layout editor
  const find = id => document.querySelector(`#${id} .erd-host`) || document.getElementById(id);
  window.stErdGetPos = id => { const h = find(id); return h && h._pos ? normalize(h._pos) : null; };
  window.stErdAuto = async id => {
    const h = find(id);
    if (!h || !h._model) return false;
    h._pos = placeMissing(h._model, await autoLayout(h._model));
    render(h);
    return true;
  };
  new MutationObserver(() => window.stErdMountAll()).observe(document.documentElement, { childList: true, subtree: true });
  document.addEventListener('DOMContentLoaded', () => window.stErdMountAll());
})();
