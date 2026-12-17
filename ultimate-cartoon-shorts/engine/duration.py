"""ULTIMATE CARTOON SHORTS ENGINE V13 — duration planning.

Pure Python (no Skia). The four approved duration ranges are fixed:

  1) 30–60 seconds   2) 60–90 seconds   3) 90–120 seconds   4) 120–150 seconds

The actual narration duration is the final timing authority. Word-count estimates are a
guide for Stage 3 only — never a replacement for measuring the aligned voiceover.
The voiceover is never stretched or cut to hit a wrong number.
"""
from __future__ import annotations

RANGES = (
    (30, 60),
    (60, 90),
    (90, 120),
    (120, 150),
)

WORDS_PER_MINUTE = 150   # guide only; varied for excitement (140–160); see references/duration.md


def ranges():
    return list(RANGES)


def estimate_words(seconds, wpm=WORDS_PER_MINUTE):
    """-> estimated target word count for the narration (guide, not authority)."""
    return int(round(seconds * wpm / 60.0))


def words_needed_for(seconds, wpm=WORDS_PER_MINUTE):
    return estimate_words(seconds, wpm)


def bucket_for(seconds, wpm=WORDS_PER_MINUTE):
    """-> (bucket_index, bucket_label, estimate_words) — the range this estimate aims at."""
    for i, (lo, hi) in enumerate(RANGES):
        if lo <= seconds <= hi:
            return i + 1, f"{lo}–{hi}s", estimate_words(seconds, wpm)
    return None, None, None


def check_seconds(seconds):
    """-> list of warnings (empty = inside one of the approved ranges)."""
    warns = []
    if seconds is None:
        warns.append("no duration provided")
        return warns
    if seconds <= 0:
        warns.append("duration must be positive")
        return warns
    if not any(lo <= seconds <= hi for lo, hi in RANGES):
        warns.append(f"duration {seconds}s is outside the approved ranges {RANGES}. Pick one of: {', '.join(f'{lo}-{hi}s' for lo, hi in RANGES)}")
    return warns


def check_words(words):
    """-> (estimate_seconds, fits) — a word-count guide; actual measured narration is the authority."""
    if not words or words <= 0:
        return 0.0, False
    est = words / WORDS_PER_MINUTE * 60.0
    fits = any(lo <= est <= hi for lo, hi in RANGES)
    return est, fits


def range_labels():
    return [f"{i + 1}) {lo}–{hi} seconds" for i, (lo, hi) in enumerate(RANGES)]
