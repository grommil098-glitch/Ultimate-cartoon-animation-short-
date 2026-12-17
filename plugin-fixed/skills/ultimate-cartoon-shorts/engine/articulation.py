"""2D character articulation helpers (V13.7). Pure Python, no Skia: every function is deterministic and unit-testable.

These extend the existing puppet (engine/kit.py draw_char, engine/shots.py Actor); they do not replace anything.
All angles are degrees, all times seconds, all positions design pixels. Nothing here uses random numbers.

  trapezoid(u, r)                  position fraction of a move with an acceleration and a braking phase (walk start/stop)
  gait_envelope(t, t0, t1, ramp)   0..1 strength of a walk/run cycle (legs, arm swing, bob) so cycles ease in and out
  anticipation(t, t_start, ...)    small wind-up bump before a movement and release just after it starts
  follow_through(t, t_end, ...)    damped overshoot after a movement stops
  blink_phase(t, period, phase)    0 open, 1 half-closed, 2 closed; every third blink is a double blink
  saccade(t, phase)                tiny idle eye drift (x, y in -1..1) so held characters are not dead-eyed
  dir_vector(dx, dy)               eye-direction vector (-1..1) from a head-to-target offset
  LOOK_DIRS                        named eye directions
  react(kind, u)                   short emotional reactions: startle, nod, shake, double_take, flinch
  visemes(word, span)              mouth-shape sequence for one spoken word (open/wide/o/flat/mid), at least 0.09 s per shape
  viseme_at(word, span, u)         the shape at progress u through the word
  mouth_shape(loud, viseme)        combine the voice-loudness class (open/mid/closed) with the word's shape; None when the voice is silent
  speech_emphasis(word, u)         brow lift / head dip on questions, exclamations and ALL-CAPS words
"""
from __future__ import annotations
import math

LOOK_DIRS = {
    "center": (0.0, 0.0), "camera": (0.0, 0.0), "left": (-1.0, 0.0), "right": (1.0, 0.0), "up": (0.0, -1.0), "down": (0.0, 1.0),
    "up_left": (-.8, -.8), "up_right": (.8, -.8), "down_left": (-.8, .8), "down_right": (.8, .8),
}
REACT_KINDS = {"startle": 0.7, "nod": 0.8, "shake": 0.9, "double_take": 1.0, "flinch": 0.6}


def clamp(v, lo=0.0, hi=1.0): return max(lo, min(hi, v))
def smoothstep(u): u = clamp(u); return u * u * (3 - 2 * u)
def lerp(a, b, k): return a + (b - a) * k


def trapezoid(u: float, r: float = 0.15) -> float:
    """Position fraction 0..1 for a move that accelerates over the first r of its time, cruises, and brakes over the last r.
    Same start and end as a straight lerp, but the character does not appear at full speed on the first frame."""
    u = clamp(u); r = clamp(r, 0.001, 0.49); vmax = 1.0 / (1.0 - r)
    if u < r: return vmax * u * u / (2 * r)
    if u < 1 - r: return vmax * (r / 2 + (u - r))
    d = 1 - u
    return 1 - vmax * d * d / (2 * r)


def gait_envelope(t: float, t_start: float, t_end: float, ramp: float = 0.25) -> float:
    """1 while cruising, easing 0 -> 1 over `ramp` s after t_start and 1 -> 0 over `ramp` s before t_end. 0 outside."""
    if t <= t_start or t >= t_end: return 0.0
    ramp = min(ramp, (t_end - t_start) / 2)
    if ramp <= 0: return 1.0
    return smoothstep(min((t - t_start) / ramp, (t_end - t) / ramp))


def anticipation(t: float, t_start: float, lead: float = 0.18, release: float = 0.15) -> float:
    """0..1 bump: rises over `lead` s before t_start (wind-up), falls over `release` s after it (the move takes over)."""
    if t < t_start - lead or t >= t_start + release: return 0.0
    if t < t_start: return smoothstep((t - (t_start - lead)) / lead)
    return 1.0 - smoothstep((t - t_start) / release)


def follow_through(t: float, t_end: float, dur: float = 0.45) -> float:
    """Damped overshoot after a movement ends: forward first, a small rebound, then rest. 0 outside [t_end, t_end+dur)."""
    if t < t_end or t >= t_end + dur: return 0.0
    u = (t - t_end) / dur
    return (1 - u) ** 2 * math.sin(2 * math.pi * u)


def blink_phase(t: float, period: float = 2.5, phase: float = 0.0) -> int:
    """0 open, 1 half-closed (eyelid moving), 2 closed. A blink lasts ~0.12 s; every third blink repeats once 0.26 s later."""
    x = t + phase; n = math.floor(x / period); loc = x - n * period
    wins = [0.0] + ([0.26] if n % 3 == 2 else [])
    for w in wins:
        d = loc - w
        if 0 <= d < 0.12: return 1 if (d < 0.03 or d >= 0.09) else 2
    return 0


def _h(n: int, m: int) -> int: return (n * 2654435761 % 4294967296) % m


def saccade(t: float, phase: float = 0.0, hold: float = 1.4, amp: float = 0.35):
    """Slow idle eye drift: the gaze holds a small offset ~hold s, then flicks (over 0.08 s) to the next. Deterministic."""
    x = t / hold + phase; i = math.floor(x); loc = (x - i) * hold
    def pt(k): return ((_h(k * 3 + 1, 11) - 5) / 5.0 * amp, (_h(k * 5 + 2, 7) - 3) / 3.0 * amp * .55)
    a, b = pt(i - 1), pt(i); k = smoothstep(loc / 0.08)
    return lerp(a[0], b[0], k), lerp(a[1], b[1], k)


def dir_vector(dx: float, dy: float, sx: float = 260.0, sy: float = 220.0):
    """Eye direction (-1..1, +y down) for a target offset (dx, dy) in design px from the character's head."""
    return clamp(dx / sx, -1.0, 1.0), clamp(dy / sy, -1.0, 1.0)


def react(kind: str, u: float) -> dict:
    """Reaction pose at progress u in 0..1. Keys (all optional, additive): face (head turn), nod, tilt (deg), squash, lean (deg),
    brow, eyes ('wide'/'closed' override)."""
    u = clamp(u); out = {}
    if kind == "startle":
        k = math.exp(-4.5 * u); out = dict(squash=-.07 * k, nod=-.7 * k, lean=-3.5 * k, brow=.6 * k)
        if u < .55: out["eyes"] = "wide"
    elif kind == "nod":
        out = dict(nod=.9 * math.sin(2 * math.pi * 2 * u) * (1 - u))
    elif kind == "shake":
        s = math.sin(2 * math.pi * 2.5 * u) * (1 - u)
        out = dict(face=.55 * s, tilt=2.0 * s)
    elif kind == "double_take":
        if u < .45: out = dict(face=-.5 * smoothstep(u / .15), brow=.2)
        else:
            k = math.exp(-6 * (u - .45)); out = dict(face=.3 * k, squash=-.05 * k, brow=.7 * k, nod=-.4 * k)
            if u < .8: out["eyes"] = "wide"
    elif kind == "flinch":
        k = math.exp(-5 * u); out = dict(lean=-4 * k, squash=.06 * k, nod=-.4 * k)
        if u < .25: out["eyes"] = "closed"
    return out


# ---------------------------------------------------------------- V13.7 word-driven mouth shapes and speech emphasis
_DIGRAPH = {"oo": "o", "ou": "o", "ow": "o", "ew": "o", "aw": "o", "au": "o", "oa": "o", "ue": "o", "ui": "o",
            "ee": "wide", "ea": "wide", "ie": "wide", "ei": "wide", "ay": "wide", "ai": "wide"}
_SINGLE = {"a": "open", "e": "wide", "i": "wide", "o": "o", "u": "o", "w": "o"}


def visemes(word: str, span: float = 0.4) -> list:
    """Mouth-shape sequence for a word, derived from its letters (no audio model needed): vowels pick open / wide (ee) / o (oo),
    lip-closing consonants (m b p) pick flat, f/v pick mid. Shapes are thinned so each is held at least 0.09 s for a word lasting `span` s."""
    w = "".join(ch for ch in str(word).lower() if ch.isalpha())
    if len(w) > 2 and w.endswith("e") and w[-2] not in "aeiouy" and any(c in "aeiouy" for c in w[:-1]): w = w[:-1]   # silent final e
    seq = []; i = 0
    while i < len(w):
        d = w[i:i + 2]
        if d in _DIGRAPH: tok = _DIGRAPH[d]; i += 2
        else:
            ch = w[i]; i += 1
            tok = _SINGLE.get(ch) or ("wide" if ch == "y" and i == len(w) else "flat" if ch in "mbp" else "mid" if ch in "fv" else None)
        if tok and (not seq or seq[-1] != tok): seq.append(tok)
    if not seq: seq = ["mid"]
    n = max(1, min(len(seq), int(span / 0.09)))
    if n < len(seq):
        keep = sorted({round(k * (len(seq) - 1) / (n - 1)) for k in range(n)}) if n > 1 else [0]
        seq = [seq[k] for k in keep]
    return seq


def viseme_at(word: str, span: float, u: float) -> str:
    seq = visemes(word, span); return seq[min(len(seq) - 1, int(clamp(u) * len(seq)))]


def mouth_shape(loud: str, vis: str):
    """Combine the voice loudness class ('open'/'mid'/'closed') with a word shape. None means the voice is silent: keep the resting mouth."""
    if loud == "closed" or loud is None: return None
    if vis in ("flat", "mid"): return vis
    if loud == "mid" and vis == "open": return "mid"
    return vis


def speech_emphasis(word: str, u: float) -> dict:
    """Small facial emphasis while a word is spoken: brow lift for '?', brow lift plus a head dip for '!' and ALL-CAPS words."""
    raw = str(word); letters = [c for c in raw if c.isalpha()]; k = math.sin(math.pi * clamp(u)) ** 2; out = {}
    if "!" in raw or (len(letters) >= 2 and all(c.isupper() for c in letters)): out = dict(brow=.4 * k, nod=.35 * k)
    elif "?" in raw: out = dict(brow=.3 * k, nod=0.0)
    return out
