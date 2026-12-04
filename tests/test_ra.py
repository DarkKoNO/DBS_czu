"""Relational algebra: parser, translation to SQL, results on the hospital database (values from the study
text Relacni_algebra_vyklad_hospital_v2.0.docx), error messages, and every RA example / variant of the content."""
from __future__ import annotations

import pytest

from app import i18n, ra
from app.content.loader import load_content
from app.db.engine import format_value
from app.ra.parser import tokenize

CONTENT = load_content()
RA_EXAMPLES = [(t, ex) for t in CONTENT.topics.values() for ex in t.examples if ex.language == "ra"]


def rows(engine, src: str) -> set[tuple]:
    sb = engine.pristine()
    tr = ra.to_sql(engine, sb, src)
    res = engine.run(tr.sql, sb, rollback=True)[-1]
    return {tuple(format_value(v) for v in r) for r in res.rows}


def first_col(engine, src: str) -> set[str]:
    return {r[0] for r in rows(engine, src)}


# ------------------------------------------------------------------ results from the study text
@pytest.mark.parametrize("src,expected", [
    ("DOC[SPE]", {"dentist", "face-lifter", "internist", "orthoped"}),
    ("{DOC(SPE='orthoped')}[DNA]", {"Blake", "King"}),
    ("PAT(PDB<'01.01.1920')[PNA,PAD]", {"MARTIN"}),
    ("VIS(dvi='06/12/1995 00:00:00' ∧ (dia='D2' ∨ dia='D1'))[did]", {"3"}),
    ("{{PAT(pna='SCOTT')*VIS}*DOC(spe='internist')}[dna]", {"Smith"}),
    ("{PAT*{VIS*DOC(dna='Jones')}}[pna,pad]", {"ALLEN", "SCOTT", "WARD"}),
    ("{DOC!<*VIS}[DNA->\"LAZY MAN\"]", {"Simon"}),
    ("{DOC\\{DOC<*VIS}}[DNA->LAZY_MAN]", {"Simon"}),
    ("{VIS!*>DOC}[DNA]", {"Simon"}),
    ("{VIS * DOC}(DIA='D3')[DNA->Doktor]", {"Blake", "King", "Smith"}),
    ("{pat×vis(dia='D3' ∨ dia='D4')}(pat.pid=vis.pid)[pna,pad]", {"ALLEN", "JAMES", "MARTIN", "SCOTT"}),
    ("{pat[pat.pid=vis.pid]vis(dia='D3' ∨ dia='D4')}[pna,pad]", {"ALLEN", "JAMES", "MARTIN", "SCOTT"}),
    ("{PAT*{VIS*DOC(SPE='orthoped')}}[PNA] ∩ {PAT*{VIS*DOC(SPE='internist')}}[PNA]",
     {"ALLEN", "MARTIN", "MILLER", "SCOTT", "TURNER"}),
    ("VIS[PID] \\ VIS(DIA='D1')[PID]", {"5", "6"}),
    ("VIS[PID,DID] ÷ DOC(SPE='orthoped')[DID]", {"1", "7"}),
    ("VIS[PID,DID] ÷ VIS[DID]", {"1"}),
    ("PAT*{VIS[PID,DID] ÷ DOC[DID]}", set()),
    ("{PAT(PAD='Wall Street 112')*{VIS*DOC(SPE='orthoped')}}[PNA,DID] ÷ DOC(SPE='orthoped')[DID]", {"ALLEN"}),
    ("VIS[PID] \\ {VIS[PID,DID] !<* DOC(DNA='Jones')[DID]}[PID]", {"2"}),
    ("{{PAT[PID] × DOC(SPE='orthoped')[DID]} \\ VIS[PID,DID]}[PID]", {"2", "3", "4", "5", "6", "8", "9"}),
])
def test_study_text_results(engine, src, expected):
    assert first_col(engine, src) == expected


def test_self_join_pairs(engine):
    src = ("{{PAT[pid->id1,pna->name1,pad->address1] × PAT[pid->id2,pna->name2,pad->address2]}"
           "(address1=address2 ∧ id1<id2)}[name1,name2,address1]")
    assert rows(engine, src) == {("ALLEN", "MILLER", "Wall Street 112"), ("TURNER", "CLARK", "Wall Street 56")}


def test_steps_and_one_command_agree(engine):
    steps = "C := VIS[PID]\nD := VIS[DID]\nU := C × D\nR := VIS[PID,DID]\nN := U \\ R\nB := N[PID]\nC \\ B"
    tr = ra.to_sql(engine, engine.pristine(), steps)
    assert [s.name for s in tr.steps] == ["C", "D", "U", "R", "N", "B"]
    assert rows(engine, steps) == rows(engine, "VIS[PID] \\ {VIS[PID] × VIS[DID] \\ VIS[PID,DID]}[PID]") \
        == rows(engine, "VIS[PID,DID] ÷ VIS[DID]") == {("1",)}


def test_projection_binds_to_the_operand_before_it(engine):
    # PAT<*VIS[PNA,PID] would project VIS – which has no PNA
    with pytest.raises(ra.RAError) as e:
        ra.to_sql(engine, engine.pristine(), "PAT<*VIS[PNA,PID]")
    assert e.value.key == "ra.err.unknown_attr"
    assert len(rows(engine, "{PAT<*VIS}[PNA,PID]")) == 8


def test_theta_join_keeps_both_columns(engine):
    tr = ra.to_sql(engine, engine.pristine(), "PAT(PID=2)[PAT.PID=VIS.PID]VIS")
    assert "pat.pid" in [c.lower() for c in tr.columns] and "vis.pid" in [c.lower() for c in tr.columns]


def test_subset_test(engine):
    assert rows(engine, "VIS[PID] ⊆ PAT[PID]") == {("TRUE",)}
    assert rows(engine, "PAT[PID] ⊆ VIS[PID]") == {("FALSE",)}
    assert rows(engine, "VIS[DID] ⊂ DOC[DID]") == {("TRUE",)}
    assert rows(engine, "DOC[DID] ⊂ DOC[DID]") == {("FALSE",)}


# ------------------------------------------------------------------ errors
@pytest.mark.parametrize("src,key", [
    ("PAT(PNA=’JAMES’)", "ra.err.typographic_quote"),
    ("PAT(PNA='JAMES)", "ra.err.unterminated_string"),
    ("PAT[XYZ]", "ra.err.unknown_attr"),
    ("NOPE", "ra.err.unknown_relation"),
    ("PAT[PID] ∪ DOC[DID]", "ra.err.incompatible"),
    ("PAT[PNA] ∪ VIS[PID,DID]", "ra.err.incompatible"),
    ("(PAT*VIS)[PNA]", "ra.err.round_brackets"),
    ("", "ra.err.empty"),
    ("VIS ÷ VIS", "ra.err.division_empty"),
    ("DOC[DID] ÷ VIS[PID,DID]", "ra.err.division_schema"),
])
def test_errors(engine, src, key):
    with pytest.raises(ra.RAError) as e:
        ra.to_sql(engine, engine.pristine(), src)
    assert e.value.key == key
    # the message exists in both languages
    for lang in ("cs", "en"):
        msg = e.value.message(src, lambda k, **p: i18n.t(k, lang, **p))
        assert msg and "ra.err" not in msg


def test_tokenizer_longest_match():
    kinds = [t.value for t in tokenize("R!<*S !*> T <* U *> V :=")]
    assert kinds[:9] == ["R", "!<*", "S", "!*>", "T", "<*", "U", "*>", "V"]


# ------------------------------------------------------------------ content
@pytest.mark.parametrize("topic,example", RA_EXAMPLES, ids=[ex.id for _, ex in RA_EXAMPLES])
def test_ra_example(engine, topic, example):
    assert topic.dataset == "hospital"
    result = rows(engine, example.sql)
    if example.rows is not None:
        assert len(result) == example.rows, (example.id, sorted(result))
    width = len(ra.to_sql(engine, engine.pristine(), example.sql).columns)
    for v in example.variants:
        assert rows(engine, v.ra) == result, (example.id, v.ra)
        assert len(ra.to_sql(engine, engine.pristine(), v.ra).columns) == width


def test_or_condition_keeps_its_meaning_inside_and(engine):
    # regression: "pid = 2 OR pid = 6 AND EXISTS (…)" lost the selection of the kept relation
    src = "PAT(PID=2 ∨ PID=7 ∨ PID=8)[PID,PNA] *> VIS(PID=2 ∨ PID=6 ∨ PID=7)[PID,DID,DIA]"
    assert {r[0] for r in rows(engine, src)} == {"2", "7"}
    assert first_col(engine, "VIS(PID=2 ∨ PID=6)(DID=4)") == {"6"}
