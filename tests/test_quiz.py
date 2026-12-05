"""Quiz exercises (type: quiz): validation in the loader and the quizzes in the content."""
from __future__ import annotations

import textwrap

import pytest

from app.content.loader import load_topic
from app.db.engine import SAMPLE_TABLES

HEAD = "id: t\ngroup: intro\ntitle: x\n"


def _topic(tmp_path, exercises: str):
    path = tmp_path / "intro" / "t.yaml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(HEAD + "exercises:\n" + textwrap.indent(textwrap.dedent(exercises), "  "), encoding="utf-8")
    return load_topic(path, set(SAMPLE_TABLES))


GOOD = """\
- id: q1
  type: quiz
  question: {cs: "Otázka?", en: "Question?"}
  options:
    - text: {cs: "A", en: "A"}
      why: {cs: "Proto.", en: "Because."}
    - text: {cs: "B", en: "B"}
      correct: true
  explanation: {cs: "Vysvětlení.", en: "Explanation."}
"""


def test_valid_quiz(tmp_path):
    topic = _topic(tmp_path, GOOD)
    assert topic.errors == []
    ex = topic.exercises[0]
    assert ex.is_quiz and not ex.multiple and ex.shuffle
    assert [o.correct for o in ex.options] == [False, True]
    assert ex.task == {"cs": "Otázka?", "en": "Question?"}


def test_multiple_follows_number_of_correct_options(tmp_path):
    body = GOOD.replace('- text: {cs: "A", en: "A"}', '- text: {cs: "A", en: "A"}\n      correct: true')
    assert _topic(tmp_path, body).exercises[0].multiple
    forced = GOOD + "  multiple: true\n"
    topic = _topic(tmp_path, forced)
    assert topic.errors == [] and topic.exercises[0].multiple


@pytest.mark.parametrize("change,message", [
    (lambda s: s.replace("      correct: true\n", ""), "no option is marked"),
    (lambda s: s.replace('    - text: {cs: "B", en: "B"}\n      correct: true\n', ""), "at least 2 options"),
    (lambda s: s.replace('question: {cs: "Otázka?", en: "Question?"}', 'question: "Question?"'), "both cs: and en:"),
    (lambda s: s.replace('why: {cs: "Proto.", en: "Because."}', 'why: {cs: "", en: "Because."}'), "is empty"),
    (lambda s: s.replace("  type: quiz\n", "  type: quiz\n  solution: SELECT 1\n"), "unknown field 'solution'"),
    (lambda s: s.replace("      correct: true\n", "      correct: true\n      wrong: 1\n"), "unknown field 'wrong'"),
    (lambda s: s.replace('- text: {cs: "A", en: "A"}', '- text: {cs: "A", en: "A"}\n      correct: true')
     + "  multiple: false\n", "multiple: false"),
    (lambda s: s.replace("type: quiz", "type: poll"), "type must be"),
])
def test_invalid_quiz(tmp_path, change, message):
    errors = _topic(tmp_path, change(GOOD)).errors
    assert any(message in e for e in errors), errors


def test_quizzes_in_content(content):
    quizzes = [ex for t in content.topics.values() for ex in t.exercises if ex.is_quiz]
    for ex in quizzes:
        assert ex.solution == "" and any(o.correct for o in ex.options)
        assert ex.multiple or sum(o.correct for o in ex.options) == 1
