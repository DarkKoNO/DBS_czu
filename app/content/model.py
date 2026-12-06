"""Data classes for the content loaded from content/*.yaml."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

Text = dict[str, str]          # language code -> text


def tr(text: Text | str | None, lang: str) -> str:
    """Localized text: requested language, else English, else the first available."""
    if text is None:
        return ""
    if isinstance(text, str):
        return text
    if lang in text and text[lang] is not None:
        return str(text[lang])
    if "en" in text and text["en"] is not None:
        return str(text["en"])
    for value in text.values():
        if value is not None:
            return str(value)
    return ""


@dataclass
class Box:
    type: str                          # remember | warning | oracle | tip | idea | why | engine
    text: Text
    title: Text | None = None
    engine: str | None = None          # for type "engine": which engine the box is about


@dataclass
class Overview:
    """Short opening of a topic page: what it is, what it is for, when to use it."""
    what: Text
    why: Text
    when: Text


@dataclass
class TableSpec:
    sql: str | None = None
    caption: Text | None = None
    highlight: list[dict[str, Any]] = field(default_factory=list)
    legend: Text | None = None         # what the colours mean (required when highlight is used)
    language: str = "sql"              # sql | ra (relational algebra, translated to SQL before running)


@dataclass
class StoredResult:
    columns: list[str] = field(default_factory=list)
    rows: list[list[Any]] = field(default_factory=list)
    error: str | None = None
    message: str | None = None


@dataclass
class Step:
    """One step of a transaction scenario: a command typed in session A or B."""
    session: str                       # "A" | "B"
    sql: str
    note: Text | None = None
    expect_error: bool = False         # e.g. the row is locked by the other session


@dataclass
class Variant:
    """Another way of writing the same relational algebra query (the tests check it gives the same rows)."""
    ra: str
    note: Text | None = None


@dataclass
class SqliteVariant:
    """How an example / exercise differs on SQLite (PostgreSQL is the main database).

    `diff` is shown in a red frame when the application runs on SQLite; the other fields replace the
    PostgreSQL version there (e.g. EXPLAIN QUERY PLAN instead of EXPLAIN)."""
    diff: Text
    title: Text | None = None
    task: Text | None = None
    intro: Text | None = None
    after: Text | None = None
    sql: str | None = None             # example: SQL run on SQLite instead of `sql`
    result: TableSpec | None = None    # example: result table (highlight) for the SQLite SQL
    steps: list[Step] = field(default_factory=list)   # scenario: steps on SQLite
    solution: str | None = None        # exercise: reference solution on SQLite
    check_query: str | None = None     # exercise: check query on SQLite
    hint: Text | None = None
    note: Text | None = None

    @property
    def replaces(self) -> bool:
        """True when SQLite runs its own version (then the example is runnable there)."""
        return bool(self.sql or self.steps or self.solution)


def _for_sqlite(item: Any, fields: tuple[str, ...]) -> Any:
    from dataclasses import replace
    v: SqliteVariant | None = item.sqlite
    if v is None:
        return item
    changes = {f: getattr(v, f) for f in fields if getattr(v, f)}
    if v.sql and "result" in fields and v.result is None:
        changes["result"] = TableSpec()          # the highlight of the PostgreSQL output does not fit
    if v.replaces:
        changes["doc_check"] = False
        if item.engines == ["postgres"]:
            changes["engines"] = None
    return replace(item, **changes)


@dataclass
class Example:
    id: str
    task: Text
    sql: str
    source: TableSpec | None = None
    result: TableSpec = field(default_factory=TableSpec)
    layout: str = "stacked"            # stacked | side-by-side
    title: Text | None = None          # short heading shown in the example card header
    intro: Text | None = None
    after: Text | None = None
    boxes: list[Box] = field(default_factory=list)
    engines: list[str] | None = None   # None = all engines
    stored_result: StoredResult | None = None
    expect_error: bool = False
    show_result: bool = True
    doc_check: bool = True             # compare with the study document in tests (false = new / no table there)
    steps: list[Step] = field(default_factory=list)   # transaction scenario (sessions A / B) instead of one SQL
    language: str = "sql"              # sql | ra: `sql` holds a relational algebra expression
    show_steps: bool = True            # RA: show the table of every step 'X := …'
    variants: list[Variant] = field(default_factory=list)   # RA: equivalent expressions (one command …)
    rows: int | None = None            # expected number of result rows (checked in the tests)
    sqlite: SqliteVariant | None = None   # how it differs on SQLite (red frame + SQLite version)

    def for_engine(self, engine: str) -> "Example":
        """The example as it runs on the engine (SQLite gets its own SQL / steps / texts if given)."""
        if engine != "sqlite":
            return self
        return _for_sqlite(self, ("title", "task", "intro", "after", "sql", "result", "steps"))


@dataclass
class QuizOption:
    text: Text
    correct: bool = False
    why: Text | None = None            # why this option is (not) correct, shown after the check


@dataclass
class Exercise:
    id: str
    task: Text                         # quiz: the question
    solution: str                      # quiz: "" (the correct options are in `options`)
    check: str = "unordered"           # unordered | ordered
    hint: Text | None = None
    note: Text | None = None
    check_query: str | None = None     # for DML exercises
    engines: list[str] | None = None
    doc_check: bool = True
    language: str = "sql"              # sql | ra: the solution (and the student's answer) is relational algebra
    type: str = "query"                # query (SQL / RA, checked by running it) | quiz (choose options)
    options: list[QuizOption] = field(default_factory=list)
    explanation: Text | None = None    # quiz: explanation of the whole question, shown after the check
    multiple: bool = False             # quiz: check boxes (choose all correct) instead of radio buttons
    shuffle: bool = True               # quiz: show the options in random order
    sqlite: SqliteVariant | None = None

    def for_engine(self, engine: str) -> "Exercise":
        if engine != "sqlite":
            return self
        return _for_sqlite(self, ("task", "solution", "check_query", "hint", "note"))

    @property
    def is_quiz(self) -> bool:
        return self.type == "quiz"


@dataclass
class Topic:
    id: str
    group: str
    title: Text
    file: Path | None = None
    tables: list[str] = field(default_factory=list)
    lecture: str | None = None
    overview: Overview | None = None
    theory: Text | None = None
    more: Text | None = None
    boxes: list[Box] = field(default_factory=list)
    examples: list[Example] = field(default_factory=list)
    exercises: list[Exercise] = field(default_factory=list)
    after: Text | None = None          # text after the examples (before the exercises)
    show_erd: bool = True
    erd_expanded: bool = False
    changelog: bool = False            # the page shows CHANGELOG.md / CHANGELOG.en.md (About page)
    language: str = "sql"              # default language of the examples and exercises (sql | ra)
    dataset: str = "cinema"            # sample tables shown in the ERD (cinema | hospital)
    diagrams: dict = field(default_factory=dict)   # conceptual diagrams {id: …} (content/diagram.py)
    errors: list[str] = field(default_factory=list)


@dataclass
class MenuItem:
    id: str
    title: Text
    topic: Topic | None = None
    path: str | None = None            # special pages (/playground ...)

    @property
    def status(self) -> str:
        if self.path:
            return "page"
        if self.topic is None:
            return "coming"
        return "error" if self.topic.errors else "ready"

    @property
    def url(self) -> str:
        return self.path or f"/topic/{self.id}"


@dataclass
class Group:
    id: str
    title: Text
    items: list[MenuItem] = field(default_factory=list)
    section: str = ""


@dataclass
class Section:
    """Top level of the menu: Database basics, Relational algebra, SQL, Advanced topics …"""
    id: str
    title: Text
    groups: list[Group] = field(default_factory=list)


@dataclass
class Content:
    groups: list[Group] = field(default_factory=list)     # all groups of all sections, in menu order
    sections: list[Section] = field(default_factory=list)
    topics: dict[str, Topic] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def item(self, topic_id: str) -> tuple[Group, MenuItem] | None:
        for g in self.groups:
            for it in g.items:
                if it.id == topic_id:
                    return g, it
        return None

    def section_of(self, group: Group) -> Section | None:
        return next((s for s in self.sections if s.id == group.section), None)

    def exercises(self) -> list[tuple[Topic, Exercise]]:
        return [(t, ex) for g in self.groups for it in g.items if (t := it.topic) for ex in t.exercises]
