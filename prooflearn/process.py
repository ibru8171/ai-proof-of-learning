"""Writing-process analysis: what the draft history says about how a piece of work was made.

These are *signals for a conversation*, not verdicts. Pasting from your own notes is legitimate;
a fast typist can write quickly. The teacher always talks to the student before concluding anything.
"""
from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from datetime import datetime
from statistics import median
from typing import Iterable

BURST_CHARS = 300            # one jump of at least this many characters...
BURST_RATE = 400             # ...arriving faster than this many characters per minute (fast typing is ~300)
SESSION_GAP_MIN = 30         # a gap longer than this starts a new writing session


@dataclass
class Snapshot:
    t: float                 # seconds since the first snapshot
    text: str


@dataclass
class Burst:
    at_min: float
    chars: int
    seconds: float
    preview: str


@dataclass
class ProcessReport:
    duration_min: float
    active_min: float
    snapshots: int
    sessions: int
    final_words: int
    inserted: int
    deleted: int
    revision_ratio: float            # characters deleted per character inserted
    median_rate: float               # characters per minute while writing
    bursts: list[Burst]
    largest_burst_share: float       # biggest single jump as a share of the final text
    timeline: list[tuple[float, int]]  # (minute, words)
    score: int                       # 0-100: how much the history shows a writing process
    positives: list[str] = field(default_factory=list)
    concerns: list[str] = field(default_factory=list)


def load_history(raw: str | bytes | list) -> list[Snapshot]:
    """Accept JSON like [{"t": "2026-12-01T10:00:00", "text": "..."}] or [{"t": 0, "text": ...}]."""
    data = json.loads(raw) if isinstance(raw, (str, bytes)) else raw
    if isinstance(data, dict):
        data = data.get("snapshots", [])
    points = []
    for item in data:
        t = item.get("t", item.get("time", item.get("timestamp")))
        if isinstance(t, str):
            t = datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
        points.append((float(t), str(item.get("text", ""))))
    if not points:
        raise ValueError("The history has no snapshots.")
    points.sort(key=lambda p: p[0])
    t0 = points[0][0]
    return [Snapshot(t - t0, text) for t, text in points]


def _diff(a: str, b: str) -> tuple[int, int, str]:
    """(characters inserted, characters deleted, the largest inserted chunk)."""
    ins = dele = 0
    biggest = ""
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op in ("replace", "delete"):
            dele += i2 - i1
        if op in ("replace", "insert"):
            ins += j2 - j1
            if j2 - j1 > len(biggest):
                biggest = b[j1:j2]
    return ins, dele, biggest


def analyze(snapshots: Iterable[Snapshot]) -> ProcessReport:
    snaps = list(snapshots)
    if snaps[0].text:
        snaps.insert(0, Snapshot(snaps[0].t, ""))  # the first snapshot is all "inserted"
    final = snaps[-1].text
    final_len = max(len(final), 1)
    inserted = deleted = 0
    bursts, rates, timeline = [], [], [(0.0, 0)]
    sessions, active = 1, 0.0
    for prev, cur in zip(snaps, snaps[1:]):
        gap = cur.t - prev.t
        ins, dele, chunk = _diff(prev.text, cur.text)
        inserted += ins
        deleted += dele
        if gap > SESSION_GAP_MIN * 60:
            sessions += 1
        else:
            active += gap
        minutes = max(gap, 1) / 60
        if ins and gap <= SESSION_GAP_MIN * 60:
            rates.append(ins / minutes)
        # A burst: a big chunk that appeared faster than anyone types (a gap counts as at most 2 minutes)
        if len(chunk) >= BURST_CHARS and len(chunk) / (min(max(gap, 1), 120) / 60) > BURST_RATE:
            bursts.append(Burst(round(cur.t / 60, 1), len(chunk), round(gap, 1), chunk.strip()[:120]))
        timeline.append((round(cur.t / 60, 1), len(cur.text.split())))

    duration = snaps[-1].t / 60
    words = len(final.split())
    revision = deleted / max(inserted, 1)
    largest = max((b.chars for b in bursts), default=0) / final_len
    rate = median(rates) if rates else 0.0

    score, positives, concerns = 50, [], []
    if len(snaps) >= 8:
        score += 10
        positives.append(f"{len(snaps) - 1} saved drafts show the work growing step by step.")
    elif len(snaps) <= 3:
        score -= 10
        concerns.append("Very few drafts were saved, so the history shows little of the process.")
    if sessions >= 2:
        score += 10
        positives.append(f"Written over {sessions} separate sessions.")
    if revision >= 0.15:
        score += 15
        positives.append(f"Substantial revising: {deleted} characters deleted or rewritten.")
    elif revision < 0.03 and words > 150:
        score -= 10
        concerns.append("Almost no deleting or rewriting, which is unusual for a first draft.")
    if bursts:
        score -= 15 if largest < 0.5 else 30
        concerns.append(f"{len(bursts)} large block(s) of text appeared at once; the biggest was "
                        f"{largest:.0%} of the final text. Pasting from the student's own notes is "
                        "fine, so ask where it came from.")
    else:
        positives.append("No large blocks of text appeared all at once.")
    words_per_active_min = words / max(active / 60, 1)
    if words > 150 and words_per_active_min > 60:
        score -= 10
        concerns.append(f"{words} words in about {active / 60:.0f} active minutes is faster than typical composing.")
    score = max(0, min(100, score))

    return ProcessReport(
        duration_min=round(duration, 1), active_min=round(active / 60, 1), snapshots=len(snaps) - 1,
        sessions=sessions, final_words=words, inserted=inserted, deleted=deleted,
        revision_ratio=round(revision, 3), median_rate=round(rate, 1), bursts=bursts,
        largest_burst_share=round(largest, 3), timeline=timeline, score=score,
        positives=positives, concerns=concerns,
    )
