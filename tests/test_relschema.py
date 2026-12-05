"""Textual relational schema (app/content/relschema.py) and diagrams with notation: relational."""
import html
import json
import re

from app.content import diagram, markdown, relschema

SCHEMA = """
employee(#emp_id, *emp_name, address)
car(#car_id, *type, model, *emp_id)
car[emp_id] ⊆ employee[emp_id]
"""


def test_parse():
    s, errors = relschema.parse(SCHEMA)
    assert errors == []
    emp, car = s["relations"]
    assert emp["attrs"][0] == {"n": "emp_id", "key": True, "req": True}
    assert [a["req"] for a in car["attrs"]] == [True, True, False, True]
    assert s["fks"] == [{"from": "car", "cols": ["emp_id"], "to": "employee", "tcols": ["emp_id"]}]


def test_composite_key_is_underlined_together():
    s, errors = relschema.parse("show(#show_date, #cinema_id, #movie_id, price)")
    assert errors == []
    out = relschema.to_html(s)
    assert out.count('class="rs-key"') == 1
    assert '<span class="rs-key"><span>show_date</span>, <span>cinema_id</span>, <span>movie_id</span></span>, ' in out


def test_mandatory_star_only_outside_the_key():
    out = relschema.to_html(relschema.parse(SCHEMA)[0])
    assert out.count('class="rs-star"') == 3          # emp_name, type, emp_id; not the keys emp_id, car_id
    assert 'rs-fkattr">emp_id' in out


def test_errors():
    cases = [
        "car(#id, **x)",                                  # bad attribute
        "car(#id)\ncar[x] ⊆ employee[id]",                # unknown relation and attribute
        "a(#x, #y)\nb(#z, x)\nb[x] ⊆ a[x]",               # not the whole key
        "a(#x)\nb(#z, x)\nb[x, z] ⊆ a[x]",                # different counts
        "a(#x, x)",                                       # the same attribute twice
        "a(#x, y, #z)",                                   # the key not underlined as a whole
        "hello",                                          # not a schema line
    ]
    for c in cases:
        assert relschema.parse(c)[1], c


def test_markdown_block():
    out = markdown.render("Text\n\n```relschema\n" + SCHEMA + "```\n")
    assert '<div class="relschema">' in out and "⊆" in out


def test_relational_diagram():
    errors: list[str] = []
    d = diagram.parse({"notation": "relational", "schema": SCHEMA, "unique": ["car.emp_id"],
                       "at": {"employee": [0, 0], "car": [300, 0]}}, "diagrams.x", errors)
    assert errors == []
    m = diagram.relational_model(d)
    assert m["mode"] == "static"
    fk = m["fks"][0]
    assert fk["parentMin1"] and fk["childMax1"] and not fk["ident"]
    diagram.REGISTRY["t/x"] = d
    out = diagram.diagram_html("t/x", "cs")
    assert 'class="relschema"' in out and 'class="erd-host"' in out
    data = html.unescape(re.search(r'data-model="([^"]*)"', out).group(1))
    assert json.loads(data)["tables"][1]["cols"][3]["uq"] is True


def test_relational_diagram_errors():
    for bad in [{"schema": "a(#x)", "unique": ["a.y"]}, {"schema": "a(#x)", "at": {"b": [0, 0]}}, {"unique": []},
                {"schema": "a(#x)", "entities": []}]:
        errors: list[str] = []
        diagram.parse({"notation": "relational", **bad}, "diagrams.x", errors)
        assert errors, bad
