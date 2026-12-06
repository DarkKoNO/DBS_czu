"""Validation of all content YAML files and UI translations."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from app import i18n
from app.content.loader import load_topic
from app.content.markdown import render
from app.db.engine import SAMPLE_TABLES

ROOT = Path(__file__).resolve().parent.parent
MENU_SPEC = ["how-to-use", "what-is-sql", "sample-db", "syntax", "data-types", "null", "processing-order",
             "ra-to-sql", "select-from", "distinct", "where", "predicates", "order-by", "limit", "join-inner",
             "join-outer", "aggregates", "group-by", "subqueries", "quantifiers", "division", "set-operations",
             "expressions", "cte", "insert", "update", "delete", "upsert", "create-table", "constraints",
             "foreign-keys", "alter-table", "drop", "views", "indexes", "commit-rollback", "savepoint",
             "autocommit", "users-roles", "grant-revoke", "dcl-setup", "catalog", "all-exercises", "mixed-test",
             "cheat-sheet", "dialects", "playground", "settings"]
STEP1_TOPICS = ["how-to-use", "what-is-sql", "sample-db", "syntax", "data-types", "null", "processing-order",
                "ra-to-sql", "select-from", "distinct"]


def test_no_content_errors(content):
    assert content.errors == []


def test_menu_has_all_items_of_spec(content):
    """The SQL pages of the original specification are all there, in the same order (now spread over sections)."""
    ids = [it.id for g in content.groups for it in g.items]
    assert [i for i in ids if i in MENU_SPEC] == MENU_SPEC
    sql = [it.id for s in content.sections if s.id == "sql" for g in s.groups for it in g.items]
    extra = {"sql-hospital"}   # pages added after the specification (Lab 6)
    assert [i for i in sql if i not in extra] == [i for i in MENU_SPEC
                                                  if i not in ("how-to-use", "playground", "settings")]


def test_menu_sections(content):
    assert [s.id for s in content.sections] == ["dbs", "ra", "sql", "advanced", "tools"]
    for s in content.sections:
        assert s.title.get("cs") and s.title.get("en"), s.id
        for g in s.groups:
            assert g.section == s.id


def test_step1_topics_are_ready(content):
    for tid in STEP1_TOPICS:
        _, item = content.item(tid)
        assert item.status == "ready", tid


def _texts(obj):
    """All localized text dicts inside a topic."""
    if isinstance(obj, dict):
        if set(obj) & {"en", "cs"} and all(isinstance(v, str) for v in obj.values()):
            yield obj
        else:
            for v in obj.values():
                yield from _texts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _texts(v)


def test_every_text_has_both_languages():
    for path in (ROOT / "content" / "topics").glob("*/*.yaml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        for text in _texts(data):
            assert "en" in text and "cs" in text, f"{path.name}: {text}"
    menu = yaml.safe_load((ROOT / "content" / "menu.yaml").read_text(encoding="utf-8"))
    for text in _texts(menu):
        assert "en" in text and "cs" in text, text


def test_table_links_exist(content):
    for topic in content.topics.values():
        from app.content import diagram           # {{er:id}} is tagged with the language by the loader
        raw = diagram.tag_texts(yaml.safe_load(topic.file.read_text(encoding="utf-8")), topic.id, set(topic.diagrams), [])
        for text in _texts(raw):
            for value in text.values():
                for name in re.findall(r"\[\[(\w+)\]\]", value):
                    assert name in SAMPLE_TABLES, f"{topic.id}: [[{name}]]"


def test_markdown_renders(content):
    for topic in content.topics.values():
        from app.content import diagram           # {{er:id}} is tagged with the language by the loader
        raw = diagram.tag_texts(yaml.safe_load(topic.file.read_text(encoding="utf-8")), topic.id, set(topic.diagrams), [])
        for text in _texts(raw):
            for value in text.values():
                html = render(value)
                assert "{{" not in html and "[[" not in html, (topic.id, value[:60])


def test_i18n_keys_match():
    langs = i18n.languages()
    assert {"cs", "en"} <= set(langs)
    keys = {lang: set(i18n._load(lang)) for lang in langs}
    for lang in langs:
        assert keys[lang] == keys["en"], f"{lang}: {keys[lang] ^ keys['en']}"


def test_i18n_keys_used_in_code_exist():
    code = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "app").rglob("*.py"))
    used = set(re.findall(r"""\bt\(["']([a-z_]+\.[a-z_.]+)["']""", code))
    known = set(i18n._load("en"))
    assert used - known == set()


def test_validation_reports_errors(tmp_path):
    bad = tmp_path / "dql" / "broken.yaml"
    bad.parent.mkdir()
    bad.write_text("id: broken\ngroup: dql\ntitle: x\ntables: [nonexistent]\n"
                   "examples:\n  - id: e1\n    task: t\n    sql: SELECT 1\n    result: {highlight: [{bogus: 1}]}\n",
                   encoding="utf-8")
    topic = load_topic(bad, set(SAMPLE_TABLES))
    assert any("unknown table" in e for e in topic.errors)
    assert any("unknown highlight rule" in e for e in topic.errors)
    bad.write_text("id: [unclosed\n", encoding="utf-8")
    assert load_topic(bad, set(SAMPLE_TABLES)).errors


OVERVIEW = "overview: {what: a, why: b, when: c}\n"


def _errors(tmp_path, body: str, group: str = "dql") -> list[str]:
    path = tmp_path / group / "t.yaml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"id: t\ngroup: {group}\ntitle: x\n" + body, encoding="utf-8")
    return load_topic(path, set(SAMPLE_TABLES)).errors


def test_valid_minimal_topic(tmp_path):
    assert _errors(tmp_path, OVERVIEW) == []


def test_overview_required_except_start_pages(tmp_path):
    assert any("overview" in e for e in _errors(tmp_path, ""))
    assert any("overview.when" in e for e in _errors(tmp_path, "overview: {what: a, why: b}\n"))
    assert _errors(tmp_path, "", group="start") == []


def test_empty_texts_are_errors(tmp_path):
    body = OVERVIEW + ("boxes:\n  - {type: tip, text: {en: '', cs: ' '}}\n"
                       "after: {en: '**  **', cs: x}\n"
                       "examples:\n  - id: e1\n    task: t\n    sql: SELECT 1\n    intro: {en: '', cs: ''}\n")
    errors = _errors(tmp_path, body)
    assert any("boxes[0].text" in e and "(en)" in e for e in errors)
    assert any("boxes[0].text" in e and "(cs)" in e for e in errors)
    assert any("'after' (en)" in e for e in errors)
    assert any(".intro" in e for e in errors)


def test_example_intro_must_not_contain_heading(tmp_path):
    ex = "examples:\n  - id: e1\n    task: t\n    sql: SELECT 1\n    intro: {en: \"text\\n\\n## Heading\", cs: x}\n"
    assert any("title:" in e for e in _errors(tmp_path, OVERVIEW + ex))
    ok = "examples:\n  - id: e1\n    title: Heading\n    task: t\n    sql: SELECT 1\n    intro: text\n"
    assert _errors(tmp_path, OVERVIEW + ok) == []


def test_highlight_needs_legend(tmp_path):
    rule = "result: {highlight: [{cells: {column: a, color: yellow}}]"
    body = OVERVIEW + f"examples:\n  - id: e1\n    task: t\n    sql: SELECT 1 AS a\n    {rule}}}\n"
    assert any("legend" in e for e in _errors(tmp_path, body))
    body = OVERVIEW + f"examples:\n  - id: e1\n    task: t\n    sql: SELECT 1 AS a\n    {rule}, legend: why}}\n"
    assert _errors(tmp_path, body) == []


def test_every_highlighted_table_has_legend(content):
    for topic in content.topics.values():
        for ex in topic.examples:
            for spec in (ex.source, ex.result):
                if spec is not None and spec.highlight:
                    assert spec.legend, (topic.id, ex.id)


FINISHED_SECTIONS = {"ra", "sql", "tools"}     # "dbs" and "advanced" are being prepared


def test_every_menu_item_is_finished(content):
    """No page of a finished section shows "coming soon": each item is a topic or a special page."""
    for s in content.sections:
        if s.id not in FINISHED_SECTIONS:
            continue
        for g in s.groups:
            for it in g.items:
                assert it.status in ("ready", "page"), (g.id, it.id, it.status)


def test_about_page_is_last_and_changelog_matches_version(content):
    """The About page closes the menu; both changelogs start with the current version (app.__version__)."""
    import re as _re
    from app import __version__
    ids = [it.id for g in content.groups for it in g.items]
    assert ids[-1] == "about"
    _, item = content.item("about")
    assert item.topic is not None and item.topic.changelog
    for name in ("CHANGELOG.md", "CHANGELOG.en.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        first = _re.search(r"^## (\S+)", text, _re.M)
        assert first and first.group(1) == __version__, f"{name}: newest entry must be {__version__}"
    from app.ui.topic_page import changelog_text
    for lang in ("cs", "en"):
        text = changelog_text(lang)
        assert f"## {__version__}" in text and not text.startswith("# ")
