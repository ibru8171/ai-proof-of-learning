"""Combine the writing-process signals and the viva into one fair summary for the teacher."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .process import ProcessReport
from .viva import AnswerScore, VivaQuestion

LEVELS = (
    (70, "Strong evidence of the student's own learning"),
    (45, "Some evidence: worth a short conversation"),
    (0, "Limited evidence: have a supportive follow-up conversation"),
)


@dataclass
class Evidence:
    score: int
    level: str
    process_score: Optional[int]
    viva_score: Optional[int]
    summary: str


def combine(process: Optional[ProcessReport], scores: Optional[list[AnswerScore]]) -> Evidence:
    viva = round(100 * sum(s.score for s in scores) / (2 * len(scores))) if scores else None
    proc = process.score if process else None
    if proc is not None and viva is not None:
        total = round(0.4 * proc + 0.6 * viva)   # understanding shown in person counts most
    else:
        total = viva if viva is not None else (proc if proc is not None else 0)
    level = next(label for cut, label in LEVELS if total >= cut)
    bits = []
    if proc is not None:
        bits.append(f"writing-process evidence {proc}/100")
    if viva is not None:
        bits.append(f"viva understanding {viva}/100")
    summary = f"{level} ({', '.join(bits) or 'no evidence collected'})."
    if viva is not None and proc is not None and viva >= 70 and proc < 45:
        summary += (" The student explained their work well even though the draft history is thin, so "
                    "the history alone should not count against them.")
    return Evidence(total, level, proc, viva, summary)


def teacher_report(student: str, title: str, process: Optional[ProcessReport],
                   questions: list[VivaQuestion], answers: list[str], scores: Optional[list[AnswerScore]],
                   evidence: Evidence) -> str:
    lines = [f"# Proof of learning: {student or 'Student'}", "", f"**Assignment:** {title or '-'}", "",
             f"## Overall: {evidence.level}", "", evidence.summary, ""]
    if process:
        lines += ["## How the work was written", "",
                  f"- {process.final_words} words, {process.snapshots} drafts, {process.sessions} session(s), "
                  f"{process.active_min} active minutes over {process.duration_min} minutes in total",
                  f"- Revising: {process.deleted} characters deleted/rewritten for {process.inserted} written "
                  f"(ratio {process.revision_ratio})", ""]
        lines += [f"- ✅ {p}" for p in process.positives] + [f"- ⚠️ {c}" for c in process.concerns] + [""]
    if questions:
        lines += ["## Viva", ""]
        for i, q in enumerate(questions):
            a = answers[i] if i < len(answers) else ""
            s = scores[i] if scores and i < len(scores) else None
            lines += [f"**Q{i + 1}. {q.question}**", "", f"> {a or '(no answer)'}", ""]
            if s:
                lines += [f"Score {s.score}/2: {s.rationale}", ""]
    lines += ["---", "_These are signals to support a professional judgement and a conversation with the "
              "student. They are not proof of misconduct and must not be used as the sole basis for a decision._"]
    return "\n".join(lines)
