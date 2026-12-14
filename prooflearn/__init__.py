"""prooflearn: evidence of learning from the writing process and a short viva, instead of AI detectors."""
from .process import ProcessReport, Snapshot, analyze, load_history
from .report import Evidence, combine, teacher_report
from .viva import AnswerScore, VivaQuestion, make_questions, questions_offline, score_answers, score_offline

__all__ = ["ProcessReport", "Snapshot", "analyze", "load_history", "Evidence", "combine", "teacher_report",
           "AnswerScore", "VivaQuestion", "make_questions", "questions_offline", "score_answers", "score_offline"]
