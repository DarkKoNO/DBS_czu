"""Load and validate content/menu.yaml and content/topics/<group>/<id>.yaml.

A broken topic file never stops the application: the topic gets `errors`
and the page shows them instead of the content.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from .. import highlight
from . import diagram, relschema
from .markdown import render as render_markdown
from ..db.engine import DATASETS, SAMPLE_TABLES
from .model import (Box, Content, Example, Exercise, Group, MenuItem, Overview, QuizOption, Section, SqliteVariant,
                    Step, StoredResult, TableSpec, Text, Topic, Variant)

ROOT = Path(__file__).resolve().parent.parent.parent
CONTENT_DIR = ROOT / "content"
BOX_TYPES = {"remember", "warning", "oracle", "tip", "idea", "why", "engine"}
ENGINES = {"sqlite", "postgres"}
LANGUAGES = {"sql", "ra"}
SPECIAL_PAGES = {"playground": "/playground", "ra-playground": "/playground?lang=ra", "settings": "/settings",
                 "all-exercises": "/practice/exercises", "mixed-test": "/practice/test"}
OVERVIEW_OPTIONAL_GROUPS = {"intro", "start", "practice", "about"}   # pages about the site itself or reference pages
_TAG = re.compile(r"<[^>]+>")


class ContentError(Exception):
    pass


def _text(value: Any, field: str, errors: list[str], required: bool = False) -> Text | None:
    if value is None:
        if required:
            errors.append(f"missing field '{field}'")
        return None
    if isinstance(value, str):
        return {"en": value}
    if isinstance(value, dict) and all(isinstance(k, str) for k in value):
        return {k: ("" if v is None else str(v)) for k, v in value.items()}
    errors.append(f"field '{field}' must be text or {{en: ..., cs: ...}}")
    return None


def _visible(value: Text | None, field: str, errors: list[str]) -> Text | None:
    """Text that must not render to an empty element (in any of its languages)."""
    if value is None:
        return None
    if not value:
        errors.append(f"field '{field}' is empty")
    for lang, text in value.items():
        out = render_markdown(text)
        if not _TAG.sub("", out).strip() and "data-model=" not in out:      # a diagram alone is visible
            errors.append(f"field '{field}' ({lang}) is empty")
    return value


def _no_heading(value: Text | None, field: str, errors: list[str]) -> Text | None:
    """Headings inside an example would break the page structure; the card header has 'title:'."""
    for lang, text in (value or {}).items():
        if re.search(r"^\s*#", text, re.MULTILINE):
            errors.append(f"field '{field}' ({lang}) contains a heading – put it into the example's 'title:'")
    return value


def _engines(value: Any, field: str, errors: list[str]) -> list[str] | None:
    if value is None:
        return None
    if not isinstance(value, list) or not set(value) <= ENGINES:
        errors.append(f"field '{field}' must be a list from {sorted(ENGINES)}")
        return None
    return list(value)


def _boxes(value: Any, field: str, errors: list[str]) -> list[Box]:
    out = []
    for i, b in enumerate(value or []):
        where = f"{field}[{i}]"
        if not isinstance(b, dict):
            errors.append(f"{where} must be a mapping")
            continue
        if b.get("type") not in BOX_TYPES:
            errors.append(f"{where}.type must be one of {sorted(BOX_TYPES)}")
            continue
        text = _visible(_text(b.get("text"), f"{where}.text", errors, required=True), f"{where}.text", errors)
        out.append(Box(b["type"], text or {}, _text(b.get("title"), f"{where}.title", errors), b.get("engine")))
    return out


def _table_spec(value: Any, field: str, errors: list[str], need_sql: bool) -> TableSpec | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        errors.append(f"{field} must be a mapping")
        return None
    language = "ra" if "ra" in value else "sql"
    sql = value.get(language)
    if need_sql and not isinstance(sql, str):
        errors.append(f"missing field '{field}.sql' (or '{field}.ra')")
    for e in highlight.validate_rules(value.get("highlight")):
        errors.append(f"{field}.highlight: {e}")
    rules = list(value.get("highlight") or [])
    legend = _visible(_text(value.get("legend"), f"{field}.legend", errors), f"{field}.legend", errors)
    if rules and legend is None:
        errors.append(f"{field}: coloured rows/cells need a 'legend' that explains what the colour marks and why")
    return TableSpec(sql, _text(value.get("caption"), f"{field}.caption", errors), rules, legend, language)


def _stored(value: Any, field: str, errors: list[str]) -> StoredResult | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        errors.append(f"{field} must be a mapping")
        return None
    return StoredResult(list(value.get("columns") or []), [list(r) for r in value.get("rows") or []],
                        value.get("error"), value.get("message"))


SQLITE_KEYS = {"example": {"diff", "title", "task", "intro", "after", "sql", "result", "steps"},
               "exercise": {"diff", "task", "solution", "check_query", "hint", "note"}}


def _sqlite(value: Any, where: str, errors: list[str], kind: str) -> SqliteVariant | None:
    """The `sqlite:` block: what differs on SQLite (required text `diff`, cs + en) and the SQLite version."""
    if value is None:
        return None
    if not isinstance(value, dict):
        errors.append(f"{where} must be a mapping {{diff: {{cs, en}}, …}}")
        return None
    for key in sorted(set(value) - SQLITE_KEYS[kind]):
        errors.append(f"{where}: unknown field '{key}' (known: {', '.join(sorted(SQLITE_KEYS[kind]))})")
    diff = _visible(_text(value.get("diff"), f"{where}.diff", errors, required=True), f"{where}.diff", errors)
    if diff is not None and not {"cs", "en"} <= set(diff):
        errors.append(f"field '{where}.diff' needs both cs: and en:")
    for key in ("sql", "solution", "check_query"):
        if key in value and not isinstance(value[key], str):
            errors.append(f"{where}.{key} must be text (SQL)")
    txt = {k: _visible(_text(value.get(k), f"{where}.{k}", errors), f"{where}.{k}", errors)
           for k in ("title", "task", "intro", "after", "hint", "note")}
    return SqliteVariant(
        diff=diff or {}, **txt,
        sql=value.get("sql") if isinstance(value.get("sql"), str) else None,
        result=_table_spec(value.get("result"), f"{where}.result", errors, need_sql=False),
        steps=_steps(value.get("steps"), f"{where}.steps", errors),
        solution=value.get("solution") if isinstance(value.get("solution"), str) else None,
        check_query=value.get("check_query") if isinstance(value.get("check_query"), str) else None,
    )


def _example(d: Any, where: str, errors: list[str], language: str = "sql") -> Example | None:
    if not isinstance(d, dict):
        errors.append(f"{where} must be a mapping")
        return None
    if not d.get("id"):
        errors.append(f"{where}: missing field 'id'")
        return None
    w = f"{where} ({d['id']})"
    steps = _steps(d.get("steps"), f"{w}.steps", errors)
    if steps and "sql" not in d:
        d = {**d, "sql": "\n".join(f"-- session {st.session}\n{st.sql.strip()}" for st in steps)}
    if "ra" in d:
        language, d = "ra", {**d, "sql": d["ra"]}
    elif "sql" in d:
        language = "sql"
    if not isinstance(d.get("sql"), str):
        errors.append(f"{w}: missing field 'sql' (or 'ra')")
        return None
    layout = d.get("layout", "stacked")
    if layout not in ("stacked", "side-by-side"):
        errors.append(f"{w}: layout must be 'stacked' or 'side-by-side'")
    ex = Example(
        id=str(d["id"]),
        task=_text(d.get("task"), f"{w}.task", errors, required=True) or {},
        sql=d["sql"],
        source=_table_spec(d.get("source"), f"{w}.source", errors, need_sql=True),
        result=_table_spec(d.get("result"), f"{w}.result", errors, need_sql=False) or TableSpec(),
        layout=layout,
        title=_visible(_text(d.get("title"), f"{w}.title", errors), f"{w}.title", errors),
        intro=_no_heading(_visible(_text(d.get("intro"), f"{w}.intro", errors), f"{w}.intro", errors),
                          f"{w}.intro", errors),
        after=_visible(_text(d.get("after"), f"{w}.after", errors), f"{w}.after", errors),
        boxes=_boxes(d.get("boxes"), f"{w}.boxes", errors),
        engines=_engines(d.get("engines"), f"{w}.engines", errors),
        stored_result=_stored(d.get("stored_result"), f"{w}.stored_result", errors),
        expect_error=bool(d.get("expect_error", False)),
        show_result=bool(d.get("show_result", True)),
        doc_check=bool(d.get("doc_check", True)),
        steps=steps,
        language=language,
        show_steps=bool(d.get("show_steps", True)),
        variants=_variants(d.get("variants"), f"{w}.variants", errors),
        rows=d.get("rows") if isinstance(d.get("rows"), int) else None,
        sqlite=_sqlite(d.get("sqlite"), f"{w}.sqlite", errors, "example"),
    )
    if ex.variants and ex.language != "ra":
        errors.append(f"{w}: variants are only for relational algebra examples")
    replaced = ex.sqlite is not None and ex.sqlite.replaces
    if (ex.engines is not None and "sqlite" not in ex.engines and ex.stored_result is None
            and not ex.steps and ex.show_result and not replaced):
        errors.append(f"{w}: examples limited to {ex.engines} need 'stored_result' (or 'sqlite.sql') for SQLite")
    _check_sqlite(ex, w, errors)
    if ex.sqlite is not None and ex.sqlite.steps and not ex.steps:
        errors.append(f"{w}: sqlite.steps only for a scenario (an example with steps)")
    if ex.sqlite is not None and ex.sqlite.sql and ex.steps:
        errors.append(f"{w}: a scenario uses sqlite.steps, not sqlite.sql")
    return ex


def _check_sqlite(item: Any, w: str, errors: list[str]) -> None:
    """PostgreSQL is the main database: whatever runs only on one engine must say what differs on SQLite."""
    if item.engines in (["postgres"], ["sqlite"]) and item.sqlite is None:
        errors.append(f"{w}: limited to {item.engines} – describe the difference in 'sqlite: {{diff: …}}'")
    if item.sqlite is not None and item.sqlite.replaces and item.engines not in (None, ["postgres"]):
        errors.append(f"{w}: an own SQLite version (sqlite.sql / steps / solution) needs engines: [postgres] "
                      f"or no engines")


def _variants(value: Any, where: str, errors: list[str]) -> list[Variant]:
    out: list[Variant] = []
    for i, v in enumerate(value or []):
        if isinstance(v, str):
            v = {"ra": v}
        if not isinstance(v, dict) or not isinstance(v.get("ra"), str):
            errors.append(f"{where}[{i}]: expected 'ra: <expression>'")
            continue
        out.append(Variant(v["ra"], _visible(_text(v.get("note"), f"{where}[{i}].note", errors),
                                             f"{where}[{i}].note", errors)))
    return out


def _steps(value: Any, where: str, errors: list[str]) -> list[Step]:
    if value is None:
        return []
    if not isinstance(value, list) or not value:
        errors.append(f"{where} must be a non-empty list")
        return []
    out = []
    for i, d in enumerate(value):
        w = f"{where}[{i}]"
        if not isinstance(d, dict) or d.get("session") not in ("A", "B") or not isinstance(d.get("sql"), str):
            errors.append(f"{w}: needs session (A or B) and sql")
            continue
        out.append(Step(session=d["session"], sql=d["sql"].strip(),
                        note=_text(d.get("note"), f"{w}.note", errors),
                        expect_error=bool(d.get("expect_error", False))))
    return out


def _exercise(d: Any, where: str, errors: list[str], language: str = "sql") -> Exercise | None:
    if not isinstance(d, dict) or not d.get("id"):
        errors.append(f"{where}: missing field 'id'")
        return None
    w = f"{where} ({d['id']})"
    if d.get("type", "query") == "quiz":
        return _quiz(d, w, errors)
    if d.get("type", "query") != "query":
        errors.append(f"{w}: type must be 'query' or 'quiz'")
        return None
    if not isinstance(d.get("solution"), str):
        errors.append(f"{w}: missing field 'solution'")
        return None
    check = d.get("check", "unordered")
    if check not in ("ordered", "unordered"):
        errors.append(f"{w}: check must be 'ordered' or 'unordered'")
    ex = Exercise(
        id=str(d["id"]),
        task=_text(d.get("task"), f"{w}.task", errors, required=True) or {},
        solution=d["solution"],
        check=check,
        hint=_visible(_text(d.get("hint"), f"{w}.hint", errors), f"{w}.hint", errors),
        note=_visible(_text(d.get("note"), f"{w}.note", errors), f"{w}.note", errors),
        check_query=d.get("check_query"),
        engines=_engines(d.get("engines"), f"{w}.engines", errors),
        doc_check=bool(d.get("doc_check", True)),
        language=d.get("language", language) if d.get("language", language) in LANGUAGES else "sql",
        sqlite=_sqlite(d.get("sqlite"), f"{w}.sqlite", errors, "exercise"),
    )
    _check_sqlite(ex, w, errors)
    return ex


QUIZ_KEYS = {"id", "type", "question", "options", "explanation", "multiple", "shuffle", "hint"}


def _bilingual(value: Any, field: str, errors: list[str], required: bool = False) -> Text | None:
    """Quiz text: must be given in both languages (cs and en) and must not be empty."""
    text = _visible(_text(value, field, errors, required), field, errors)
    if text is not None and not {"cs", "en"} <= set(text):
        errors.append(f"field '{field}' needs both cs: and en:")
    return text


def _quiz(d: dict, w: str, errors: list[str]) -> Exercise | None:
    for key in sorted(set(d) - QUIZ_KEYS):
        errors.append(f"{w}: unknown field '{key}' in a quiz")
    raw = d.get("options")
    if not isinstance(raw, list) or len(raw) < 2:
        errors.append(f"{w}: a quiz needs 'options' – a list of at least 2 options")
        return None
    options = []
    for i, o in enumerate(raw):
        ow = f"{w}.options[{i}]"
        if not isinstance(o, dict) or "text" not in o:
            errors.append(f"{ow}: expected text: / correct: / why:")
            continue
        for key in sorted(set(o) - {"text", "correct", "why"}):
            errors.append(f"{ow}: unknown field '{key}'")
        options.append(QuizOption(text=_bilingual(o["text"], f"{ow}.text", errors, required=True) or {},
                                  correct=o.get("correct") is True,
                                  why=_bilingual(o.get("why"), f"{ow}.why", errors)))
    n_correct = sum(o.correct for o in options)
    if not n_correct:
        errors.append(f"{w}: no option is marked 'correct: true'")
    multiple = d.get("multiple", n_correct > 1)
    if not isinstance(multiple, bool):
        errors.append(f"{w}: multiple must be true or false")
        multiple = n_correct > 1
    if not multiple and n_correct > 1:
        errors.append(f"{w}: multiple: false, but {n_correct} options are correct")
    return Exercise(
        id=str(d["id"]),
        task=_bilingual(d.get("question"), f"{w}.question", errors, required=True) or {},
        solution="",
        hint=_bilingual(d.get("hint"), f"{w}.hint", errors),
        type="quiz",
        options=options,
        explanation=_bilingual(d.get("explanation"), f"{w}.explanation", errors),
        multiple=multiple,
        shuffle=bool(d.get("shuffle", True)),
    )


def _overview(value: Any, group: str, errors: list[str]) -> Overview | None:
    if value is None:
        if group not in OVERVIEW_OPTIONAL_GROUPS:
            errors.append("missing field 'overview' (what: / why: / when:) – every topic starts with it")
        return None
    if not isinstance(value, dict):
        errors.append("field 'overview' must be a mapping with what: / why: / when:")
        return None
    parts = {k: _visible(_text(value.get(k), f"overview.{k}", errors, required=True), f"overview.{k}", errors)
             for k in ("what", "why", "when")}
    if any(v is None for v in parts.values()):
        return None
    return Overview(**parts)


def load_topic(path: Path, known_tables: set[str]) -> Topic:
    errors: list[str] = []
    try:
        d = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, OSError) as e:
        return Topic(id=path.stem, group=path.parent.name, title={"en": path.stem}, file=path,
                     errors=[f"YAML syntax error: {e}"])
    if not isinstance(d, dict):
        return Topic(id=path.stem, group=path.parent.name, title={"en": path.stem}, file=path,
                     errors=["the file must contain a mapping (id: ..., title: ...)"])
    topic_id = str(d.get("id") or "")
    if not topic_id:
        errors.append("missing field 'id'")
        topic_id = path.stem
    elif topic_id != path.stem and path.stem != topic_id + "_":
        # "<id>_.yaml" is allowed for names reserved on Windows (null -> null_.yaml, con, aux, prn)
        errors.append(f"id '{topic_id}' does not match the file name '{path.stem}.yaml'")
    # conceptual diagrams first: the texts refer to them ({{er:id}}, tagged with the language here)
    diagrams = diagram.parse_all(d.get("diagrams"), topic_id, errors)
    d = {k: (v if k == "diagrams" else diagram.tag_texts(v, topic_id, set(diagrams), errors, k)) for k, v in d.items()}
    relschema.check_texts({k: v for k, v in d.items() if k != "diagrams"}, errors)
    group = str(d.get("group") or "")
    if not group:
        errors.append("missing field 'group'")
    tables = d.get("tables") or []
    if not isinstance(tables, list):
        errors.append("field 'tables' must be a list")
        tables = []
    for t in tables:
        if t not in known_tables:
            errors.append(f"tables: unknown table '{t}'")
    topic = Topic(
        id=topic_id, group=group, file=path,
        title=_text(d.get("title"), "title", errors, required=True) or {"en": topic_id},
        tables=list(tables),
        lecture=d.get("lecture"),
        overview=_overview(d.get("overview"), group, errors),
        theory=_visible(_text(d.get("theory"), "theory", errors), "theory", errors),
        more=_visible(_text(d.get("more"), "more", errors), "more", errors),
        boxes=_boxes(d.get("boxes"), "boxes", errors),
        after=_visible(_text(d.get("after"), "after", errors), "after", errors),
        show_erd=bool(d.get("show_erd", True)),
        erd_expanded=bool(d.get("erd_expanded", False)),
        changelog=bool(d.get("changelog", False)),
        language=str(d.get("language") or "sql"),
        dataset=str(d.get("dataset") or "cinema"),
        diagrams=diagrams,
    )
    if topic.language not in LANGUAGES:
        errors.append(f"language must be one of {sorted(LANGUAGES)}")
        topic.language = "sql"
    if topic.dataset not in DATASETS:
        errors.append(f"dataset must be one of {sorted(DATASETS)}")
        topic.dataset = "cinema"
    for i, e in enumerate(d.get("examples") or []):
        ex = _example(e, f"examples[{i}]", errors, topic.language)
        if ex:
            topic.examples.append(ex)
    for i, e in enumerate(d.get("exercises") or []):
        ex = _exercise(e, f"exercises[{i}]", errors, topic.language)
        if ex:
            topic.exercises.append(ex)
    topic.errors = errors
    return topic


def _menu_group(g: Any, gi: int, section: str, topics: dict[str, Topic], in_menu: set[str],
                content: Content) -> Group | None:
    if not isinstance(g, dict) or not g.get("id"):
        content.errors.append(f"menu.yaml: groups[{gi}] of section '{section}' needs an 'id'")
        return None
    errs: list[str] = []
    group = Group(g["id"], _text(g.get("title"), "title", errs, required=True) or {"en": g["id"]}, section=section)
    for ti, t in enumerate(g.get("topics") or []):
        if isinstance(t, str):
            t = {"id": t}
        if not isinstance(t, dict) or not t.get("id"):
            errs.append(f"topics[{ti}] needs an 'id'")
            continue
        tid = str(t["id"])
        if tid in in_menu:
            content.errors.append(f"menu.yaml: topic '{tid}' is listed twice")
        in_menu.add(tid)
        topic = topics.get(tid)
        title = _text(t.get("title"), "title", errs) or (topic.title if topic else {"en": tid})
        item = MenuItem(tid, title, topic, SPECIAL_PAGES.get(tid))
        if topic and topic.group and topic.group != group.id:
            topic.errors.append(f"group '{topic.group}' but menu.yaml lists it under '{group.id}'")
        group.items.append(item)
    content.errors += [f"menu.yaml ({g['id']}): {e}" for e in errs]
    return group


def load_content(content_dir: Path = CONTENT_DIR, known_tables: set[str] | None = None) -> Content:
    known = set(known_tables or SAMPLE_TABLES)
    content = Content()
    menu_path = content_dir / "menu.yaml"
    try:
        menu = yaml.safe_load(menu_path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, OSError) as e:
        content.errors.append(f"{menu_path.name}: {e}")
        return content

    topics: dict[str, Topic] = {}
    for path in sorted((content_dir / "topics").glob("*/*.yaml")):
        topic = load_topic(path, known)
        rel = path.relative_to(content_dir)
        if topic.id in topics:
            content.errors.append(f"{rel}: duplicate topic id '{topic.id}'")
            continue
        if topic.group and topic.group != path.parent.name:
            topic.errors.append(f"group '{topic.group}' does not match the folder '{path.parent.name}'")
        topics[topic.id] = topic

    seen_ids: dict[str, str] = {}
    for topic in topics.values():
        for kind, items in (("example", topic.examples), ("exercise", topic.exercises)):
            for item in items:
                if item.id in seen_ids:
                    topic.errors.append(f"duplicate {kind} id '{item.id}' (also in {seen_ids[item.id]})")
                seen_ids[item.id] = topic.id

    in_menu: set[str] = set()
    menu = menu or {}
    if "sections" in menu:
        raw_sections = menu.get("sections") or []
    else:                                   # older format: groups only
        raw_sections = [{"id": "", "title": None, "groups": menu.get("groups") or []}]
    for si, sec in enumerate(raw_sections):
        if not isinstance(sec, dict) or "id" not in sec:
            content.errors.append(f"menu.yaml: sections[{si}] needs an 'id'")
            continue
        errs: list[str] = []
        section = Section(str(sec["id"]), _text(sec.get("title"), "title", errs) or {"en": str(sec["id"])})
        content.errors += [f"menu.yaml (section {sec['id']}): {e}" for e in errs]
        for gi, g in enumerate(sec.get("groups") or []):
            group = _menu_group(g, gi, section.id, topics, in_menu, content)
            if group:
                section.groups.append(group)
                content.groups.append(group)
        content.sections.append(section)

    for tid, topic in topics.items():
        if tid not in in_menu:
            content.errors.append(f"{topic.file.relative_to(content_dir)}: topic '{tid}' is not in menu.yaml")
    content.topics = topics
    for topic in topics.values():
        for e in topic.errors:
            content.errors.append(f"{topic.file.relative_to(content_dir)}: {e}")
    return content
