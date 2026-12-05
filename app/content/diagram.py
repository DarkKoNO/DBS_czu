"""Conceptual (E-R) diagrams of the content: parsing and validation of `diagrams:` in a topic YAML, and the
model that app/static/cm.js draws.

A text of the topic places a diagram with a line `{{er:<id>}}`. The loader rewrites it to
`{{er:<topic>/<id>|<lang>}}` in each language of the text (see `tag_texts`), and markdown.render replaces that
with the diagram element. Format: docs/CONTENT.md, "Konceptuální diagram".
"""
from __future__ import annotations

import html
import json
import re
from typing import Any

from . import relschema

NOTATIONS = ("barker", "ie", "uml", "chen")
CARDS = {"1:1": (False, False), "1:N": (False, True), "N:1": (True, False), "M:N": (True, True)}
ATTR_FLAGS = {"#", "*", "o", "U"}
REF = re.compile(r"\{\{er:([A-Za-z0-9_-]+)\}\}")
TAGGED = re.compile(r"\{\{er:([A-Za-z0-9_/-]+)\|(\w+)\}\}")

REGISTRY: dict[str, dict] = {}            # "<topic>/<id>" -> parsed diagram


def _name(value: Any, field: str, errors: list[str]) -> dict[str, str] | None:
    """A name: text (the same in both languages) or {cs: …, en: …}."""
    if isinstance(value, (str, int)) and str(value).strip():
        return {"cs": str(value), "en": str(value)}
    if isinstance(value, dict) and all(isinstance(value.get(k), str) and value[k].strip() for k in ("cs", "en")):
        return {"cs": value["cs"], "en": value["en"]}
    errors.append(f"{field}: must be a text or {{cs: …, en: …}}")
    return None


def _attr(value: Any, field: str, errors: list[str]) -> dict | None:
    """"# * id", "U * email", "o note", "* name": flags, then the name."""
    if isinstance(value, dict):                         # {cs: "# * jmeno", en: "# * name"}
        parts = {k: _attr(value.get(k), f"{field}.{k}", errors) for k in ("cs", "en")}
        if None in parts.values():
            return None
        if {k: v for k, v in parts["cs"].items() if k != "n"} != {k: v for k, v in parts["en"].items() if k != "n"}:
            errors.append(f"{field}: the flags must be the same in both languages")
        return {**parts["en"], "n": {"cs": parts["cs"]["n"]["cs"], "en": parts["en"]["n"]["en"]}}
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field}: an attribute is a text such as \"# * id\" or \"o note\"")
        return None
    words = value.split()
    flags = []
    while words and words[0] in ATTR_FLAGS:
        flags.append(words.pop(0))
    if len(words) != 1:
        errors.append(f"{field}: '{value}' – flags (# * o U) and one attribute name expected")
        return None
    if "*" in flags and "o" in flags:
        errors.append(f"{field}: '{value}' – an attribute cannot be both mandatory (*) and optional (o)")
    if "#" in flags and "o" in flags:
        errors.append(f"{field}: '{value}' – an identifier (#) is always mandatory")
    if not ({"*", "o", "#"} & set(flags)):
        errors.append(f"{field}: '{value}' – say whether the attribute is mandatory (*) or optional (o)")
    return {"n": {"cs": words[0], "en": words[0]}, "id": "#" in flags, "req": "*" in flags or "#" in flags,
            "uq": "U" in flags}


def _entity(d: Any, field: str, errors: list[str], depth: int = 0) -> dict | None:
    if not isinstance(d, dict):
        errors.append(f"{field}: an entity must be a mapping (name, attrs, at, subtypes)")
        return None
    unknown = set(d) - {"name", "attrs", "at", "subtypes"}
    if unknown:
        errors.append(f"{field}: unknown keys {sorted(unknown)}")
    name = _name(d.get("name"), f"{field}.name", errors)
    attrs_raw = d.get("attrs") or []
    if not isinstance(attrs_raw, list):
        errors.append(f"{field}.attrs: must be a list")
        attrs_raw = []
    attrs = [a for i, v in enumerate(attrs_raw) if (a := _attr(v, f"{field}.attrs[{i}]", errors))]
    at = d.get("at")
    if at is not None and not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, (int, float)) for v in at)):
        errors.append(f"{field}.at: must be [x, y]")
        at = None
    if at is not None and depth:
        errors.append(f"{field}.at: a subtype is placed inside its supertype, it has no position")
        at = None
    subs = []
    for i, s in enumerate(d.get("subtypes") or []):
        e = _entity(s, f"{field}.subtypes[{i}]", errors, depth + 1)
        if e:
            subs.append(e)
    if name is None:
        return None
    return {"key": name["en"], "name": name, "attrs": attrs, "at": at, "subtypes": subs}


def _all_entities(entities: list[dict]):
    for e in entities:
        yield e
        yield from _all_entities(e["subtypes"])


def _pair(value: Any, field: str, errors: list[str], default: list) -> list:
    if value is None:
        return default
    if not (isinstance(value, list) and len(value) == 2):
        errors.append(f"{field}: must be a list of two values (one per end)")
        return default
    return value


def parse(d: Any, where: str, errors: list[str]) -> dict | None:
    """Validate one diagram (`diagrams.<id>` of a topic) and return its normalized form."""
    if not isinstance(d, dict):
        errors.append(f"{where}: a diagram must be a mapping (entities, relationships, …)")
        return None
    if d.get("notation") == "relational":
        return _parse_relational(d, where, errors)
    unknown = set(d) - {"caption", "notation", "entities", "relationships", "arcs"}
    if unknown:
        errors.append(f"{where}: unknown keys {sorted(unknown)}")
    notation = str(d.get("notation") or "barker")
    if notation not in NOTATIONS:
        errors.append(f"{where}.notation: must be one of {list(NOTATIONS)}")
        notation = "barker"
    caption = _name(d["caption"], f"{where}.caption", errors) if d.get("caption") is not None else None
    entities = [e for i, v in enumerate(d.get("entities") or []) if (e := _entity(v, f"{where}.entities[{i}]", errors))]
    if not entities:
        errors.append(f"{where}: a diagram needs at least one entity")
    known: dict[str, dict] = {}
    for e in _all_entities(entities):
        if e["key"] in known:
            errors.append(f"{where}: entity '{e['key']}' is defined twice")
        known[e["key"]] = e
    if notation != "barker" and any(e["subtypes"] for e in entities):
        errors.append(f"{where}: subtypes (ISA) are drawn only in the notation 'barker'")

    rels, ids = [], set()
    for i, r in enumerate(d.get("relationships") or []):
        f = f"{where}.relationships[{i}]"
        if not isinstance(r, dict):
            errors.append(f"{f}: a relationship must be a mapping (ends, card, …)")
            continue
        unknown = set(r) - {"id", "ends", "card", "mandatory", "labels", "name", "identifying"}
        if unknown:
            errors.append(f"{f}: unknown keys {sorted(unknown)}")
        ends = r.get("ends")
        if not (isinstance(ends, list) and len(ends) == 2 and all(isinstance(x, str) for x in ends)):
            errors.append(f"{f}.ends: must be [Entity, Entity]")
            continue
        for x in ends:
            if x not in known:
                errors.append(f"{f}.ends: unknown entity '{x}'")
        card = r.get("card")
        if isinstance(card, int):
            errors.append(f"{f}.card: put the cardinality in quotes (\"1:1\"); YAML reads 1:1 as a number")
            card = None
        if card not in CARDS:
            if card is not None:
                errors.append(f"{f}.card: must be one of {list(CARDS)}")
            card = card if card in CARDS else "1:N"
        mand = _pair(r.get("mandatory"), f"{f}.mandatory", errors, [False, False])
        if not all(isinstance(v, bool) for v in mand):
            errors.append(f"{f}.mandatory: values must be yes / no")
            mand = [False, False]
        labels = _pair(r.get("labels"), f"{f}.labels", errors, [None, None])
        labels = [_name(v, f"{f}.labels", errors) if v is not None else None for v in labels]
        name = _name(r["name"], f"{f}.name", errors) if r.get("name") is not None else None
        ident = r.get("identifying")
        side = ""
        if ident is not None:
            if ident not in ends or ends[0] == ends[1]:
                errors.append(f"{f}.identifying: must be one of the ends (the weak entity)")
            else:
                side = "a" if ident == ends[0] else "b"
                many_a, many_b = CARDS[card]
                if (side == "a" and many_b) or (side == "b" and many_a):
                    errors.append(f"{f}.identifying: the weak entity must be on the 'N' (or '1:1') side")
                if not mand[0 if side == "a" else 1]:
                    errors.append(f"{f}.identifying: a weak entity always takes part in the relationship "
                                  "(mandatory: yes on its end)")
        if notation == "chen" and ends[0] == ends[1]:
            errors.append(f"{f}: a recursive relationship is not drawn in the notation 'chen'")
        rid = str(r.get("id") or f"r{i + 1}")
        if rid in ids:
            errors.append(f"{f}.id: '{rid}' is used twice")
        ids.add(rid)
        a_many, b_many = CARDS[card]
        rels.append({"id": rid, "a": ends[0], "b": ends[1], "aMany": a_many, "bMany": b_many,
                     "aReq": bool(mand[0]), "bReq": bool(mand[1]), "aLabel": labels[0], "bLabel": labels[1],
                     "label": name, "ident": side})

    arcs = []
    for i, a in enumerate(d.get("arcs") or []):
        f = f"{where}.arcs[{i}]"
        if notation != "barker":
            errors.append(f"{f}: an arc (XOR) is drawn only in the notation 'barker'")
            break
        if not (isinstance(a, list) and len(a) >= 2):
            errors.append(f"{f}: an arc is a list of at least two relationship ids")
            continue
        rs = [next((r for r in rels if r["id"] == x), None) for x in a]
        if None in rs:
            errors.append(f"{f}: unknown relationship id in {a}")
            continue
        if not ({rs[0]["a"], rs[0]["b"]} & set.intersection(*({r["a"], r["b"]} for r in rs))):
            errors.append(f"{f}: the relationships of an arc must share one entity")
            continue
        arcs.append([str(x) for x in a])
    return {"notation": notation, "caption": caption, "entities": entities, "rels": rels, "arcs": arcs}


def _parse_relational(d: dict, where: str, errors: list[str]) -> dict | None:
    """`notation: relational`: a relational schema in the notation of the course (relschema.py), shown as the
    text and as a picture of tables in the notation of Data Modeler (erd.js, mode "static").

        schema: |                 # relschema text: rel(#key, *mandatory, optional), r[a] ⊆ s[b]
        unique: [car.emp_id]      # UNIQUE columns (not written in the text; the line becomes 1:1)
        at: {employee: [0, 0]}    # positions of the tables (missing ones are placed automatically)
        text: false               # only the picture (default: text and picture side by side)
    """
    unknown = set(d) - {"caption", "notation", "schema", "unique", "at", "text"}
    if unknown:
        errors.append(f"{where}: unknown keys {sorted(unknown)}")
    caption = _name(d["caption"], f"{where}.caption", errors) if d.get("caption") is not None else None
    if not isinstance(d.get("schema"), str):
        errors.append(f"{where}.schema: the relational schema as text is required")
        return None
    schema, errs = relschema.parse(d["schema"])
    errors.extend(f"{where}.schema: {e}" for e in errs)
    if not schema["relations"]:
        errors.append(f"{where}.schema: no relation")
    cols = {(r["name"], a["n"]) for r in schema["relations"] for a in r["attrs"]}
    unique = set()
    for u in d.get("unique") or []:
        rel, _, col = str(u).partition(".")
        if (rel, col) not in cols:
            errors.append(f"{where}.unique: unknown column '{u}' (write relation.attribute)")
        unique.add((rel, col))
    at = d.get("at") or {}
    if not isinstance(at, dict):
        errors.append(f"{where}.at: must be a mapping {{relation: [x, y]}}")
        at = {}
    names = {r["name"] for r in schema["relations"]}
    pos = {}
    for k, v in at.items():
        if k not in names:
            errors.append(f"{where}.at: unknown relation '{k}'")
        elif not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)):
            errors.append(f"{where}.at.{k}: must be [x, y]")
        else:
            pos[k] = [int(v[0]), int(v[1])]
    return {"notation": "relational", "caption": caption, "schema": schema, "unique": sorted(unique),
            "pos": pos, "text": d.get("text", True) is not False}


def relational_model(d: dict) -> dict:
    """The model for erd.js (the same as the data model of a database, app/ui/erd.py, but without a database)."""
    schema, unique = d["schema"], {tuple(u) for u in d["unique"]}
    fk_of = {(f["from"], c): [f["to"], tc] for f in schema["fks"] for c, tc in zip(f["cols"], f["tcols"])}
    tables, fks = [], []
    for r in schema["relations"]:
        tables.append({"name": r["name"], "view": False,
                       "cols": [{"n": a["n"], "t": "", "pk": a["key"], "nn": a["req"],
                                 "uq": (r["name"], a["n"]) in unique, "fk": fk_of.get((r["name"], a["n"]))}
                                for a in r["attrs"]]})
    for f in schema["fks"]:
        child = next(r for r in schema["relations"] if r["name"] == f["from"])
        pk = {a["n"] for a in child["attrs"] if a["key"]}
        req = {a["n"] for a in child["attrs"] if a["req"]}
        fks.append({"from": f["from"], "col": f["cols"][0], "to": f["to"], "tcol": f["tcols"][0],
                    "parentMin1": set(f["cols"]) <= req,
                    "childMax1": (bool(pk) and set(f["cols"]) == pk)
                    or (len(f["cols"]) == 1 and (f["from"], f["cols"][0]) in unique),
                    "ident": bool(set(f["cols"]) & pk)})
    return {"key": "", "mode": "static", "hl": [], "tables": tables, "fks": fks,
            "defaults": d["pos"], "pos": d["pos"], "custom": False}


def parse_all(value: Any, topic_id: str, errors: list[str]) -> dict[str, dict]:
    """`diagrams:` of a topic -> {id: diagram}; registers them for markdown.render."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        errors.append("diagrams: must be a mapping {id: diagram}")
        return {}
    out = {}
    for did, d in value.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]+", str(did)):
            errors.append(f"diagrams: id '{did}' may contain only letters, digits, - and _")
            continue
        p = parse(d, f"diagrams.{did}", errors)
        if p:
            out[str(did)] = p
            REGISTRY[f"{topic_id}/{did}"] = p
    return out


def tag_texts(value: Any, topic_id: str, known: set[str], errors: list[str], where: str = "") -> Any:
    """Rewrite {{er:id}} in every bilingual text of the raw topic to {{er:topic/id|lang}} (the language is
    known only here). Unknown ids are reported."""
    if isinstance(value, dict):
        if value and set(value) <= {"cs", "en"} and all(isinstance(v, str) for v in value.values()):
            out = {}
            for lang, text in value.items():
                def sub(m: re.Match, lang=lang) -> str:
                    if m.group(1) not in known:
                        errors.append(f"{where or 'text'}: unknown diagram '{m.group(1)}' in {{{{er:…}}}}")
                    return f"{{{{er:{topic_id}/{m.group(1)}|{lang}}}}}"
                out[lang] = REF.sub(sub, text)
            return out
        return {k: tag_texts(v, topic_id, known, errors, f"{where}.{k}" if where else str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [tag_texts(v, topic_id, known, errors, f"{where}[{i}]") for i, v in enumerate(value)]
    if isinstance(value, str) and REF.search(value):
        errors.append(f"{where}: a diagram {{{{er:…}}}} can be used only in a text with both languages {{cs, en}}")
    return value


def model(diagram: dict, lang: str) -> dict:
    """The JSON for cm.js in one language."""
    from .. import i18n

    def tr(v):
        return v[lang] if isinstance(v, dict) else v

    def ent(e):
        return {"key": e["key"], "name": tr(e["name"]), "at": e["at"],
                "attrs": [{**a, "n": tr(a["n"])} for a in e["attrs"]],
                "subtypes": [ent(s) for s in e["subtypes"]]}

    names = {e["key"]: tr(e["name"]) for e in _all_entities(diagram["entities"])}
    return {
        "notation": diagram["notation"],
        "caption": tr(diagram["caption"]) if diagram["caption"] else "",
        "entities": [ent(e) for e in diagram["entities"]],
        "rels": [{**r, "a": names.get(r["a"], r["a"]), "b": names.get(r["b"], r["b"]),
                  "aLabel": tr(r["aLabel"]) if r["aLabel"] else "", "bLabel": tr(r["bLabel"]) if r["bLabel"] else "",
                  "label": tr(r["label"]) if r["label"] else ""} for r in diagram["rels"]],
        "arcs": diagram["arcs"],
        "zoomTitle": i18n.t("er.zoom", lang),
        "copyTitle": i18n.t("er.copy_positions", lang),
    }


def diagram_html(ref: str, lang: str) -> str:
    d = REGISTRY.get(ref)
    if d is None:
        return f'<div class="cm-missing">[diagram {html.escape(ref)}]</div>'
    if d["notation"] == "relational":
        data = html.escape(json.dumps(relational_model(d), ensure_ascii=False), quote=True)
        data = data.replace("[", "&#91;").replace("]", "&#93;")
        text = relschema.to_html(d["schema"]) if d["text"] else ""
        cap = f'<div class="cm-caption">{html.escape(d["caption"][lang])}</div>' if d["caption"] else ""
        big = len(d["schema"]["relations"]) > 4             # a large schema: the picture below the text
        return (f'<div class="rs-fig{" rs-fig-stack" if big else ""}">{text}'
                f'<div class="rs-pic"><div class="erd-host" data-model="{data}"></div>{cap}</div></div>')
    data = html.escape(json.dumps(model(d, lang), ensure_ascii=False), quote=True)
    # brackets as entities: "[[" (XOR arcs) must not be read as a table link [[name]] of the markdown
    data = data.replace("[", "&#91;").replace("]", "&#93;")
    return f'<div class="cm-host" data-model="{data}"></div>'
