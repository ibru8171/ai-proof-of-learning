"""Optional: answer the viva by voice. Speech-to-text runs on this computer (faster-whisper)."""
from __future__ import annotations

import importlib.util
import os
import tempfile
from functools import lru_cache
from typing import Optional


def can_listen() -> bool:
    return importlib.util.find_spec("faster_whisper") is not None


@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel
    return WhisperModel(os.getenv("WHISPER_MODEL", "small"), device="cpu", compute_type="int8")


def transcribe(audio: bytes) -> Optional[str]:
    if not can_listen() or not audio:
        return None
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(audio)
        path = tmp.name
    try:
        segments, _ = _model().transcribe(path)
        return " ".join(s.text.strip() for s in segments).strip() or None
    finally:
        os.unlink(path)
