"""Camera extras for the 2D engine (V12). Pure Python/NumPy: no Skia needed, fully unit-testable.

A shot's  "cam"  object keeps its V8-V11 keys (zoom, focus, rot) and gains optional V12 keys:

  "path":    [[x,y], [x,y], ...]   curved focus move through 2+ via-points (Catmull-Rom spline), replaces "focus"
  "drift":   8                     slow living sway of the camera in design px (0 = off). Holds never feel frozen.
  "kicks":   [{"at": "word", "amp": 14, "dur": 0.35, "roll": 1.2, "sound": false}]   decaying impact shakes
  "bg_blur": 6                     soft-focus background (gaussian sigma in design px, 0-16); characters stay sharp
  "bg_focus": [k0, k1]             blur mix at shot start/end: 0 = sharp, 1 = soft (default [1, 1] when bg_blur is set)
  "rack_at": "word", "rack_dur": 0.5   optional focus pull: the mix changes from k0 to k1 around this cue instead of over the shot

Everything is deterministic (no random numbers) so cached render segments stay valid.
"""
from __future__ import annotations
import math
import re

import numpy as np

MAX_BLUR = 16.0
CAM_KEYS = {"zoom", "focus", "rot", "path", "drift", "kicks", "bg_blur", "bg_focus", "rack_at", "rack_dur"}


def _ease(u):
    u = min(max(u, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * u)


def catmull_rom(points, s):
    """Point at parameter s in [0,1] along a Catmull-Rom spline that passes through every via-point."""
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) == 1: return pts[0]
    s = min(max(s, 0.0), 1.0)
    segs = len(pts) - 1
    x = s * segs; i = min(int(x), segs - 1); t = x - i
    p0 = pts[max(i - 1, 0)]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[min(i + 2, len(pts) - 1)]
    def ax(a0, a1, a2, a3):
        return 0.5 * ((2 * a1) + (-a0 + a2) * t + (2 * a0 - 5 * a1 + 4 * a2 - a3) * t * t + (-a0 + 3 * a1 - 3 * a2 + a3) * t ** 3)
    return ax(p0[0], p1[0], p2[0], p3[0]), ax(p0[1], p1[1], p2[1], p3[1])


def drift(t_local, amp, seed=0):
    """Slow, smooth, bounded sway (|dx|,|dy| <= amp). Two incommensurate periods so it never visibly loops."""
    if not amp: return 0.0, 0.0
    ph = (seed * 0.7391) % (2 * math.pi)
    return (amp * math.sin(2 * math.pi * t_local / 7.3 + ph),
            0.6 * amp * math.sin(2 * math.pi * t_local / 9.1 + 1.3 + ph * 0.5))


def kick(t, kicks):
    """Sum of decaying impact shakes at absolute time t -> (dx, dy, droll_degrees). Each is 0 outside [at, at+dur]."""
    dx = dy = dr = 0.0
    for k in kicks:
        d = float(k.get("dur", 0.35))
        if d > 0 and k["t"] <= t < k["t"] + d:
            f = (1 - (t - k["t"]) / d) ** 2
            amp = float(k.get("amp", 12.0))
            dx += amp * f * math.sin((t - k["t"]) * 90.0)
            dy += 0.75 * amp * f * math.cos((t - k["t"]) * 77.0)
            dr += float(k.get("roll", 0.0)) * f * math.sin((t - k["t"]) * 61.0)
    return dx, dy, dr


def bg_mix(t, u, cam, rack_t=None):
    """How soft the background is at this moment (0 sharp .. 1 fully blurred)."""
    if not cam.get("bg_blur"): return 0.0
    k0, k1 = (cam.get("bg_focus") or [1.0, 1.0])[:2]
    if rack_t is not None:
        d = max(0.05, float(cam.get("rack_dur", 0.5)))
        e = _ease((t - rack_t) / d)
    else:
        e = _ease(u)
    return min(max(float(k0) + (float(k1) - float(k0)) * e, 0.0), 1.0)


def blur_rgba(arr, sigma):
    """Gaussian-blur an HxWx4 uint8 image (all channels, so premultiplied images stay consistent)."""
    from scipy.ndimage import gaussian_filter
    sigma = min(max(float(sigma), 0.0), MAX_BLUR)
    if sigma <= 0: return arr
    out = gaussian_filter(arr.astype(np.float32), (sigma, sigma, 0), mode="nearest")
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def _num(v):
    try:
        return math.isfinite(float(v))
    except (TypeError, ValueError):
        return False


def _spoken_tokens(shot, timing):
    span = shot.get("s")
    if isinstance(span, int): ids = [span]
    elif isinstance(span, (list, tuple)) and len(span) >= 2: ids = list(range(int(span[0]), int(span[-1]) + 1))
    elif isinstance(span, (list, tuple)) and len(span) == 1: ids = [int(span[0])]
    else: ids = []
    smap = {int(s.get("i", -1)): s.get("text", "") for s in (timing or {}).get("sentences", [])}
    return re.findall(r"[a-z0-9']+", " ".join(smap.get(i, "") for i in ids).lower().replace("\u2019", "'"))


def _cue_found(cue, tokens):
    c = re.findall(r"[a-z0-9']+", str(cue).lower().replace("\u2019", "'"))
    return bool(c) and any(tokens[j:j + len(c)] == c for j in range(max(0, len(tokens) - len(c) + 1)))


def validate_camera(story, timing=None):
    """Return a list of error strings for malformed V12 camera keys. Empty list = OK."""
    errors = []
    for i, sh in enumerate(story.get("shots", [])):
        cam = sh.get("cam")
        if cam is None: continue
        w = f"shot {i} cam"
        if not isinstance(cam, dict): errors.append(f"{w}: must be an object"); continue
        unknown = sorted(set(cam) - CAM_KEYS)
        if unknown: errors.append(f"{w}: unknown key(s) {unknown}; supported: {sorted(CAM_KEYS)}")
        path = cam.get("path")
        if path is not None:
            if not (isinstance(path, list) and len(path) >= 2 and all(isinstance(p, (list, tuple)) and len(p) == 2 and _num(p[0]) and _num(p[1]) for p in path)):
                errors.append(f"{w}: path must be a list of at least two [x, y] points")
        if "drift" in cam and not (_num(cam["drift"]) and 0 <= float(cam["drift"]) <= 40): errors.append(f"{w}: drift must be a number from 0 to 40")
        if "bg_blur" in cam and not (_num(cam["bg_blur"]) and 0 <= float(cam["bg_blur"]) <= MAX_BLUR): errors.append(f"{w}: bg_blur must be a number from 0 to {MAX_BLUR:g}")
        bf = cam.get("bg_focus")
        if bf is not None and not (isinstance(bf, list) and len(bf) == 2 and all(_num(v) and 0 <= float(v) <= 1 for v in bf)): errors.append(f"{w}: bg_focus must be [start, end] with values from 0 to 1")
        if "rack_dur" in cam and not (_num(cam["rack_dur"]) and 0.05 <= float(cam["rack_dur"]) <= 5): errors.append(f"{w}: rack_dur must be 0.05-5 seconds")
        toks = _spoken_tokens(sh, timing) if timing else None
        def check_cue(label, cue):
            if isinstance(cue, str) and not cue.startswith("+") and toks is not None and not _cue_found(cue, toks):
                errors.append(f"{w}: {label} '{cue}' is not an exact phrase from this shot's narration")
        if "rack_at" in cam: check_cue("rack_at", cam["rack_at"])
        kicks = cam.get("kicks")
        if kicks is not None:
            if not isinstance(kicks, list): errors.append(f"{w}: kicks must be a list"); continue
            for j, k in enumerate(kicks):
                if not isinstance(k, dict) or "at" not in k: errors.append(f"{w} kick {j}: needs an object with an exact narration cue 'at'"); continue
                for key, lo, hi in (("amp", 0, 60), ("dur", 0.05, 2.0), ("roll", 0, 6)):
                    if key in k and not (_num(k[key]) and lo <= float(k[key]) <= hi): errors.append(f"{w} kick {j}: {key} must be {lo}-{hi}")
                check_cue(f"kick {j} at", k.get("at"))
    return errors
