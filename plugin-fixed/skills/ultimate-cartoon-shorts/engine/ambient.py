"""V12.2 environment motion maths (pure Python, no Skia): where clouds, motes and smoke are at time t, and which
shots get ambient motion. Kept separate from engine/fx.py so it is unit-tested without skia-python.
Everything is a pure function of time: no random numbers, no state, so cached segments stay valid."""
import math
W = 1920

AMBIENT_AUTO = {  # set -> kinds used by "ambient": "auto" (long open shots only; close-ups and emotional pauses stay calm)
    "street": ("clouds",), "school_exterior": ("clouds",), "skyline": ("clouds", "water"), "farm": ("clouds", "dust"),
    "bedroom_window": ("dust",), "office": ("dust",), "home": ("dust",), "bedroom": ("dust",), "classroom": ("dust",),
    "school": ("dust",), "hospital": ("dust",), "supermarket": ("dust",)}
AUTO_KINDS = ("wide", "dialogue", "walk", "skyline")
AUTO_MIN_S = 3.0
CLOUD_SLOTS = ((260, 120, .8), (820, 175, 1.0), (1380, 105, .7), (1780, 190, .9))  # x, y, scale; high sky band only, above every set's rooftops
CLOUD_TINT = dict(day=('#FFFFFF', 170), dusk=('#E58A7A', 170), night=('#2C3B80', 170))


def ambient_plan(spec, root, set_name, shot_kind, dur_s):
    """-> list of {'kind': ..., **options} for one shot. spec = the shot's 'ambient' value, root = story-level 'ambient'."""
    mine = spec
    if mine in (False, "off"): return []
    if isinstance(mine, list):
        return [dict(kind=i) if isinstance(i, str) else dict(i) for i in mine]
    want_auto = mine == "auto" or (mine is None and root in ("auto", True))
    if want_auto and shot_kind in AUTO_KINDS and dur_s >= AUTO_MIN_S:
        return [dict(kind=k) for k in AMBIENT_AUTO.get(set_name or "", ())]
    return []


def cloud_x(x0, dt, s, span=W + 700):
    """Drifting cloud position: equals x0 at dt=0 and wraps smoothly (bigger clouds are nearer, so they move a little faster)."""
    return (x0 + 350 + (5.0 + 5.0 * s) * dt) % span - 350

def dust_mote(i, dt):
    """Position and alpha of mote i: bounded slow sinusoids around a fixed anchor, so it never jumps or flickers."""
    bx = (i * 397 + 131) % (W - 200) + 100; by = (i * 211 + 97) % 520 + 180
    return bx + 22 * math.sin(.35 * dt + i * 1.9), by + 14 * math.sin(.27 * dt + i * 2.3), 34 + 22 * math.sin(.6 * dt + i)

def smoke_puff(k, n, dt, rate=.28):
    """(age 0..1, alpha) of puff k of n. Alpha is 0 at age 0 and at age 1, so the loop point never pops."""
    age = (dt * rate + k / n) % 1.0
    return age, 120 * (1 - age) ** 1.4 * min(1.0, age * 8)
