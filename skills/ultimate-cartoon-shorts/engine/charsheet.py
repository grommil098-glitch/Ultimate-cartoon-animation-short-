"""Character test sheet (V12.2): look at new characters BEFORE using them through a production.

    python3 -m engine characters <project>      ->  <project>/work/characters_1.jpg, characters_2.jpg ...

Uses only the existing Skia puppet (engine.kit.draw_char), so the sheet shows exactly the art the renderer will draw.
Sheet 1 is a LINEUP: every cast member front-facing at the same scale on one baseline (outfit, colours, relative size,
visual consistency between characters). The following sheets show two characters each: a large front view, the key
expressions and the available body poses. It needs only story.json (no voice, no timing). It does not judge the design:
a person must still look at the sheets. Lighting, camera and shot staging are not part of it.
"""
import os
import skia
from .kit import *   # noqa: F401,F403  (draw_char, make_look, POSES, EMOTIONS, label, C, INK ...)
from .workflow import look_similarity_warnings

EXPRESSIONS = ("neutral", "happy", "sad", "shocked", "angry", "worried", "smug", "excited")
POSE_ROW = ("idle", "present", "explain", "think", "point", "celebrate", "shrug", "arms_crossed", "stressed", "hold")
BG = (236, 230, 214)
LINEUP_PER_SHEET = 6
DETAIL_PER_SHEET = 2


def describe_look(raw):
    """One readable line for a cast entry (defaults filled the same way the renderer does)."""
    d = make_look(raw)
    bits = [f"{d.get('outfit')} {raw.get('color', d.get('color'))}", f"hair {d.get('hair')}"]
    if d.get("hair") not in ("bald", "none"): bits[-1] += f" {d.get('hair_col')}"
    bits.append(f"skin {raw.get('skin', 'tan')}")
    for k in ("glasses", "moustache", "beard"):
        if d.get(k): bits.append(k)
    if d.get("hat") and d.get("hat") != "none": bits.append(f"hat {d['hat']}")
    return " · ".join(str(b) for b in bits)


def sheet_plan(cast_ids):
    """-> [('lineup', ids), ('detail', ids) ...]: the sheets that will be drawn, in order. Pure; used by the tests."""
    ids = list(cast_ids); sheets = []
    for i in range(0, len(ids), LINEUP_PER_SHEET): sheets.append(("lineup", ids[i:i + LINEUP_PER_SHEET]))
    for i in range(0, len(ids), DETAIL_PER_SHEET): sheets.append(("detail", ids[i:i + DETAIL_PER_SHEET]))
    return sheets


def figure(c, x, y, s, look, emotion="neutral", pose="idle", face=0.0):
    eyes, mouth, brow, btilt, ex = EMOTIONS[emotion]
    draw_char(c, x, y, s, look, face=face, eyes=eyes, mouth=mouth, brow=brow, brow_tilt=btilt, arms=POSES[pose], tilt=0, bob=0, squash=0,
              sweat=1.2 if ex.get("sweat") else -1, light=-1, rim=None, legs=None, pupil=ex.get("pupil", 0), sparkle=.6 if ex.get("sparkle") else 0)


def _surface(w, h):
    surf = skia.Surface(w, h); c = surf.getCanvas(); c.clear(C(BG)); return surf, c


def draw_lineup(ids, cast_raw, looks, title):
    w = 1800; h = 820; surf, c = _surface(w, h)
    label(c, title, 40, 60, 44, INK, skew=0)
    n = len(ids); step = w / max(n, 1)
    for k, cid in enumerate(ids):
        x = step * (k + .5); figure(c, x, 600, .9, looks[cid])
        label(c, cid, x, 660, 36, INK, align="center", skew=0)
        label(c, describe_look(cast_raw[cid])[:46], x, 700, 20, INK, align="center", skew=0)
    c.drawLine(40, 600, w - 40, 600, ink(3, INK, 90))
    return surf


def draw_detail(ids, cast_raw, looks, title):
    w = 2000; block = 700; h = 70 + block * len(ids); surf, c = _surface(w, h)
    label(c, title, 40, 56, 40, INK, skew=0)
    for r, cid in enumerate(ids):
        top = 70 + r * block; look = looks[cid]
        c.drawLine(30, top, w - 30, top, ink(3, INK, 80))
        label(c, cid, 40, top + 52, 40, INK, skew=0); label(c, describe_look(cast_raw[cid])[:60], 40, top + 84, 22, INK, skew=0)
        figure(c, 230, top + 650, .95, look)                       # large front view
        for i, emo in enumerate(EXPRESSIONS):
            x = 520 + i * 190; figure(c, x, top + 300, .34, look, emotion=emo); label(c, emo, x, top + 338, 22, INK, align="center", skew=0)
        poses = [p for p in POSE_ROW if p in POSES]
        for i, pz in enumerate(poses):
            x = 520 + i * 158; figure(c, x, top + 610, .34, look, pose=pz); label(c, pz, x, top + 648, 21, INK, align="center", skew=0)
    return surf


def build_sheets(story, out_dir, stem="characters"):
    """Draw the sheets for story['cast'] into out_dir. Returns (paths, warnings)."""
    cast_raw = story.get("cast", {})
    if not cast_raw: raise SystemExit("story.json has no 'cast'. Define the characters first, then run: python3 -m engine characters <project>")
    looks = {k: make_look(v) for k, v in cast_raw.items()}; os.makedirs(out_dir, exist_ok=True); paths = []
    for n, (kind, ids) in enumerate(sheet_plan(list(cast_raw)), 1):
        title = ("LINEUP (front view, same scale)" if kind == "lineup" else "DETAIL (front view, expressions, poses)") + f" · {story.get('title', '')}".rstrip(" ·")
        surf = (draw_lineup if kind == "lineup" else draw_detail)(ids, cast_raw, looks, title)
        pth = os.path.join(out_dir, f"{stem}_{n}.jpg"); surf.makeImageSnapshot().save(pth, skia.kJPEG); paths.append(pth)
    return paths, look_similarity_warnings(cast_raw)
