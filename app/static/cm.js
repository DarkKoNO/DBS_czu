/* Conceptual model (E-R diagram) drawn in the browser.
 *
 * The server puts <div class="cm-host" data-model="{json}"> into the page (app/content/diagram.py); a
 * MutationObserver mounts every such element. Entities can be dragged (not saved); the ⤢ button opens a large
 * view; in author mode the ⧉ button copies the positions as YAML.
 *
 * model: { notation: "barker" | "ie" | "uml" | "chen",
 *          entities: [{name, at?: [x, y], attrs: [{n, id, req, uq}], subtypes: [{name, attrs, subtypes}]}],
 *          rels: [{id, a, b, aMany, bMany, aReq, bReq, aLabel, bLabel, label, ident: "a" | "b" | ""}],
 *          arcs: [[relId, …]], caption?, zoomTitle, copyTitle, author }
 *
 * barker (default) – Oracle SQL Developer Data Modeler, as in the lectures: the half of a line next to an
 *   entity is solid when the entity's participation is mandatory, dashed when optional; a crow's foot marks
 *   the "many" end; a bar across the line marks the identification-dependent (weak) entity; subtypes (ISA)
 *   are drawn inside the supertype; an arc with dots across relationships is an exclusive OR.
 * ie – crow's foot (Information Engineering, Martin), as in most of today's tools: at the end of entity X,
 *   the outer symbol = minimum (ring 0 / bar 1), the inner one = maximum (bar 1 / crow's foot N) of X
 *   instances related to one instance on the other side.
 * uml – class diagram: multiplicity min..max at the end of X, read the same way as in ie.
 * chen – rectangles, diamonds for relationships, ellipses for attributes (the key underlined), 1 / N / M at
 *   the ends, a double line for total (mandatory) participation, double rectangle / diamond for a weak entity.
 */
(function () {
  const G = { hh: 24, rh: 18, padB: 10, minW: 120, minH: 58, subPad: 12, subGap: 10, crow: 12, spread: 7, gapX: 90 };
  const F = { t: '12px "Segoe UI", Arial, sans-serif', n: '14px "Segoe UI", Arial, sans-serif', b: 'bold 13px "Segoe UI", Arial, sans-serif', l: '11px "Segoe UI", Arial, sans-serif' };
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  let ctx2d = null;
  const textW = (s, font) => {
    if (!ctx2d) ctx2d = document.createElement('canvas').getContext('2d');
    ctx2d.font = font || F.t;
    return ctx2d.measureText(String(s)).width;
  };

  // ------------------------------------------------------------------ styles (light and dark)
  if (!document.getElementById('cm-style')) {
    const st = document.createElement('style');
    st.id = 'cm-style';
    st.textContent = `
.cm-host { position: relative; margin: 8px 0 14px; --cm-fill: #9fdcfb; --cm-sub: #b8e6fc; --cm-edge: #1a3fd6; --cm-title: #0a32c8;
  --cm-text: #111; --cm-line: #222; --cm-hash: #2a3fd0; --cm-star: #d42a2a; --cm-bg: #fff; --cm-btn: #5b6b7b;
  --cm-plain: #fff; --cm-head: #2E75B6; --cm-headtext: #fff; --cm-ell: #fdfdf3; }
.body--dark .cm-host { --cm-fill: #1f3a52; --cm-sub: #284a66; --cm-edge: #7fb0ff; --cm-title: #a9caff; --cm-text: #e8e8e8;
  --cm-line: #d0d0d0; --cm-hash: #8fb4ff; --cm-star: #ff7a7a; --cm-bg: #1d1d1d; --cm-btn: #b0bcc8;
  --cm-plain: #242a31; --cm-head: #3b6d9c; --cm-headtext: #fff; --cm-ell: #2a2f36; }
.cm-host svg { display: block; width: 100%; height: auto; touch-action: none; user-select: none; }
.cm-host .cm-ent { cursor: grab; }
.cm-host .cm-box { fill: var(--cm-fill); stroke: var(--cm-edge); stroke-width: 1.3; }
.cm-host .cm-subbox { fill: var(--cm-sub); stroke: var(--cm-edge); stroke-width: 1.1; }
.cm-host .cm-pbox { fill: var(--cm-plain); stroke: var(--cm-line); stroke-width: 1.3; }
.cm-host .cm-head { fill: var(--cm-head); }
.cm-host .cm-headname { fill: var(--cm-headtext); font-weight: 700; font-size: 13px; text-anchor: middle; }
.cm-host .cm-pname { fill: var(--cm-text); font-weight: 700; font-size: 13px; text-anchor: middle; }
.cm-host .cm-name { fill: var(--cm-title); font-size: 14px; text-anchor: middle; }
.cm-host .cm-attr { fill: var(--cm-text); font-size: 12px; }
.cm-host .cm-small { fill: var(--cm-hash); font-size: 9px; font-weight: 700; }
.cm-host .cm-hash { fill: var(--cm-hash); font-size: 12px; }
.cm-host .cm-star { fill: var(--cm-star); font-size: 12px; }
.cm-host .cm-ln { stroke: var(--cm-line); stroke-width: 1.3; fill: none; }
.cm-host .cm-dash { stroke-dasharray: 6 4; }
.cm-host .cm-ell { fill: var(--cm-ell); stroke: var(--cm-line); stroke-width: 1.1; }
.cm-host .cm-dia { fill: var(--cm-plain); stroke: var(--cm-line); stroke-width: 1.3; }
.cm-host .cm-ring { fill: var(--cm-bg); stroke: var(--cm-line); stroke-width: 1.3; }
.cm-host .cm-lbl { fill: var(--cm-text); font-size: 11px; paint-order: stroke; stroke: var(--cm-bg); stroke-width: 4px; stroke-linejoin: round; }
.cm-host .cm-card { fill: var(--cm-text); font-size: 12px; font-weight: 700; paint-order: stroke; stroke: var(--cm-bg); stroke-width: 4px; }
.cm-host .cm-dot { fill: var(--cm-line); }
.cm-tools { position: absolute; bottom: 0; right: 2px; display: flex; gap: 4px; z-index: 1; }
.cm-tools button { border: 1px solid var(--cm-btn); color: var(--cm-btn); background: transparent; border-radius: 4px;
  font-size: 13px; line-height: 1; padding: 3px 6px; cursor: pointer; opacity: .7; }
.cm-tools button:hover { opacity: 1; }
.cm-caption { font-size: .9em; opacity: .8; text-align: center; margin-top: 2px; }
.cm-overlay { position: fixed; inset: 0; z-index: 6000; background: rgba(0,0,0,.55); display: flex; align-items: center;
  justify-content: center; cursor: zoom-out; }
.cm-overlay .cm-host { background: var(--cm-bg); border-radius: 6px; padding: 18px; width: 94vw; max-height: 92vh; margin: 0;
  overflow: auto; cursor: default; }
.cm-overlay .cm-host svg { max-width: none !important; max-height: 86vh; }
`;
    document.head.appendChild(st);
  }

  // ------------------------------------------------------------------ geometry of the entities
  const umlAttr = a => a.n + (a.id ? ' {id}' : '') + (!a.id && !a.req ? ' [0..1]' : '');
  function measure(e, nt) {
    const attrs = e.attrs || [];
    if (nt === 'ie') {
      const w = Math.max(G.minW, textW(e.name, F.b) + 24, ...attrs.map(a => 44 + textW(a.n)));
      return { w, h: Math.max(48, G.hh + 6 + attrs.length * G.rh + 6), subs: [] };
    }
    if (nt === 'uml') {
      const w = Math.max(G.minW, textW(e.name, F.b) + 24, ...attrs.map(a => 22 + textW(umlAttr(a))));
      return { w, h: G.hh + 6 + Math.max(1, attrs.length) * G.rh + 6, subs: [] };
    }
    if (nt === 'chen') {
      const w = Math.max(90, textW(e.name, F.n) + 36), h = 42;
      // attribute ellipses: above the entity, the rest below
      const up = attrs.length > 4 ? Math.ceil(attrs.length / 2) : attrs.length;
      const rows = [attrs.slice(0, up), attrs.slice(up)], ell = [];
      rows.forEach((row, ri) => {
        const rx = row.map(a => textW(a.n) / 2 + 12), total = rx.reduce((s, r) => s + 2 * r, 0) + 8 * (row.length - 1);
        let x = w / 2 - total / 2;
        row.forEach((a, i) => { ell.push({ a, cx: x + rx[i], cy: ri ? h + 46 : -46, rx: rx[i], ry: 13 }); x += 2 * rx[i] + 8; });
      });
      return { w, h, subs: [], ell };
    }
    const own = Math.max(G.minW, textW(e.name, F.n) + 28, ...attrs.map(a => 50 + textW(a.n)));
    let h = G.hh + 4 + attrs.length * G.rh + G.padB, w = own;
    const subs = (e.subtypes || []).map(s => ({ e: s, ...measure(s, nt) }));
    if (subs.length) {
      w = Math.max(w, ...subs.map(s => s.w + 2 * G.subPad));
      let y = h;
      subs.forEach(s => { s.y = y; s.x = G.subPad; y += s.h + G.subGap; });
      h = y - G.subGap + G.subPad;
      subs.forEach(s => { s.w = w - 2 * G.subPad; });
    }
    return { w, h: Math.max(G.minH, h), subs };
  }
  // the rectangle of every entity (subtypes included) by name
  function rects(m, pos) {
    const out = {};
    for (const e of m.entities) {
      const g = e._g, [x, y] = pos[e.name];
      out[e.name] = { x, y, w: g.w, h: g.h };
      (function nest(subs, ox, oy) {
        for (const s of subs) {
          out[s.e.name] = { x: ox + s.x, y: oy + s.y, w: s.w, h: s.h };
          nest(s.subs || [], ox + s.x, oy + s.y);
        }
      })(g.subs, x, y);
    }
    return out;
  }
  // entities without a position: a row to the right of the others
  function placeMissing(m, pos) {
    let x = 0;
    for (const e of m.entities) if (pos[e.name]) x = Math.max(x, pos[e.name][0] + e._g.w + G.gapX);
    for (const e of m.entities) if (!pos[e.name]) { pos[e.name] = [x, 0]; x += e._g.w + G.gapX; }
    return pos;
  }

  // ------------------------------------------------------------------ relationships
  const sub = (p, q) => [p[0] - q[0], p[1] - q[1]];
  const add = (p, q, k = 1) => [p[0] + k * q[0], p[1] + k * q[1]];
  const unit = v => { const l = Math.hypot(v[0], v[1]) || 1; return [v[0] / l, v[1] / l]; };
  const perp = v => [-v[1], v[0]];
  const center = r => [r.x + r.w / 2, r.y + r.h / 2];
  const pts = p => `${p[0].toFixed(1)},${p[1].toFixed(1)}`;
  function border(r, from, to) {             // where the ray from the centre of r towards "to" leaves r
    const d = sub(to, from), hw = r.w / 2, hh = r.h / 2;
    const t = Math.min(d[0] ? hw / Math.abs(d[0]) : Infinity, d[1] ? hh / Math.abs(d[1]) : Infinity);
    return add(from, d, t);
  }
  // end points of a relationship between two different rectangles; off = shift of parallel relationships
  function ends(A, B, off) {
    const ox0 = Math.max(A.x, B.x), ox1 = Math.min(A.x + A.w, B.x + B.w);
    const oy0 = Math.max(A.y, B.y), oy1 = Math.min(A.y + A.h, B.y + B.h);
    if (ox1 - ox0 > 24) {                                   // above each other: vertical line
      const x = (ox0 + ox1) / 2 + off, down = B.y > A.y;
      return [[x, down ? A.y + A.h : A.y], [x, down ? B.y : B.y + B.h]];
    }
    if (oy1 - oy0 > 24) {                                   // next to each other: horizontal line
      const y = (oy0 + oy1) / 2 + off, right = B.x > A.x;
      return [[right ? A.x + A.w : A.x, y], [right ? B.x : B.x + B.w, y]];
    }
    const ca = center(A), cb = center(B), n = perp(unit(sub(cb, ca)));
    const a2 = add(ca, n, off), b2 = add(cb, n, off);
    return [border(A, a2, b2), border(B, b2, a2)];
  }
  const path = d => d ? `<path class="cm-ln" d="${d}"/>` : '';
  const L = (p, q) => `M${pts(p)}L${pts(q)}`;
  // barker: crow's foot at a "many" end, a bar at the weak entity's end; u points from the entity outwards
  function barkerMarks(p, u, many, ident) {
    const n = perp(u), t = add(p, u, G.crow);
    let d = many ? L(add(p, n, G.spread), t) + L(t, add(p, n, -G.spread)) : '';
    if (ident) { const b = add(p, u, G.crow + 2); d += L(add(b, n, 7), add(b, n, -7)); }
    return path(d);
  }
  // ie: maximum next to the entity (bar or crow's foot), minimum further out (bar or ring)
  function ieMarks(p, u, many, min1) {
    const n = perp(u), t = add(p, u, G.crow);
    let d = many ? L(add(p, n, G.spread), t) + L(t, add(p, n, -G.spread)) : L(add(add(p, u, 8), n, 7), add(add(p, u, 8), n, -7));
    let ring = '';
    if (min1) { const b = add(p, u, 17); d += L(add(b, n, 7), add(b, n, -7)); }
    else { const c = add(p, u, 21); ring = `<circle class="cm-ring" cx="${c[0].toFixed(1)}" cy="${c[1].toFixed(1)}" r="4.5"/>`; }
    return path(d) + ring;
  }
  // uml / ie: min..max of the entity at end p, related to one instance on the other side
  function mult(many, min1) {
    if (!many) return min1 ? '1' : '0..1';
    return min1 ? '1..*' : '*';
  }
  function nearEnd(p, u, text, cls) {
    if (!text) return '';
    let x, y, anchor;
    if (Math.abs(u[1]) > 0.7) { x = p[0] + 7; y = p[1] + u[1] * 16 + 4; anchor = 'start'; }
    else { x = p[0] + u[0] * 9; y = p[1] - 7 + u[1] * 10; anchor = u[0] >= 0 ? 'start' : 'end'; }
    return `<text class="${cls}" x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="${anchor}">${esc(text)}</text>`;
  }
  const label = (text, p, anchor) => text ? `<text class="cm-lbl" x="${p[0].toFixed(1)}" y="${p[1].toFixed(1)}" text-anchor="${anchor}">${esc(text)}</text>` : '';

  // geometry of each relationship: two halves (polylines), the end points with their outward directions
  function relGeo(m, R) {
    const pairCount = {}, seen = {};
    for (const r of m.rels) { const k = [r.a, r.b].sort().join('|'); pairCount[k] = (pairCount[k] || 0) + 1; }
    const out = {};
    Object.defineProperty(out, '_R', { value: R, enumerable: false });
    for (const r of m.rels) {
      const A = R[r.a], B = R[r.b];
      if (!A || !B) continue;
      const k = [r.a, r.b].sort().join('|'), i = (seen[k] = (seen[k] || 0) + 1) - 1, cnt = pairCount[k];
      if (r.a === r.b) {
        // recursive: a loop around one corner of the entity – the 1st right and below, the 2nd left and above,
        // then right and above, left and below; a 5th and further loops go around the same corners, further out
        const [hx, vy] = [[1, 1], [-1, -1], [1, -1], [-1, 1]][i % 4], k = Math.floor(i / 4);
        const s = 26 + 22 * k, dy = Math.min(26, A.h / 3) + 10 * k;
        const xe = hx > 0 ? A.x + A.w : A.x, ye = vy > 0 ? A.y + A.h : A.y;
        const y0 = vy > 0 ? A.y + dy : A.y + A.h - dy, xo = xe + hx * (s + 10), yo = ye + vy * s;
        const p1 = [xe, y0], c1 = [xo, y0], c2 = [xo, yo], c3 = [A.x + A.w / 2 + hx * 12 * k, yo], p2 = [c3[0], ye];
        const anchor = hx > 0 ? 'start' : 'end';
        out[r.id] = { h1: [p1, c1, c2], h2: [c2, c3, p2], p1, u1: [hx, 0], p2, u2: [0, vy],
                      lab: { a: [c1[0] + 6 * hx, c1[1] + 14 * vy, anchor], b: [c3[0] + 6 * hx, c3[1] - 6 * vy, anchor],
                             mid: [c1[0] + 6 * hx, (c1[1] + c2[1]) / 2 + 4, anchor] } };
        continue;
      }
      // parallel relationships of one pair: far enough apart for a label above each line
      const off = (i - (cnt - 1) / 2) * 30;
      const [p1, p2] = ends(A, B, off), mid = add(p1, sub(p2, p1), 0.5), u = unit(sub(p2, p1));
      const vertical = Math.abs(u[0]) < 0.3;
      const at = t => { const q = add(p1, sub(p2, p1), t); return vertical ? [q[0] + 7, q[1] + 4, 'start'] : [q[0], q[1] - 6, 'middle']; };
      out[r.id] = { h1: [p1, mid], h2: [mid, p2], p1, u1: u, p2, u2: [-u[0], -u[1]], mid, u,
                    lab: { a: at(0.28), b: at(0.72), mid: at(0.5) } };
    }
    return out;
  }
  const poly = (h, cls) => `<polyline class="cm-ln${cls || ''}" points="${h.map(pts).join(' ')}"/>`;
  function relSvg(m, r, g) {
    const nt = m.notation, title = `<title>${esc((r.label || r.aLabel || '') + ' ' + r.a + ' – ' + r.b)}</title>`;
    const labels = () => (g.lab.a ? label(r.aLabel, g.lab.a, g.lab.a[2]) : '') + (g.lab.b ? label(r.bLabel, g.lab.b, g.lab.b[2]) : '') +
      (g.lab.mid ? label(r.label, g.lab.mid, g.lab.mid[2]) : '');
    if (nt === 'chen') return `<g class="cm-rel">${title}${chenRel(r, g)}</g>`;
    if (nt === 'ie' || nt === 'uml') {
      const body = poly(g.h1) + poly(g.h2);
      const marks = nt === 'ie'
        ? ieMarks(g.p1, g.u1, r.aMany, r.bReq) + ieMarks(g.p2, g.u2, r.bMany, r.aReq)
        : nearEnd(g.p1, g.u1, mult(r.aMany, r.bReq), 'cm-card') + nearEnd(g.p2, g.u2, mult(r.bMany, r.aReq), 'cm-card');
      return `<g class="cm-rel">${title}${body}${marks}${labels()}</g>`;
    }
    return `<g class="cm-rel">${title}` + poly(g.h1, r.aReq ? '' : ' cm-dash') + poly(g.h2, r.bReq ? '' : ' cm-dash') +
      barkerMarks(g.p1, g.u1, r.aMany, r.ident === 'a') + barkerMarks(g.p2, g.u2, r.bMany, r.ident === 'b') + labels() + '</g>';
  }
  // chen: entity – diamond – entity; a double line for total participation; 1 / N / M at the entity ends
  function chenRel(r, g) {
    const text = r.label || r.aLabel || r.bLabel || '';
    const dw = Math.max(34, textW(text, F.l) / 2 + 20), dh = 20, u = g.u, M = g.mid;
    const t = 1 / (Math.abs(u[0]) / dw + Math.abs(u[1]) / dh), d1 = add(M, u, -t), d2 = add(M, u, t);
    const n = perp(u);
    const line = (p, q, total) => total ? path(L(add(p, n, 2), add(q, n, 2)) + L(add(p, n, -2), add(q, n, -2))) : path(L(p, q));
    const D = (k) => [[M[0] - dw + k, M[1]], [M[0], M[1] - dh + k * dh / dw], [M[0] + dw - k, M[1]], [M[0], M[1] + dh - k * dh / dw]];
    const poly2 = k => `<polygon class="cm-dia" points="${D(k).map(pts).join(' ')}"/>`;
    const both = r.aMany && r.bMany;
    const ca = r.aMany ? (both ? 'M' : 'N') : '1', cb = r.bMany ? 'N' : '1';
    return line(g.p1, d1, r.aReq) + line(d2, g.p2, r.bReq) + poly2(0) + (r.ident ? poly2(5) : '') +
      `<text class="cm-lbl" x="${M[0].toFixed(1)}" y="${(M[1] + 4).toFixed(1)}" text-anchor="middle">${esc(text)}</text>` +
      nearEnd(g.p1, g.u1, ca, 'cm-card') + nearEnd(g.p2, g.u2, cb, 'cm-card');
  }
  // exclusive OR: an arc with dots across the relationships, near the entity they share
  function arcSvg(m, geo, ids) {
    const rs = ids.map(id => m.rels.find(r => r.id === id)).filter(Boolean);
    if (rs.length < 2) return '';
    const common = [rs[0].a, rs[0].b].find(n => rs.every(r => r.a === n || r.b === n));
    if (!common || !geo[rs[0].id]) return '';
    const P = rs.map(r => {
      const g = geo[r.id]; if (!g) return null;
      const atA = r.a === common;
      return add(atA ? g.p1 : g.p2, atA ? g.u1 : g.u2, 30);
    }).filter(Boolean);
    if (P.length < 2) return '';
    const ax = Math.abs(P[0][0] - P[P.length - 1][0]) > Math.abs(P[0][1] - P[P.length - 1][1]) ? 0 : 1;
    P.sort((p, q) => p[ax] - q[ax]);
    const first = add(P[0], unit(sub(P[0], P[1])), 14), last = add(P[P.length - 1], unit(sub(P[P.length - 1], P[P.length - 2])), 14);
    const all = [first, ...P, last], cc = center(geo._R[common]);
    // a slight curve away from the shared entity (a bracket, as in Data Modeler)
    let d = `M${pts(all[0])}`;
    for (let i = 1; i < all.length; i++) {
      const mid = add(all[i - 1], sub(all[i], all[i - 1]), 0.5), c = add(mid, unit(sub(mid, cc)), 5);
      d += ` Q${pts(c)} ${pts(all[i])}`;
    }
    return `<g class="cm-arc"><path class="cm-ln" d="${d}" stroke-linejoin="round"/>` +
      P.map(p => `<circle class="cm-dot" cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="3.2"/>`).join('') + '</g>';
  }

  // ------------------------------------------------------------------ entities
  function attrsSvg(attrs, x0, y0) {
    return (attrs || []).map((a, i) => {
      const y = y0 + G.rh * i + 13;
      const left = a.id ? '#' : (a.uq ? 'U' : '');
      const right = a.req || a.id ? '*' : 'o';
      return `<text class="cm-hash" x="${x0}" y="${y}">${left}</text>` +
             `<text class="cm-star" x="${x0 + 11}" y="${y}">${right}</text>` +
             `<text class="cm-attr" x="${x0 + 24}" y="${y}">${esc(a.n)}</text>`;
    }).join('');
  }
  function entitySvg(m, e, x, y, weak) {
    const g = e._g, nt = m.notation, attrs = e.attrs || [];
    let s = `<g class="cm-ent" data-e="${esc(e.name)}" transform="translate(${x},${y})">`;
    if (nt === 'ie') {
      s += `<rect class="cm-pbox" width="${g.w}" height="${g.h}" rx="3"/>` +
           `<path class="cm-head" d="M0,3 a3,3 0 0 1 3,-3 h${g.w - 6} a3,3 0 0 1 3,3 v${G.hh - 3} h-${g.w} z"/>` +
           `<text class="cm-headname" x="${g.w / 2}" y="17">${esc(e.name)}</text>` +
           attrs.map((a, i) => {
             const yy = G.hh + 6 + G.rh * i + 13, key = a.id ? 'PK' : (a.uq ? 'UQ' : '');
             return `<text class="cm-small" x="8" y="${yy - 1}">${key}</text>` +
                    `<text class="cm-attr" x="34" y="${yy}"${a.id ? ' font-weight="700"' : ''}>${esc(a.n)}</text>`;
           }).join('');
      return s + '</g>';
    }
    if (nt === 'uml') {
      s += `<rect class="cm-pbox" width="${g.w}" height="${g.h}"/>` +
           `<text class="cm-pname" x="${g.w / 2}" y="17">${esc(e.name)}</text>` +
           `<path class="cm-ln" d="M0,${G.hh + 2}h${g.w}"/>` +
           attrs.map((a, i) => `<text class="cm-attr" x="10" y="${G.hh + 6 + G.rh * i + 13}">${esc(umlAttr(a))}</text>`).join('');
      return s + '</g>';
    }
    if (nt === 'chen') {
      for (const el of g.ell) {
        const toward = el.cy < 0 ? [Math.min(Math.max(el.cx, 8), g.w - 8), 0] : [Math.min(Math.max(el.cx, 8), g.w - 8), g.h];
        s += path(L([el.cx, el.cy + (el.cy < 0 ? el.ry : -el.ry)], toward));
      }
      for (const el of g.ell) {
        s += `<ellipse class="cm-ell" cx="${el.cx.toFixed(1)}" cy="${el.cy}" rx="${el.rx.toFixed(1)}" ry="${el.ry}"/>` +
             `<text class="cm-attr" x="${el.cx.toFixed(1)}" y="${el.cy + 4}" text-anchor="middle"${el.a.id ? ' text-decoration="underline"' : ''}>${esc(el.a.n)}</text>`;
      }
      s += `<rect class="cm-pbox" width="${g.w}" height="${g.h}"/>` + (weak ? `<rect class="cm-pbox" x="4" y="4" width="${g.w - 8}" height="${g.h - 8}"/>` : '') +
           `<text class="cm-pname" x="${g.w / 2}" y="${g.h / 2 + 5}">${esc(e.name)}</text>`;
      return s + '</g>';
    }
    s += `<rect class="cm-box" width="${g.w}" height="${g.h}" rx="12"/>` +
      `<text class="cm-name" x="${g.w / 2}" y="18">${esc(e.name)}</text>` + attrsSvg(attrs, 12, G.hh + 4);
    (function nest(subs) {
      for (const sb of subs) {
        s += `<g transform="translate(${sb.x},${sb.y})"><rect class="cm-subbox" width="${sb.w}" height="${sb.h}" rx="10"/>` +
             `<text class="cm-name" x="${sb.w / 2}" y="18">${esc(sb.e.name)}</text>` + attrsSvg(sb.e.attrs, 12, G.hh + 4);
        nest(sb.subs || []);
        s += '</g>';
      }
    })(g.subs);
    return s + '</g>';
  }

  function bounds(m, R, geo) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    const take = (x, y) => { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); };
    for (const e of m.entities) {
      const r = R[e.name];
      take(r.x, r.y); take(r.x + r.w, r.y + r.h);
      for (const el of e._g.ell || []) { take(r.x + el.cx - el.rx, r.y + el.cy - el.ry); take(r.x + el.cx + el.rx, r.y + el.cy + el.ry); }
    }
    for (const id in geo) {
      const g = geo[id];
      [...g.h1, ...g.h2].forEach(p => take(p[0], p[1]));
      const r = m.rels.find(q => q.id === id);
      for (const [k, t] of [['a', r.aLabel], ['b', r.bLabel], ['mid', r.label]]) {
        const sp = g.lab[k];
        if (!t || !sp) continue;
        const w = textW(t, F.l);
        if (sp[2] === 'start') take(sp[0] + w, sp[1]);
        else if (sp[2] === 'end') { take(sp[0] - w, sp[1] - 12); take(sp[0], sp[1]); }
        else { take(sp[0] - w / 2, sp[1] - 12); take(sp[0] + w / 2, sp[1]); }
      }
      // multiplicities next to the ends
      for (const [p, u] of [[g.p1, g.u1], [g.p2, g.u2]]) { take(p[0] + u[0] * 9 + 30, p[1] - 14); take(p[0] + u[0] * 9 - 30, p[1] + 14); }
    }
    return [x0 - 12, y0 - 12, x1 - x0 + 24, y1 - y0 + 24];
  }

  function render(host) {
    const m = host._model, pos = host._pos;
    const R = rects(m, pos), geo = relGeo(m, R), vb = bounds(m, R, geo);
    const weak = new Set(m.rels.filter(r => r.ident).map(r => r.ident === 'a' ? r.a : r.b));
    const tools = `<div class="cm-tools">${m.author || window.stCmAuthor ? `<button type="button" class="cm-copy" title="${esc(m.copyTitle || 'Copy positions')}">⧉</button>` : ''}` +
      (host._big ? '' : `<button type="button" class="cm-zoom" title="${esc(m.zoomTitle || 'Zoom')}">⤢</button>`) + '</div>';
    const relsSvg = (g2) => m.rels.map(r => g2[r.id] ? relSvg(m, r, g2[r.id]) : '').join('') + (m.arcs || []).map(a => arcSvg(m, g2, a)).join('');
    host.innerHTML = tools +
      `<svg viewBox="${vb.map(v => v.toFixed(0)).join(' ')}" style="max-width:${Math.round(vb[2] * 1.25)}px" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, Arial, sans-serif">` +
      `<g class="cm-rels">${relsSvg(geo)}</g>` +
      m.entities.map(e => entitySvg(m, e, ...pos[e.name], weak.has(e.name))).join('') + '</svg>' +
      (m.caption && !host._big ? `<div class="cm-caption">${esc(m.caption)}</div>` : '');
    const svg = host.querySelector('svg');
    const z = host.querySelector('.cm-zoom');
    if (z) z.addEventListener('click', () => openBig(host));
    const cp = host.querySelector('.cm-copy');
    if (cp) cp.addEventListener('click', () => {
      const n = normalize(pos), yaml = m.entities.map(e => `${e.key || e.name}: [${n[e.name].join(', ')}]`).join('\n');
      if (navigator.clipboard) navigator.clipboard.writeText(yaml);
      cp.textContent = '✓'; setTimeout(() => { cp.textContent = '⧉'; }, 1200);
    });
    // drag an entity (positions are not saved)
    svg.querySelectorAll('.cm-ent').forEach(g => {
      let d = null;
      g.addEventListener('pointerdown', ev => {
        if (ev.button !== 0) return;
        const mtx = svg.getScreenCTM().inverse(), p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(mtx), n = g.dataset.e;
        d = { mtx, n, ox: p.x - pos[n][0], oy: p.y - pos[n][1], moved: false };
        g.setPointerCapture(ev.pointerId);
        ev.preventDefault();
      });
      g.addEventListener('pointermove', ev => {
        if (!d) return;
        const p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(d.mtx);
        pos[d.n] = [Math.round(p.x - d.ox), Math.round(p.y - d.oy)];
        d.moved = true;
        g.setAttribute('transform', `translate(${pos[d.n][0]},${pos[d.n][1]})`);
        svg.querySelector('.cm-rels').innerHTML = relsSvg(relGeo(m, rects(m, pos)));
      });
      const end = () => { if (d && d.moved) render(host); d = null; };
      g.addEventListener('pointerup', end);
      g.addEventListener('pointercancel', end);
    });
  }
  function normalize(pos) {
    const v = Object.values(pos), x0 = Math.min(...v.map(p => p[0])), y0 = Math.min(...v.map(p => p[1])), out = {};
    for (const k in pos) out[k] = [pos[k][0] - x0, pos[k][1] - y0];
    return out;
  }
  function openBig(host) {
    const ov = document.createElement('div');
    ov.className = 'cm-overlay';
    const big = document.createElement('div');
    big.className = 'cm-host';
    big._model = host._model; big._pos = host._pos; big._big = true;
    ov.appendChild(big);
    document.body.appendChild(ov);
    render(big);
    const close = () => { ov.remove(); document.removeEventListener('keydown', key); render(host); };
    const key = ev => { if (ev.key === 'Escape') close(); };
    ov.addEventListener('click', ev => { if (ev.target === ov) close(); });
    document.addEventListener('keydown', key);
  }

  function mount(host) {
    const raw = host.getAttribute('data-model');
    if (!raw || host._raw === raw) return;
    host._raw = raw;
    const m = JSON.parse(raw);
    m.notation = m.notation || 'barker';
    m.entities.forEach(e => { e._g = measure(e, m.notation); });
    const pos = {};
    m.entities.forEach(e => { if (Array.isArray(e.at)) pos[e.name] = e.at.slice(); });
    host._model = m;
    host._pos = placeMissing(m, pos);
    render(host);
  }
  window.stCmMountAll = function (root) {
    (root || document).querySelectorAll('.cm-host[data-model]').forEach(mount);
  };
  new MutationObserver(() => window.stCmMountAll()).observe(document.documentElement, { childList: true, subtree: true });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => window.stCmMountAll());
  else window.stCmMountAll();
})();
