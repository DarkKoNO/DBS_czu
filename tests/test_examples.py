"""Every example and every exercise solution really runs (SQLite; PostgreSQL if configured),
and the results (including colours) match the study document (tests/fixtures/study_material.json, a copy of podklady/docx_generator/content.json).
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import pytest

from app import checker, tables
from app.content.loader import load_content
from app.db.engine import format_value, strip_marks

ROOT = Path(__file__).resolve().parent.parent
DOC_JSON = ROOT / "tests" / "fixtures" / "study_material.json"
CONTENT = load_content()
EXAMPLES = [(t, ex) for t in CONTENT.topics.values() for ex in t.examples]
EXERCISES = [(t, ex) for t in CONTENT.topics.values() for ex in t.exercises if not ex.is_quiz]   # quizzes: test_quiz.py


def _key(sql: str) -> str:
    return " ".join(strip_marks(sql).split()).rstrip(";").strip()


def _load_doc():
    """normalized SQL -> {"result": table, "source": table|None}; exercise solutions included."""
    if not DOC_JSON.exists():
        return None
    blocks = json.loads(DOC_JSON.read_text(encoding="utf-8"))
    out: dict[str, dict] = {}
    for i, b in enumerate(blocks):
        if b["t"] != "code" or b.get("plain"):
            continue
        nxt = blocks[i + 1] if i + 1 < len(blocks) else None
        prev = blocks[i - 1] if i > 0 else None
        entry = None
        if nxt and nxt["t"] == "table":
            entry = {"result": nxt, "source": prev if prev and prev["t"] == "table" else None}
        elif nxt and nxt["t"] == "side":
            entry = {"result": nxt["tables"][-1], "source": nxt["tables"][0] if len(nxt["tables"]) > 1 else None}
        if entry:
            key = _key(b["sql"])
            # the same query can appear more times; prefer the occurrence that shows a source table
            if key not in out or (out[key]["source"] is None and entry["source"] is not None):
                out[key] = entry
    return out


DOC = _load_doc()


def _doc_norm(v):
    if v is None:
        return None
    if v in ("TRUE", "FALSE"):
        return 1.0 if v == "TRUE" else 0.0
    try:
        return round(float(v), 6)
    except ValueError:
        return v


def _rows(rows):
    return Counter(tuple(_doc_norm(format_value(v)) for v in r) for r in rows)


def _doc_rows(table):
    return Counter(tuple(_doc_norm(v) for v in r) for r in table["rows"])


def _colored(data: tables.TableData):
    """multiset of (row values, row colour, crossed out, cell colours) – independent of row order."""
    st = data.styling
    out = Counter()
    for i, r in enumerate(data.rows):
        cells = tuple(sorted((j, c) for (ii, j), c in st.cells.items() if ii == i))
        out[(tuple(_doc_norm(format_value(v)) for v in r), st.row_colors[i], i in st.strike, cells)] += 1
    return out


def _doc_colored(table):
    out = Counter()
    strike = set(table.get("strike") or [])
    fills = table.get("rowfill") or [None] * len(table["rows"])
    cellfill = {tuple(map(int, k.split(","))): v for k, v in (table.get("cellfill") or {}).items()}
    for i, r in enumerate(table["rows"]):
        cells = tuple(sorted((j, c) for (ii, j), c in cellfill.items() if ii == i))
        out[(tuple(_doc_norm(v) for v in r), fills[i], i in strike, cells)] += 1
    return out


def _check_timeline(prep) -> None:
    """A transaction scenario: every step ran, only the steps marked expect_error failed."""
    steps = prep.example.steps                 # the steps for this engine (sqlite.steps on SQLite)
    assert prep.timeline is not None and len(prep.timeline) == len(steps), prep.example.id
    for r in prep.timeline:
        assert (r.error is not None) == r.step.expect_error, (prep.example.id, r.step.sql, r.error)


# ------------------------------------------------------------------ examples run
@pytest.mark.parametrize("topic,example", EXAMPLES, ids=[ex.id for _, ex in EXAMPLES])
def test_example_runs(engine, topic, example):
    prep = tables.prepare_topic(engine, engine.pristine(), type(topic)(id=topic.id, group=topic.group,
                                                                       title=topic.title, examples=[example]))[0]
    if not prep.runnable:
        assert example.stored_result is not None or example.steps or not example.show_result
        return
    if prep.example.steps:
        _check_timeline(prep)
        return
    if example.source:
        assert prep.source.error is None, prep.source.error
    assert prep.ra_error is None, prep.ra_error
    if example.expect_error:
        assert prep.result.error and "expected an error" not in prep.result.error
    elif example.show_result:
        assert prep.result.error is None, prep.result.error


@pytest.mark.parametrize("topic,example", EXAMPLES, ids=[ex.id for _, ex in EXAMPLES])
def test_example_matches_document(engine, topic, example):
    if DOC is None:
        pytest.skip("content.json of the study document not available")
    if not example.doc_check or example.language == "ra":
        pytest.skip("not in the study document (doc_check: false / relational algebra)")
    if not example.for_engine(engine.name).doc_check:
        pytest.skip("this engine runs its own version (sqlite.sql)")
    entry = DOC.get(_key(example.sql))
    assert entry is not None, f"SQL of {example.id} not found in the study document – set doc_check: false?"
    prep = tables.prepare_topic(engine, engine.pristine(), type(topic)(id=topic.id, group=topic.group,
                                                                       title=topic.title, examples=[example]))[0]
    assert _rows(prep.result.rows) == _doc_rows(entry["result"])
    assert prep.result.columns == entry["result"]["cols"]
    if example.result.highlight:
        assert _colored(prep.result) == _doc_colored(entry["result"])
    if example.source:
        assert entry["source"] is not None, "the document has no source table here"
        assert _rows(prep.source.rows) == _doc_rows(entry["source"])
        assert _colored(prep.source) == _doc_colored(entry["source"])


# ------------------------------------------------------------------ exercises
@pytest.mark.parametrize("topic,exercise", EXERCISES, ids=[ex.id for _, ex in EXERCISES])
def test_solution_runs_and_checks(engine, sandbox, topic, exercise):
    exercise = exercise.for_engine(engine.name)
    if exercise.engines is not None and engine.name not in exercise.engines:
        pytest.skip(f"exercise limited to {exercise.engines}")
    res = checker.check(engine, sandbox, exercise, exercise.solution)
    assert res.ok, (res.code, res.error)


@pytest.mark.parametrize("topic,exercise", EXERCISES, ids=[ex.id for _, ex in EXERCISES])
def test_solution_matches_document(engine, sandbox, topic, exercise):
    if DOC is None:
        pytest.skip("content.json of the study document not available")
    if not exercise.doc_check or exercise.language == "ra":
        pytest.skip("not in the study document (doc_check: false)")
    entry = DOC.get(_key(exercise.solution))
    assert entry is not None, f"solution of {exercise.id} not found in the study document"
    res = tables.last_rows(engine.run(exercise.solution, sandbox, rollback=True))
    assert _rows(res.rows) == _doc_rows(entry["result"])


@pytest.mark.parametrize("topic,exercise", EXERCISES, ids=[ex.id for _, ex in EXERCISES])
def test_wrong_answer_is_rejected(engine, sandbox, topic, exercise):
    """A query that returns a different table must not pass."""
    exercise = exercise.for_engine(engine.name)
    if exercise.engines is not None and engine.name not in exercise.engines:
        pytest.skip(f"exercise limited to {exercise.engines}")
    wrong = "SELECT 'surely wrong' AS x"
    assert not checker.check(engine, sandbox, exercise, wrong).ok


def test_document_ordering_matches_czech_collation(engine):
    """The Czech collation in SQLite sorts like PostgreSQL with ICU cs-CZ in the document."""
    if DOC is None:
        pytest.skip("content.json not available")
    blocks = json.loads(DOC_JSON.read_text(encoding="utf-8"))
    movie = next(b for b in blocks if b["t"] == "table" and b.get("caption") == "Table movie")
    res = tables.last_rows(engine.run("SELECT * FROM movie ORDER BY year, name_m", engine.pristine()))
    assert [[format_value(v) for v in r] for r in res.rows] == movie["rows"]


def test_postgres_examples(pg_engine):
    """All examples (scenarios included) and solutions also run on PostgreSQL (only when configured)."""
    sb = pg_engine.create_sandbox("pytest")
    for topic, ex in EXAMPLES:
        if ex.engines is not None and "postgres" not in ex.engines:
            continue
        prep = tables.prepare_topic(pg_engine, pg_engine.pristine(), type(topic)(
            id=topic.id, group=topic.group, title=topic.title, examples=[ex]))[0]
        if ex.steps:
            _check_timeline(prep)
        elif ex.expect_error:
            assert prep.result.error and "expected an error" not in prep.result.error, ex.id
        elif ex.show_result:
            assert prep.result.error is None, (ex.id, prep.result.error)
    for topic, ex in EXERCISES:
        if ex.engines is not None and "postgres" not in ex.engines:
            continue
        res = checker.check(pg_engine, sb, ex, ex.solution)
        assert res.ok, (ex.id, res.code, res.error)


def test_postgres_scenario_waits_for_lock(pg_engine):
    """PostgreSQL: a step blocked by the other session waits and finishes after that session's COMMIT."""
    tx_lock = next(ex for _, ex in EXAMPLES if ex.id == "tx-lock")
    timeline = tables.run_scenario(pg_engine, tx_lock.steps)
    blocked = timeline[2]
    assert blocked.error is None and blocked.waited_until == 4      # after step 4: COMMIT of A
    assert timeline[-1].data.rows[0][0] == 90


def test_engine_limited_items_describe_the_difference():
    """PostgreSQL is the main database: an example / exercise limited to one engine, or with its own SQLite
    version, says in `sqlite.diff` (cs + en) what differs - shown in a red frame on SQLite."""
    items = [ex for _, ex in EXAMPLES] + [ex for _, ex in EXERCISES]
    for ex in items:
        if ex.engines in (["postgres"], ["sqlite"]) or (ex.sqlite and ex.sqlite.replaces):
            assert ex.sqlite is not None and {"cs", "en"} <= set(ex.sqlite.diff), ex.id


def test_mark_syntax_is_balanced():
    for _, ex in EXAMPLES:
        if ex.language == "ra":        # relational algebra nests curly brackets: {{PAT*VIS}[PNA] …}
            continue
        assert not re.search(r"\{\{|\}\}", strip_marks(ex.sql)), ex.id
