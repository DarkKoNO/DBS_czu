"""Helpers to build the document content as a list of JSON blocks.
Results of example queries are computed live against the PostgreSQL 'cinema' DB."""
import re, json, decimal, datetime
import psycopg2

DOC = []          # list of blocks
_conn = psycopg2.connect(dbname="cinema")
_conn.autocommit = False

MARK = re.compile(r"\{\{(\w+)\|(.*?)\}\}", re.S)


def strip_marks(sql):
    return MARK.sub(lambda m: m.group(2), sql)


def fmt(v):
    if v is None:
        return None
    if isinstance(v, decimal.Decimal):
        s = format(v, "f")
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return s
    if isinstance(v, float):
        return f"{v:.2f}"
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat()
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    return str(v)


def run(sql, keep=False):
    """Run SQL (marks stripped). Returns (cols, rows) of the last statement that returns rows.
    Changes are rolled back unless keep=True."""
    cur = _conn.cursor()
    cols, rows = None, None
    try:
        for stmt in [s for s in split_sql(strip_marks(sql)) if s.strip()]:
            bare = "\n".join(l for l in stmt.splitlines() if not l.strip().startswith("--")).strip().upper()
            if bare in ("BEGIN", "COMMIT", "START TRANSACTION"):
                continue    # never commit while building the document
            cur.execute(stmt)
            if cur.description:
                cols = [d[0] for d in cur.description]
                rows = [[fmt(x) for x in r] for r in cur.fetchall()]
    finally:
        if keep:
            _conn.commit()
        else:
            _conn.rollback()
    return cols, rows


def split_sql(sql):
    out, buf, q = [], "", False
    for ch in sql:
        if ch == "'":
            q = not q
        if ch == ";" and not q:
            out.append(buf)
            buf = ""
        else:
            buf += ch
    out.append(buf)
    # drop comment-only chunks
    res = []
    for s in out:
        body = "\n".join(l for l in s.splitlines() if not l.strip().startswith("--"))
        if body.strip():
            res.append(s)
    return res


# ---------------------------------------------------------------- blocks
def add(b):
    DOC.append(b)
    return b


def h1(t):
    add({"t": "h1", "text": t})


def h2(t):
    add({"t": "h2", "text": t})


def h3(t):
    add({"t": "h3", "text": t})


def p(t, **kw):
    add({"t": "p", "text": t, **kw})


def bullets(items, numbered=False):
    add({"t": "bullets", "items": items, "numbered": numbered})


def code(sql, title=None, plain=False):
    add({"t": "code", "sql": sql.strip("\n"), "title": title, "plain": plain})


def err(sql):
    """run SQL that should fail, return the PostgreSQL error message (first lines)"""
    cur = _conn.cursor()
    try:
        for stmt in [s for s in split_sql(strip_marks(sql)) if s.strip()]:
            cur.execute(stmt)
    except psycopg2.Error as e:
        msg = (e.pgerror or str(e)).strip()
        _conn.rollback()
        lines = [l for l in msg.splitlines() if not l.startswith("CONTEXT") and not l.startswith("LINE") and not l.strip().startswith("^")]
        return "\n".join(lines)
    _conn.rollback()
    raise AssertionError("expected an error: " + sql)


def error_box(sql):
    code(err(sql), plain=True)


def callout(kind, title, *body):
    """kind: remember | warning | oracle | tip | why | task
    body: strings (paragraphs) or lists (bullets)"""
    add({"t": "callout", "kind": kind, "title": title, "body": list(body)})


def pagebreak():
    add({"t": "pagebreak"})


def task(text):
    add({"t": "task", "text": text})


def label(text):
    add({"t": "label", "text": text})


def spacer():
    add({"t": "p", "text": ""})


def table(cols, rows, caption=None, rowfill=None, cellfill=None, bold_cells=None,
          strike=None, note=None, side=None, colw=None, mono=None):
    """rowfill: list of color keys (or None) per row; cellfill: dict (r,c)->color"""
    tb = {"t": "table", "cols": cols, "rows": rows, "caption": caption,
          "rowfill": rowfill, "cellfill": {f"{k[0]},{k[1]}": v for k, v in (cellfill or {}).items()},
          "strike": strike, "note": note, "colw": colw, "mono": mono}
    if side is not None:
        side.append(tb)
        return tb
    return add(tb)


def side_by_side(*tables):
    add({"t": "side", "tables": list(tables)})


def tbl(cols, rows, **kw):
    """table dict without adding (for side_by_side)"""
    return {"t": "table", "cols": cols, "rows": rows, "caption": kw.get("caption"),
            "rowfill": kw.get("rowfill"), "cellfill": {f"{k[0]},{k[1]}": v for k, v in (kw.get("cellfill") or {}).items()},
            "strike": kw.get("strike"), "note": kw.get("note"), "colw": kw.get("colw")}


def qtable(sql, caption="Result", **kw):
    cols, rows = run(sql)
    rf = kw.pop("rowfill_fn", None)
    if rf:
        kw["rowfill"] = [rf(dict(zip(cols, r))) for r in rows]
    sf = kw.pop("strike_fn", None)
    if sf:
        kw["strike"] = [i for i, r in enumerate(rows) if sf(dict(zip(cols, r)))]
    gk = kw.pop("group_by", None)
    if gk:
        kw["rowfill"] = group_fill(cols, rows, gk, kw.pop("only_dups", False))
    cf = kw.pop("cellfill_fn", None)
    if cf:
        cell = {}
        for i, r in enumerate(rows):
            for j, c in enumerate(cols):
                col = cf(dict(zip(cols, r)), c)
                if col:
                    cell[(i, j)] = col
        kw["cellfill"] = cell
    return tbl(cols, rows, caption=caption, **kw)


def result(sql, caption="Result", **kw):
    t = qtable(sql, caption, **kw)
    add(t)
    return t


def example(task_text, sql, source=None, src_caption=None, src_kw=None,
            res_kw=None, side=False, res_caption="Result", show_result=True):
    """task -> (source table) -> code -> result"""
    task(task_text)
    tables = []
    if source:
        s = qtable(source, src_caption or "Source", **(src_kw or {}))
        if not side:
            add(s)
        tables.append(s)
    if not side:
        code(sql)
    r = None
    if show_result:
        r = qtable(sql, res_caption, **(res_kw or {}))
        if side and source:
            code(sql)
            side_by_side(tables[0], r)
        else:
            add(r)
    return r


def save(path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(DOC, f, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- exercises
EXERCISES = []   # (chapter_title, number, text, sql, note)


def exercises(chapter_no, chapter_title, items):
    h2("Exercises")
    p("Try to write each query yourself first. The solutions (with the result tables) are in the chapter **Solutions to Exercises** at the end of this document.")
    for i, it in enumerate(items, 1):
        text, sql = it[0], it[1]
        note = it[2] if len(it) > 2 else None
        num = f"{chapter_no}.{i}"
        add({"t": "p", "text": f"**Exercise {num}.** {text}"})
        EXERCISES.append((chapter_no, chapter_title, num, text, sql, note))


def solutions():
    h1("Solutions to Exercises")
    p("Each solution shows one correct query. Very often there are several correct ways to write the same query – if your query returns the same result table, it is probably correct too. Check also the edge cases (NULL values, duplicates, empty groups).")
    cur = None
    for ch, title, num, text, sql, note in EXERCISES:
        if ch != cur:
            h2(f"Chapter {ch}: {title}")
            cur = ch
        add({"t": "p", "text": f"**Exercise {num}.** {text}", "keepNext": True})
        code(sql)
        cols, rows = run(sql)
        if cols:
            add(tbl(cols, rows, caption="Result"))
        if note:
            p(note)


PALETTE = ["b", "o", "p", "t", "y", "g", "r", "gr"]


def group_fill(cols, rows, keycols, only_dups=False):
    if isinstance(keycols, str):
        keycols = [keycols]
    idx = [cols.index(k) for k in keycols]
    keys = [tuple(r[i] for i in idx) for r in rows]
    counts = {}
    for k in keys:
        counts[k] = counts.get(k, 0) + 1
    # colours assigned by sorted key, so that the same keys get the same colours in different tables
    uniq = sorted({k for k in keys if not (only_dups and counts[k] < 2)}, key=lambda k: tuple("" if x is None else x for x in k))
    colors = {k: PALETTE[i % len(PALETTE)] for i, k in enumerate(uniq)}
    return [colors.get(k) for k in keys]


def keep_drop(cond):
    """src_kw for a WHERE illustration: green rows kept, red crossed rows removed"""
    return {"rowfill_fn": lambda r: "g" if cond(r) else "r", "strike_fn": lambda r: not cond(r)}
