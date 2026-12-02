// Render content.json -> SQL_Lectures_6-8.docx
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType,
  ShadingType, BorderStyle, AlignmentType, HeadingLevel, LevelFormat, PageBreak,
  Footer, Header, PageNumber, TableOfContents, VerticalAlign, TableLayoutType,
} = require("docx");

const DOC = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const OUT = process.argv[3];

const FONT = "Arial";
const MONO = "Consolas";
const BODY = 24;      // 12 pt
const TBL = 21;       // 10.5 pt
const CODE = 20;      // 10 pt
const PAGE_W = 11906, MARGIN = 1080;
const CW = PAGE_W - 2 * MARGIN;   // 9746

const FILL = {
  g: "D9EAD3", r: "F8D7DA", y: "FFF2CC", b: "DDEBF7", o: "FCE4D6",
  p: "E8DDF3", t: "CFEDEB", gr: "E7E6E6", k: "FFE699",
};
const DARK = "1F3864";
const HEAD = "1F4E79";

const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const NOB = { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none };
const thin = { style: BorderStyle.SINGLE, size: 4, color: "A6A6A6" };
const GRID = { top: thin, bottom: thin, left: thin, right: thin };

// ---------------------------------------------------------------- inline markup
// **bold**  `code`  ~italic~  [g]highlight[/g]
function inline(text, base = {}) {
  const runs = [];
  if (!text) return [new TextRun({ text: "", ...base })];
  const re = /(\*\*[^*]+\*\*|`[^`]+`|~[^~]+~|\[(\w+)\]([\s\S]*?)\[\/\2\])/g;
  let last = 0, m;
  const push = (t, extra = {}) => { if (t) runs.push(new TextRun({ text: t, font: FONT, ...base, ...extra })); };
  while ((m = re.exec(text)) !== null) {
    push(text.slice(last, m.index));
    const tok = m[0];
    if (tok.startsWith("**")) {
      // allow nested code inside bold
      inline(tok.slice(2, -2), { ...base, bold: true }).forEach(r => runs.push(r));
    } else if (tok.startsWith("`")) {
      push(tok.slice(1, -1), { font: MONO, color: "7B2C00", shading: { type: ShadingType.CLEAR, fill: "F2F2F2", color: "auto" } });
    } else if (tok.startsWith("~")) {
      push(tok.slice(1, -1), { italics: true });
    } else {
      const key = m[2];
      inline(m[3], { ...base, bold: true, shading: { type: ShadingType.CLEAR, fill: FILL[key] || "FFFF00", color: "auto" } }).forEach(r => runs.push(r));
    }
    last = m.index + tok.length;
  }
  push(text.slice(last));
  return runs;
}

function para(text, opts = {}) {
  return new Paragraph({
    children: inline(text, opts.run || {}),
    spacing: { after: opts.after ?? 120, before: opts.before ?? 0, line: opts.line },
    alignment: opts.align,
    keepNext: opts.keepNext,
    numbering: opts.numbering,
    shading: opts.shading,
    border: opts.border,
    indent: opts.indent,
  });
}

// ---------------------------------------------------------------- SQL highlighting
const KW = new Set(("SELECT FROM WHERE AND OR NOT ORDER BY GROUP HAVING DISTINCT ALL AS JOIN INNER LEFT RIGHT FULL OUTER CROSS " +
  "NATURAL ON USING IN IS NULL BETWEEN LIKE ESCAPE EXISTS UNION INTERSECT EXCEPT MINUS CASE WHEN THEN ELSE END " +
  "INSERT INTO VALUES UPDATE SET DELETE CREATE TABLE VIEW DROP ALTER ADD COLUMN CONSTRAINT PRIMARY KEY FOREIGN " +
  "REFERENCES UNIQUE CHECK DEFAULT CASCADE RESTRICT ACTION NO COMMIT ROLLBACK SAVEPOINT TO BEGIN START TRANSACTION " +
  "GRANT REVOKE ON PUBLIC WITH OPTION ASC DESC LIMIT OFFSET ANY SOME TRUE FALSE UNKNOWN COUNT SUM AVG MIN MAX " +
  "COALESCE INTEGER INT SMALLINT DECIMAL NUMERIC VARCHAR CHAR CHARACTER VARYING DATE TIMESTAMP INTERVAL REAL FLOAT DOUBLE PRECISION " +
  "TEXT BOOLEAN SERIAL REPLACE MATERIALIZED REFRESH ROLE USER DATABASE SCHEMA LOGIN PASSWORD CONNECT USAGE PRIVILEGES TEMPORARY " +
  "OWNER IF DEFERRABLE INITIALLY DEFERRED IMMEDIATE CONSTRAINTS RENAME TYPE CAST FETCH FIRST ROWS ONLY RECURSIVE LOCAL CASCADED " +
  "SEQUENCE SEQUENCES EXECUTE FUNCTION FUNCTIONS FOR IDENTITY GENERATED ALWAYS LATERAL MERGE MATCHED NOTHING CONFLICT DO RETURNING " +
  "INHERIT NOINHERIT NOLOGIN CREATEDB OF NUMBER VARCHAR2 TRUNCATE EXCLUDED ROW CURRENT_DATE").split(/\s+/));

function tokenizeLine(line, shade) {
  const runs = [];
  const base = { font: MONO, size: CODE };
  if (shade) base.shading = { type: ShadingType.CLEAR, fill: FILL[shade] || "FFFF00", color: "auto" };
  const re = /(--.*$)|('(?:[^']|'')*'?)|("[^"]*")|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z_0-9]*)|(\s+)|(.)/g;
  let m;
  while ((m = re.exec(line)) !== null) {
    if (m[1]) runs.push(new TextRun({ text: m[1], ...base, color: "2E7D32", italics: true }));
    else if (m[2]) runs.push(new TextRun({ text: m[2], ...base, color: "A31515" }));
    else if (m[3]) runs.push(new TextRun({ text: m[3], ...base, color: "6A1B9A" }));
    else if (m[4]) runs.push(new TextRun({ text: m[4], ...base, color: "B85C00" }));
    else if (m[5]) {
      if (KW.has(m[5].toUpperCase())) runs.push(new TextRun({ text: m[5], ...base, color: "0033B3", bold: true }));
      else runs.push(new TextRun({ text: m[5], ...base, color: "000000" }));
    } else runs.push(new TextRun({ text: m[0], ...base, color: "000000" }));
    if (m[0] === "") re.lastIndex++;
  }
  return runs;
}

function codeLines(sql) {
  // split into segments by {{k|text}}, then into lines
  const segs = [];
  const re = /\{\{(\w+)\|([\s\S]*?)\}\}/g;
  let last = 0, m;
  while ((m = re.exec(sql)) !== null) {
    if (m.index > last) segs.push({ t: sql.slice(last, m.index), s: null });
    segs.push({ t: m[2], s: m[1] });
    last = m.index + m[0].length;
  }
  if (last < sql.length) segs.push({ t: sql.slice(last), s: null });
  const lines = [[]];
  for (const sg of segs) {
    const parts = sg.t.split("\n");
    parts.forEach((pt, i) => {
      if (i > 0) lines.push([]);
      if (pt) lines[lines.length - 1].push({ t: pt, s: sg.s });
    });
  }
  return lines.map(l => {
    const runs = [];
    l.forEach(sg => tokenizeLine(sg.t, sg.s).forEach(r => runs.push(r)));
    if (!runs.length) runs.push(new TextRun({ text: " ", font: MONO, size: CODE }));
    return runs;
  });
}

function codeBlock(b) {
  const lines = b.plain
    ? b.sql.split("\n").map(l => [new TextRun({ text: l || " ", font: MONO, size: CODE, color: "C00000" })])
    : codeLines(b.sql);
  const paras = lines.map((runs, i) => new Paragraph({ children: runs, spacing: { after: 0, line: 260 }, keepNext: i < lines.length - 1, keepLines: true }));
  const cell = new TableCell({
    children: paras,
    width: { size: CW, type: WidthType.DXA },
    shading: { type: ShadingType.CLEAR, fill: "F5F5F5", color: "auto" },
    margins: { top: 100, bottom: 100, left: 200, right: 120 },
    borders: { top: { style: BorderStyle.SINGLE, size: 4, color: "D0D0D0" }, bottom: { style: BorderStyle.SINGLE, size: 4, color: "D0D0D0" },
      right: { style: BorderStyle.SINGLE, size: 4, color: "D0D0D0" }, left: { style: BorderStyle.SINGLE, size: 24, color: HEAD } },
  });
  const out = [];
  if (b.title) out.push(para(`**${b.title}**`, { keepNext: true, after: 40, run: { color: HEAD, size: 20 } }));
  out.push(new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [CW], rows: [new TableRow({ children: [cell], cantSplit: lines.length < 25 })] }));
  out.push(new Paragraph({ children: [], spacing: { after: 80 } }));
  return out;
}

// ---------------------------------------------------------------- data tables
function textLen(s) { if (s == null) return 5; let n = 0; for (const ch of String(s)) n += (ch >= "A" && ch <= "Z") ? 1.3 : (" .,:;il1|()".includes(ch) ? 0.6 : 1); return n; }

function colWidths(b, maxW) {
  if (b.colw) return b.colw;
  const n = b.cols.length;
  const w = b.cols.map((c, j) => {
    let L = textLen(c) * 1.2 + 1;
    b.rows.forEach(r => { L = Math.max(L, textLen(r[j])); });
    return Math.round(Math.min(Math.max(L * 118 + 300, 820), 4200));
  });
  let tot = w.reduce((a, x) => a + x, 0);
  if (!b.rows.length && tot < 3600) { const k = 3600 / tot; for (let i = 0; i < w.length; i++) w[i] = Math.round(w[i] * k); tot = 3600; }
  if (tot > maxW) return w.map(x => Math.floor(x * maxW / tot));
  return w;
}

function dataTable(b, maxW = CW) {
  const widths = colWidths(b, maxW);
  const total = widths.reduce((a, x) => a + x, 0);
  const header = new TableRow({
    tableHeader: true, cantSplit: true,
    children: b.cols.map((c, j) => new TableCell({
      width: { size: widths[j], type: WidthType.DXA }, borders: GRID,
      shading: { type: ShadingType.CLEAR, fill: HEAD, color: "auto" },
      margins: { top: 40, bottom: 40, left: 100, right: 100 },
      children: [new Paragraph({ children: [new TextRun({ text: c, bold: true, color: "FFFFFF", font: FONT, size: TBL })], spacing: { after: 0 }, keepNext: true })],
    })),
  });
  const strike = new Set(b.strike || []);
  const rows = (b.rows.length ? b.rows : [null]).map((r, i) => {
    if (r === null) {
      return new TableRow({ children: [new TableCell({ columnSpan: b.cols.length, width: { size: total, type: WidthType.DXA }, borders: GRID,
        margins: { top: 40, bottom: 40, left: 100, right: 100 },
        children: [new Paragraph({ children: [new TextRun({ text: "(no rows – the result is empty)", italics: true, color: "7F7F7F", font: FONT, size: TBL })], spacing: { after: 0 } })] })] });
    }
    const rf = b.rowfill ? b.rowfill[i] : null;
    return new TableRow({
      cantSplit: true,
      children: r.map((v, j) => {
        const cf = (b.cellfill || {})[`${i},${j}`] || rf;
        const isNull = v === null;
        const run = { text: isNull ? "NULL" : String(v), font: (b.mono || []).includes(j) ? MONO : FONT, size: (b.mono || []).includes(j) ? TBL - 1 : TBL };
        if (isNull) { run.italics = true; run.color = "808080"; }
        if (strike.has(i)) { run.strike = true; run.color = "9A9A9A"; }
        if ((b.cellfill || {})[`${i},${j}`]) run.bold = true;
        const numeric = !isNull && /^-?\d+(\.\d+)?$/.test(String(v)) && !/^\d{10}$/.test(String(v));
        return new TableCell({
          width: { size: widths[j], type: WidthType.DXA }, borders: GRID,
          shading: cf ? { type: ShadingType.CLEAR, fill: FILL[cf] || cf, color: "auto" } : undefined,
          margins: { top: 30, bottom: 30, left: 100, right: 100 },
          children: [new Paragraph({ children: (!isNull && /\*\*|`/.test(String(v))) ? inline(String(v), { size: TBL }) : [new TextRun(run)], spacing: { after: 0 }, alignment: numeric ? AlignmentType.RIGHT : AlignmentType.LEFT, keepNext: i < b.rows.length - 1 && b.rows.length < 14 })],
        });
      }),
    });
  });
  return new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, rows: [header, ...rows] });
}

function captionPara(text) {
  return new Paragraph({ children: inline(text, { bold: true, color: HEAD, size: 20 }), spacing: { before: 60, after: 40 }, keepNext: true });
}

function tableBlock(b) {
  const out = [];
  if (b.caption) out.push(captionPara(b.caption));
  out.push(dataTable(b));
  if (b.note) out.push(para(b.note, { run: { size: 20, italics: true, color: "595959" }, before: 40 }));
  out.push(new Paragraph({ children: [], spacing: { after: 80 } }));
  return out;
}

function sideBlock(b) {
  const n = b.tables.length;
  const arrowW = 500;
  const avail = CW - arrowW * (n - 1);
  // natural widths
  const nat = b.tables.map(t => colWidths(t, 99999).reduce((a, x) => a + x, 0) + 120);
  const tot = nat.reduce((a, x) => a + x, 0);
  const cellW = nat.map(x => Math.floor(tot > avail ? x * avail / tot : x));
  const cells = [];
  const widths = [];
  b.tables.forEach((t, i) => {
    if (i > 0) {
      widths.push(arrowW);
      cells.push(new TableCell({ borders: NOB, width: { size: arrowW, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "→", bold: true, size: 40, color: HEAD, font: FONT })] })] }));
    }
    widths.push(cellW[i]);
    const kids = [];
    if (t.caption) kids.push(captionPara(t.caption));
    kids.push(dataTable(t, cellW[i] - 120));
    if (t.note) kids.push(para(t.note, { run: { size: 19, italics: true, color: "595959" }, before: 40 }));
    cells.push(new TableCell({ borders: NOB, width: { size: cellW[i], type: WidthType.DXA }, margins: { left: 0, right: 120 }, children: kids }));
  });
  const totalW = widths.reduce((a, x) => a + x, 0);
  return [new Table({ width: { size: totalW, type: WidthType.DXA }, columnWidths: widths, borders: NOB, rows: [new TableRow({ children: cells, cantSplit: true })] }),
    new Paragraph({ children: [], spacing: { after: 80 } })];
}

// ---------------------------------------------------------------- callouts & tasks
const CALL = {
  remember: { c: "2E75B6", f: "EAF2FB", t: "REMEMBER" },
  warning: { c: "C00000", f: "FDECEC", t: "WATCH OUT" },
  oracle: { c: "7030A0", f: "F4EEFA", t: "IN ORACLE" },
  tip: { c: "548235", f: "EEF6E8", t: "TIP" },
  why: { c: "BF8F00", f: "FFF8E1", t: "WHY?" },
  idea: { c: "1F4E79", f: "F2F2F2", t: "IN PLAIN WORDS" },
};
let numInstance = 10;

function bodyItems(body, color) {
  const out = [];
  body.forEach(x => {
    if (Array.isArray(x)) x.forEach(it => {
      if (typeof it === "object" && it && it.code) codeLines(it.code).forEach(runs => out.push(new Paragraph({ children: runs, spacing: { after: 0 }, indent: { left: 540 } })));
      else out.push(para(it, { numbering: { reference: "bul", level: 0 }, after: 40 }));
    });
    else if (typeof x === "object" && x && x.code) codeLines(x.code).forEach(runs => out.push(new Paragraph({ children: runs, spacing: { after: 0 }, indent: { left: 200 } })));
    else out.push(para(x, { after: 80 }));
  });
  return out;
}

function calloutBlock(b) {
  const k = CALL[b.kind] || CALL.remember;
  const title = b.title ? `${k.t}: ${b.title}` : k.t;
  const kids = [new Paragraph({ children: [new TextRun({ text: title, bold: true, color: k.c, font: FONT, size: 22 })], spacing: { after: 80 }, keepNext: true }),
    ...bodyItems(b.body)];
  const cell = new TableCell({
    children: kids, width: { size: CW, type: WidthType.DXA },
    shading: { type: ShadingType.CLEAR, fill: k.f, color: "auto" },
    margins: { top: 120, bottom: 80, left: 220, right: 160 },
    borders: { top: none, bottom: none, right: none, left: { style: BorderStyle.SINGLE, size: 36, color: k.c } },
  });
  return [new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [CW], rows: [new TableRow({ children: [cell], cantSplit: true })] }),
    new Paragraph({ children: [], spacing: { after: 100 } })];
}

function taskBlock(b) {
  return [new Paragraph({
    children: [new TextRun({ text: "Task:  ", bold: true, color: "FFFFFF", font: FONT, size: BODY, shading: { type: ShadingType.CLEAR, fill: "38761D", color: "auto" } }),
      new TextRun({ text: " ", font: FONT }), ...inline(b.text, { bold: true, color: "274E13" })],
    shading: { type: ShadingType.CLEAR, fill: "E2EFDA", color: "auto" },
    border: { left: { style: BorderStyle.SINGLE, size: 24, color: "38761D", space: 6 } },
    spacing: { before: 200, after: 120 }, keepNext: true,
  })];
}

// ---------------------------------------------------------------- assemble
const children = [];
// Title page
children.push(new Paragraph({ children: [], spacing: { before: 2400 } }));
children.push(new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Databases", font: FONT, size: 36, color: "595959" })], spacing: { after: 200 } }));
children.push(new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "The SQL Language", font: FONT, size: 64, bold: true, color: DARK })], spacing: { after: 200 } }));
children.push(new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Queries, data changes, tables, permissions and transactions", font: FONT, size: 28, color: HEAD })], spacing: { after: 120 } }));
children.push(new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Study material for Lectures 6, 7 and 8", font: FONT, size: 26, color: "595959" })], spacing: { after: 1600 } }));
children.push(new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Czech University of Life Sciences Prague · Faculty of Economics and Management", font: FONT, size: 20, color: "7F7F7F" })] }));
children.push(new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Department of Information Engineering", font: FONT, size: 20, color: "7F7F7F" })] }));
children.push(new Paragraph({ children: [new PageBreak()] }));
children.push(new Paragraph({ children: [new TextRun({ text: "Contents", font: FONT, size: 36, bold: true, color: DARK })], spacing: { after: 200 } }));
children.push(new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-2" }));

let firstH1 = true;
for (const b of DOC) {
  switch (b.t) {
    case "h1":
      children.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: b.text })], pageBreakBefore: true }));
      break;
    case "h2": children.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: b.text })] })); break;
    case "h3": children.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun({ text: b.text })] })); break;
    case "p": children.push(para(b.text, { keepNext: b.keepNext || /:\s*$/.test(b.text) })); break;
    case "label": children.push(captionPara(b.text)); break;
    case "bullets": {
      const ref = b.numbered ? "num" : "bul";
      const inst = b.numbered ? numInstance++ : undefined;
      b.items.forEach(it => children.push(para(it, { numbering: { reference: ref, level: 0, instance: inst }, after: 60 })));
      children.push(new Paragraph({ children: [], spacing: { after: 60 } }));
      break;
    }
    case "code": codeBlock(b).forEach(x => children.push(x)); break;
    case "table": tableBlock(b).forEach(x => children.push(x)); break;
    case "side": sideBlock(b).forEach(x => children.push(x)); break;
    case "callout": calloutBlock(b).forEach(x => children.push(x)); break;
    case "task": taskBlock(b).forEach(x => children.push(x)); break;
    case "pagebreak": children.push(new Paragraph({ children: [new PageBreak()] })); break;
    default: throw new Error("unknown block " + b.t);
  }
}

const doc = new Document({
  creator: "Department of Information Engineering, PEF ČZU",
  title: "The SQL Language – Lectures 6–8",
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 40, bold: true, font: FONT, color: DARK },
        paragraph: { spacing: { before: 0, after: 240 }, keepNext: true, outlineLevel: 0,
          border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: HEAD, space: 4 } } } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 30, bold: true, font: FONT, color: HEAD },
        paragraph: { spacing: { before: 360, after: 140 }, keepNext: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 26, bold: true, font: FONT, color: "2E75B6" },
        paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
      { reference: "num", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] },
    ],
  },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: 16838 }, margin: { top: 1080, bottom: 1080, left: MARGIN, right: MARGIN } }, titlePage: true },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: "Databases · The SQL Language (Lectures 6–8)", size: 18, color: "7F7F7F", font: FONT })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18, color: "7F7F7F", font: FONT })] })] }) },
    children,
  }],
});

Packer.toBuffer(doc).then(buf => { fs.writeFileSync(OUT, buf); console.log("written", OUT); });
