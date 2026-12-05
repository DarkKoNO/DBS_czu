"""Conceptual (E-R) diagrams of the content: validation (app/content/diagram.py) and embedding in Markdown."""
import html
import json
import re

from app.content import diagram, markdown


def _parse(d):
    errors: list[str] = []
    return diagram.parse(d, "diagrams.x", errors), errors


BASE = {
    "entities": [
        {"name": "Cinema", "at": [0, 0], "attrs": ["# * c_name", "U * address", "o web"]},
        {"name": "Movie", "attrs": ["# * m_name"]},
    ],
    "relationships": [
        {"ends": ["Cinema", "Movie"], "card": "1:N", "mandatory": [False, True], "name": "has_at_program"},
    ],
}


def test_valid_diagram():
    d, errors = _parse(BASE)
    assert errors == []
    c = d["entities"][0]
    assert [a["n"]["en"] for a in c["attrs"]] == ["c_name", "address", "web"]
    assert c["attrs"][0] == {"n": {"cs": "c_name", "en": "c_name"}, "id": True, "req": True, "uq": False}
    assert c["attrs"][1]["uq"] and c["attrs"][1]["req"] and not c["attrs"][2]["req"]
    r = d["rels"][0]
    assert (r["aMany"], r["bMany"], r["aReq"], r["bReq"]) == (False, True, False, True)


def test_attribute_flags_are_checked():
    for bad in ["name", "* o name", "# o id", "* two words"]:
        _, errors = _parse({**BASE, "entities": [{"name": "A", "attrs": [bad]}], "relationships": []})
        assert errors, bad


def test_cardinality_must_be_quoted():
    # YAML 1.1 reads 1:1 as the number 61
    _, errors = _parse({**BASE, "relationships": [{"ends": ["Cinema", "Movie"], "card": 61}]})
    assert any("quotes" in e for e in errors)


def test_relationship_errors():
    cases = [
        {"ends": ["Cinema", "Nothing"], "card": "1:N"},                                        # unknown entity
        {"ends": ["Cinema", "Movie"], "card": "1:X"},                                          # cardinality
        {"ends": ["Cinema", "Movie"], "card": "1:N", "identifying": "Cinema",
         "mandatory": [True, True]},                                                           # weak on the 1 side
        {"ends": ["Cinema", "Movie"], "card": "1:N", "identifying": "Movie"},                  # weak not mandatory
        {"ends": ["Cinema", "Movie"], "card": "1:N", "mandatory": [True]},                    # one value
    ]
    for r in cases:
        _, errors = _parse({**BASE, "relationships": [r]})
        assert errors, r


def test_identifying_side():
    d, errors = _parse({**BASE, "relationships": [
        {"ends": ["Cinema", "Movie"], "card": "1:N", "mandatory": [False, True], "identifying": "Movie"}]})
    assert errors == [] and d["rels"][0]["ident"] == "b"


def test_isa_and_arc_only_in_barker():
    isa = {"entities": [{"name": "Movie", "attrs": ["# * id"], "subtypes": [{"name": "Cartoon", "attrs": ["* studio"]}]}]}
    assert _parse(isa)[1] == []
    assert _parse({**isa, "notation": "chen"})[1]
    arc = {"entities": [{"name": "A", "attrs": ["# * id"]}, {"name": "B", "attrs": ["# * id"]}, {"name": "C", "attrs": ["# * id"]}],
           "relationships": [{"id": "x", "ends": ["A", "B"], "card": "1:1"}, {"id": "y", "ends": ["A", "C"], "card": "1:1"}],
           "arcs": [["x", "y"]]}
    assert _parse(arc)[1] == []
    assert _parse({**arc, "notation": "ie"})[1]
    no_common = {**arc, "relationships": [{"id": "x", "ends": ["A", "B"], "card": "1:1"},
                                          {"id": "y", "ends": ["B", "C"], "card": "1:1"},
                                          {"id": "z", "ends": ["C", "A"], "card": "1:1"}], "arcs": [["x", "y", "z"]]}
    assert _parse(no_common)[1]


def test_texts_are_tagged_and_rendered():
    errors: list[str] = []
    diagram.parse_all({"cm": BASE}, "t-test", errors)
    raw = {"theory": {"cs": "Text\n\n{{er:cm}}\n", "en": "Text\n\n{{er:cm}}\n"}, "x": {"cs": "{{er:nope}}", "en": "a"}}
    tagged = diagram.tag_texts(raw, "t-test", {"cm"}, errors)
    assert tagged["theory"]["cs"].strip().endswith("{{er:t-test/cm|cs}}")
    assert any("nope" in e for e in errors)
    out = markdown.render(tagged["theory"]["en"])
    m = re.search(r'class="cm-host" data-model="([^"]*)"', out)
    assert m
    model = json.loads(html.unescape(m.group(1)))
    assert [e["name"] for e in model["entities"]] == ["Cinema", "Movie"] and model["notation"] == "barker"
    assert markdown.plain_text(tagged["theory"]["en"]).strip() == "Text"


def test_er_model_page_has_diagrams():
    from app.content.loader import load_content
    c = load_content()
    topic = next(t for t in c.topics.values() if t.id == "er-model")
    assert not topic.errors
    assert {"barker", "ie", "uml", "chen"} <= {d["notation"] for d in topic.diagrams.values()}
    assert len([e for e in topic.exercises if e.type == "quiz"]) >= 5


def test_arc_brackets_do_not_look_like_a_table_link():
    errors: list[str] = []
    arc = {"entities": [{"name": "A", "attrs": ["# * id"]}, {"name": "B", "attrs": ["# * id"]}, {"name": "C", "attrs": ["# * id"]}],
           "relationships": [{"id": "x", "ends": ["A", "B"], "card": "1:1"}, {"id": "y", "ends": ["A", "C"], "card": "1:1"}],
           "arcs": [["x", "y"]]}
    diagram.parse_all({"arc": arc}, "t-arc", errors)
    out = markdown.render("{{er:t-arc/arc|en}}")
    assert errors == [] and "[[" not in out
    m = re.search(r'data-model="([^"]*)"', out)
    assert json.loads(html.unescape(m.group(1)))["arcs"] == [["x", "y"]]


def test_phase4_pages_have_diagrams_and_quizzes():
    from app.content.loader import load_content
    c = load_content()
    for tid in ("er-cardinality", "er-weak-isa"):
        topic = next(t for t in c.topics.values() if t.id == tid)
        assert not topic.errors, tid
        assert len(topic.diagrams) >= 8, tid
        assert len([e for e in topic.exercises if e.type == "quiz"]) >= 5, tid
