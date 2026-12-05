"""Simplified textual relational schema (the notation of the course and of the exam test).

    employee(#emp_id, *emp_name, address)
    car(#car_id, *type, model, *emp_id)
    car[emp_id] ⊆ employee[emp_id]

In the source a key attribute starts with `#`; it is shown underlined (adjacent key attributes of a composite
key are underlined together, without the brackets and the comma after the last one) and it never has `*`.
`*` marks every other mandatory attribute. A line `r[a, b] ⊆ s[c, d]` is a foreign key (inclusion
dependency); `<=` may be written instead of `⊆`. The attributes of a foreign key are shown blue.

Used by the ```relschema blocks of the content Markdown and by the diagrams with `notation: relational`
(app/content/diagram.py), which draw the same schema as a picture (app/static/erd.js).
"""
from __future__ import annotations

import html
import re
from typing import Any

FENCE = re.compile(r"```relschema[ \t]*\n(.*?)```", re.S | re.I)
_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
_REL = re.compile(rf"^({_NAME})\s*\((.*)\)$")
_INCL = re.compile(rf"^({_NAME})\s*\[(.*?)\]\s*(?:⊆|<=)\s*({_NAME})\s*\[(.*?)\]$")
_ATTR = re.compile(rf"^([#*]?)\s*({_NAME})$")


def _names(s: str) -> list[str]:
    return [x.strip() for x in s.split(",") if x.strip()]


def parse(text: str) -> tuple[dict, list[str]]:
    """-> ({"relations": [{name, attrs: [{n, key, req}]}], "fks": [{from, cols, to, tcols}]}, errors)"""
    rels: list[dict] = []
    fks: list[dict] = []
    errors: list[str] = []
    for raw in (text or "").strip("\n").splitlines():
        line = raw.strip()
        if not line:
            continue
        if m := _INCL.match(line):
            fks.append({"from": m.group(1), "cols": _names(m.group(2)), "to": m.group(3), "tcols": _names(m.group(4))})
            continue
        if m := _REL.match(line):
            attrs = []
            for a in _names(m.group(2)):
                am = _ATTR.match(a)
                if not am:
                    errors.append(f"'{line}': attribute '{a}' – expected a name, '#name' (key) or '*name' (mandatory)")
                    continue
                attrs.append({"n": am.group(2), "key": am.group(1) == "#", "req": am.group(1) in ("#", "*")})
            if any(r["name"] == m.group(1) for r in rels):
                errors.append(f"relation '{m.group(1)}' is defined twice")
            keys = [i for i, a in enumerate(attrs) if a["key"]]
            if keys and keys[-1] - keys[0] + 1 != len(keys):
                errors.append(f"'{line}': write the key attributes next to each other – a composite key is "
                              "underlined as a whole")
            names = [a["n"] for a in attrs]
            if len(set(names)) != len(names):
                errors.append(f"'{line}': two attributes of one relation cannot have the same name")
            rels.append({"name": m.group(1), "attrs": attrs})
            continue
        errors.append(f"'{line}': expected 'relation(#key, *mandatory, optional)' or 'r[a] ⊆ s[b]'")
    by = {r["name"]: {a["n"] for a in r["attrs"]} for r in rels}
    for f in fks:
        where = f"{f['from']}[{', '.join(f['cols'])}] ⊆ {f['to']}[{', '.join(f['tcols'])}]"
        for rel, cols in ((f["from"], f["cols"]), (f["to"], f["tcols"])):
            if rel not in by:
                errors.append(f"{where}: unknown relation '{rel}'")
            else:
                for c in cols:
                    if c not in by[rel]:
                        errors.append(f"{where}: relation '{rel}' has no attribute '{c}'")
        if len(f["cols"]) != len(f["tcols"]) or not f["cols"]:
            errors.append(f"{where}: both sides must have the same number of attributes")
        target = next((r for r in rels if r["name"] == f["to"]), None)
        if target and set(f["tcols"]) != {a["n"] for a in target["attrs"] if a["key"]}:
            errors.append(f"{where}: a foreign key must reference the (whole) key of '{f['to']}'")
    return {"relations": rels, "fks": fks}, errors


def to_html(schema: dict) -> str:
    fk_cols = {(f["from"], c) for f in schema["fks"] for c in f["cols"]}
    lines = []
    for r in schema["relations"]:
        parts: list[str] = []
        attrs = r["attrs"]
        i = 0
        while i < len(attrs):
            a = attrs[i]
            if a["key"]:                       # a run of key attributes = one underline
                j = i
                while j < len(attrs) and attrs[j]["key"]:
                    j += 1
                run = ", ".join(_attr_html(r["name"], x, fk_cols) for x in attrs[i:j])
                parts.append(f'<span class="rs-key">{run}</span>')
                i = j
            else:
                parts.append(_attr_html(r["name"], a, fk_cols))
                i += 1
        lines.append(f'<div><span class="rs-rel">{html.escape(r["name"])}</span>({", ".join(parts)})</div>')
    if schema["fks"]:
        lines.append('<div class="rs-gap"></div>')
    for f in schema["fks"]:
        lines.append(f'<div class="rs-fk">{html.escape(f["from"])}[{html.escape(", ".join(f["cols"]))}] ⊆ '
                     f'{html.escape(f["to"])}[{html.escape(", ".join(f["tcols"]))}]</div>')
    return f'<div class="relschema">{"".join(lines)}</div>'


def _attr_html(rel: str, a: dict, fk_cols: set) -> str:
    star = '<span class="rs-star">*</span>' if a["req"] and not a["key"] else ""
    cls = ' class="rs-fkattr"' if (rel, a["n"]) in fk_cols else ""
    return f"{star}<span{cls}>{html.escape(a['n'])}</span>"


def block_html(text: str) -> str:
    schema, errors = parse(text)
    if errors:
        return f'<pre class="cm-missing">{html.escape(text)}\n! {html.escape("; ".join(errors))}</pre>'
    return to_html(schema)


def check_texts(value: Any, errors: list[str], where: str = "") -> None:
    """Report errors of the ```relschema blocks anywhere in a raw topic."""
    if isinstance(value, dict):
        for k, v in value.items():
            check_texts(v, errors, f"{where}.{k}" if where else str(k))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            check_texts(v, errors, f"{where}[{i}]")
    elif isinstance(value, str):
        for m in FENCE.finditer(value):
            for e in parse(m.group(1))[1]:
                errors.append(f"{where}: relschema: {e}")
