import json
from pathlib import Path

import pytest

from prooflearn import analyze, combine, load_history, make_questions, score_answers, teacher_report
from prooflearn.viva import AnswerScore, key_terms

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
ESSAY = (SAMPLES / "essay.txt").read_text(encoding="utf-8")


def history(name):
    return load_history((SAMPLES / f"history_{name}.json").read_text(encoding="utf-8"))


def test_step_by_step_writing_scores_higher_than_a_single_paste():
    genuine, pasted = analyze(history("genuine")), analyze(history("pasted"))
    assert genuine.score >= 60 and pasted.score <= 30
    assert not genuine.bursts and len(pasted.bursts) == 1
    assert pasted.largest_burst_share > 0.9
    assert genuine.sessions == 2 and genuine.deleted > 0
    assert any("own notes is fine" in c for c in pasted.concerns)  # framed for a conversation


def test_history_formats_and_validation():
    snaps = load_history([{"t": 120, "text": "b"}, {"t": 0, "text": "a"}])
    assert [s.t for s in snaps] == [0, 120]  # sorted, relative
    assert load_history(json.dumps({"snapshots": [{"time": "2026-01-01T10:00:00Z", "text": "x"}]}))[0].t == 0
    with pytest.raises(ValueError):
        load_history("[]")


def test_offline_questions_quote_the_students_own_work():
    qs, source = make_questions(ESSAY, 3)
    assert source == "Rule-based" and len(qs) == 3
    for q in qs:
        assert q.focus_quote in ESSAY.replace("\n", " ") or q.focus_quote in " ".join(ESSAY.split())
        assert q.expected_points
    assert "city centres" in key_terms(ESSAY)


def test_answers_are_scored_for_understanding_not_recitation():
    qs, _ = make_questions(ESSAY, 3)
    good = ["Because a parking space only serves one car all day, but the same space could be a cafe "
            "terrace or wider pavement that lots of people use, so people get more value from it.",
            "City centres means the busy middle of town where shops are. It matters because that is where "
            "pollution and crowding are worst so a ban helps most there.",
            "I would say the evidence is mixed but pedestrians and cyclists come back more often and spend "
            "more per month in total, so shops do not have to lose out."]
    recited = [qs[0].focus_quote, "yes", "I don't really know"]
    good_scores, source = score_answers(ESSAY, qs, good)
    bad_scores, _ = score_answers(ESSAY, qs, recited)
    assert source == "Rule-based"
    assert sum(s.score for s in good_scores) >= 5
    assert sum(s.score for s in bad_scores) == 0
    assert "repeats the written text" in bad_scores[0].rationale


def test_evidence_is_fair_when_history_is_thin_but_viva_is_strong():
    pasted = analyze(history("pasted"))
    strong = [AnswerScore(score=2, rationale="ok")] * 3
    ev = combine(pasted, strong)
    assert ev.viva_score == 100 and "should not count against them" in ev.summary
    weak = combine(pasted, [AnswerScore(score=0, rationale="-")] * 3)
    assert weak.level.startswith("Limited") and "cheat" not in weak.summary.lower()
    md = teacher_report("A", "T", pasted, [], [], None, weak)
    assert "not proof of misconduct" in md
