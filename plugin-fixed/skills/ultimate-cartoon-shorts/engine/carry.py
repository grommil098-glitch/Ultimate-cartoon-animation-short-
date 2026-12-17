"""2D character-to-prop attachment ("carry"), V13.7 Phase D. Pure 2D maths, no new dependency, no per-prop code.

Story field (optional, on any entry of a shot's "props" list; old stories are unaffected):

    {"icon": "cup", "x": 700, "y": 760, "s": .5,
     "carry": [{"by": "mira", "hand": "right",        # hand: "left" | "right" = which side of the screen; omitted = nearer side
                "grab": "+1.0",                        # contact moment (any cue: seconds, fraction, exact narration phrase)
                "release": "+3.4",                     # optional; omitted = held to the end of the shot
                "place": {"x": 1300, "y": 700},        # optional: absolute centre, or {"dx":..,"dy":..} from the character's feet at release
                "rot": 0,                              # optional: angle while carried / angle when placed
                "reach": .45, "lift": .35, "place_dur": .45, "ret": .35,   # optional durations in seconds
                "grip": [0, -60]}]}                    # optional: prop centre relative to the hand, in prop pixels at s=1

Timeline of one hold: the arm reaches the prop (hand really lands on it) over `reach`; at `grab` the prop attaches, and over `lift` the hand
carries it to the carry position beside the body; while held it follows the hand exactly (walking, bobbing, leaning, sitting included);
over `place_dur` before `release` the hand carries it to `place`; at `release` it stays at `place` and the arm relaxes over `ret`.
A list of holds hands a prop on (the next hold starts from the previous place, so a prop can be passed between characters).

Everything is a pure function of (story, time, the character's body transform at that time): no state is integrated from frame to frame,
so there is no drift, and the same frame always renders the same way. Characters must stand within about 250 px of the prop to reach it;
further away the arm stops at full stretch and the prop is eased onto the hand over `lift` (it never pops).
"""
from __future__ import annotations
import math
from . import articulation as ART
from .kit import SHOULDER, _arm, lerp, ease

HANDS = {"left": 0, "right": 1}          # arms[0] is the arm drawn on the screen-left of the body
MAX_REACH = 255.0                        # body-space px from the shoulder to the hand (the longest V13.6 arm pose is about 240)
CARRY_LOCAL = {0: (-120.0, -250.0), 1: (120.0, -250.0)}   # carry position of the hand in body space
DEFAULTS = dict(reach=.45, lift=.35, place_dur=.45, ret=.35)
GROUND_Y = 150.0                         # prop pixels from a prop's centre to its base (the shadow line in draw_prop)


# ---------------------------------------------------------------- transform (mirrors the canvas calls at the top of kit.draw_char)
def body_to_world(lx, ly, x, y, s, lean=0.0, bob=0.0, squash=0.0):
    """Body-space point -> design-space point. Same chain as draw_char: translate(x,y) scale(s) rotate(lean) translate(0,-bob) scale(1+.6q, 1-q)."""
    qx = lx * (1 + squash * .6); qy = ly * (1 - squash) - bob; a = math.radians(lean); ca, sa = math.cos(a), math.sin(a)
    return x + s * (qx * ca - qy * sa), y + s * (qx * sa + qy * ca)


def world_to_body(wx, wy, x, y, s, lean=0.0, bob=0.0, squash=0.0):
    dx, dy = (wx - x) / s, (wy - y) / s; a = math.radians(-lean); ca, sa = math.cos(a), math.sin(a)
    qx, qy = dx * ca - dy * sa, dx * sa + dy * ca
    return qx / (1 + squash * .6), (qy + bob) / (1 - squash)


def arm_ik(idx, hand, max_len=MAX_REACH):
    """Lightweight 2D arm to a body-space hand point. Returns (arm spec for draw_char, clamped hand in body space).
    The elbow sits below the shoulder-hand line (a relaxed bend); the hand is clamped to max_len from the shoulder."""
    m = 1 if idx == 0 else -1; sx, sy = SHOULDER[0] * m, SHOULDER[1]; dx, dy = hand[0] - sx, hand[1] - sy; L = math.hypot(dx, dy)
    if L > max_len: dx, dy = dx * max_len / L, dy * max_len / L; L = max_len
    hx, hy = sx + dx, sy + dy
    if L < 1e-6: ex, ey = sx, sy + 20
    else:
        px, py = -dy / L, dx / L
        if py < 0: px, py = -px, -py
        bend = min(42.0, .16 * L + 10); ex, ey = (sx + hx) / 2 + px * bend, (sy + hy) / 2 + py * bend
    return ("xy", (ex * m, ey), (hx * m, hy), True), (hx, hy)


def _lerp2(a, b, k): return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def _clamp01(v): return max(0.0, min(1.0, v))


def _smooth(u): return ART.smoothstep(u)


def grip_world(grip, s, rot):
    """Offset from the hand to the prop centre in design pixels, for a prop of scale s rotated by rot degrees."""
    a = math.radians(rot); gx, gy = grip[0] * s, grip[1] * s
    return gx * math.cos(a) - gy * math.sin(a), gx * math.sin(a) + gy * math.cos(a)


def _num(v, default, where, errs, lo=None, hi=None):
    if v is None: return default
    try: f = float(v)
    except (TypeError, ValueError):
        errs.append(f"{where}: '{v}' is not a number"); return default
    if not math.isfinite(f) or (lo is not None and f < lo) or (hi is not None and f > hi):
        errs.append(f"{where}: {v} is out of range"); return default
    return f


def validate_carry(story, timing=None):
    """Errors (list of strings) for the optional prop 'carry' field. [] for stories that do not use it."""
    errs = []
    for si, shot in enumerate(story.get("shots", []) or []):
        ids = {c.get("id") for c in shot.get("chars", []) or []}
        if shot.get("who"): ids.add(shot["who"])
        for pi, p in enumerate(shot.get("props", []) or []):
            evs = p.get("carry")
            if evs is None: continue
            if isinstance(evs, dict): evs = [evs]
            if not isinstance(evs, list) or not evs: errs.append(f"shot {si} prop {pi}: carry must be an object or a non-empty list of objects"); continue
            for ei, ev in enumerate(evs):
                w = f"shot {si} prop {pi} ({p.get('icon')}) carry {ei}"
                if not isinstance(ev, dict): errs.append(f"{w}: must be an object"); continue
                if ev.get("by") not in ids: errs.append(f"{w}: 'by' must be the id of a character in this shot ({sorted(i for i in ids if i)})")
                if ev.get("grab") is None: errs.append(f"{w}: 'grab' (the contact moment) is required")
                if ev.get("hand") not in (None, "left", "right"): errs.append(f"{w}: hand must be 'left' or 'right'")
                for k in DEFAULTS: _num(ev.get(k), None, f"{w}: {k}", errs, lo=0.05 if k != "ret" else 0.0, hi=5)
                _num(ev.get("rot"), None, f"{w}: rot", errs)
                g = ev.get("grip")
                if g is not None and not (isinstance(g, (list, tuple)) and len(g) == 2): errs.append(f"{w}: grip must be [x, y]")
                pl = ev.get("place")
                if pl is not None:
                    if not isinstance(pl, dict): errs.append(f"{w}: place must be an object with x,y or dx,dy")
                    else:
                        for k in ("x", "y", "dx", "dy", "rot"): _num(pl.get(k), None, f"{w}: place.{k}", errs)
                        if ("x" in pl) != ("y" in pl): errs.append(f"{w}: place needs both x and y (or use dx/dy)")
                if pl is not None and ev.get("release") is None: errs.append(f"{w}: place needs a release moment")
    return errs


class Hold:
    __slots__ = ("pi", "key", "p", "actor", "idx", "t0", "tg", "tr", "reach", "lift", "place_dur", "ret", "grip", "hold_rot", "place_spec",
                 "s", "rest_pos", "rest_rot", "place_pos", "place_rot", "contact", "carry_local", "pull")


class CarryPlan:
    """Resolves a shot's prop carries once (lazily, after the actors exist) and answers per-frame questions deterministically."""

    def __init__(self, shot):
        self.shot = shot; self.holds = []; self.by_prop = {}; self.frame = {}; self._ready = False
        self.active = any(p.get("carry") for p in (shot.spec.get("props", []) or []))

    # -------------------------------------------------------------- setup
    def _build(self):
        if self._ready: return
        self._ready = True; sh = self.shot
        for pi, p in enumerate(sh.spec.get("props", []) or []):
            evs = p.get("carry")
            if not evs: continue
            evs = [evs] if isinstance(evs, dict) else list(evs); chain = []
            for ei, ev in enumerate(evs):
                actor = next((a for a in sh.actors if a.d.get("id") == ev.get("by")), None)
                if actor is None: raise ValueError(f"prop carry: character '{ev.get('by')}' is not in this shot")
                h = Hold(); h.pi, h.key, h.p, h.actor = pi, (pi, ei), p, actor
                h.reach = float(ev.get("reach", DEFAULTS["reach"])); h.lift = float(ev.get("lift", DEFAULTS["lift"]))
                h.place_dur = float(ev.get("place_dur", DEFAULTS["place_dur"])); h.ret = float(ev.get("ret", DEFAULTS["ret"]))
                h.tg = sh.cue(ev.get("grab"), 0.0); h.t0 = max(sh.t0, h.tg - h.reach)
                h.tr = sh.cue(ev.get("release"), 0.0) if ev.get("release") is not None else None
                if h.tr is not None and h.tr < h.tg + h.lift: h.tr = h.tg + h.lift   # a release can never precede the lift
                g = ev.get("grip", (0, -60)); h.grip = (float(g[0]), float(g[1])); h.hold_rot = float(ev.get("rot", 0.0)); h.place_spec = ev.get("place")
                h.s = float(p.get("s", .6)); h.rest_pos = h.rest_rot = h.place_pos = h.place_rot = h.contact = None
                if ev.get("hand") in HANDS: h.idx = HANDS[ev["hand"]]
                else: h.idx = None
                h.carry_local = None; chain.append(h)
            for k, h in enumerate(chain):
                if k == 0:
                    bx, by, brot, _sc = sh.prop_base(p, h.tg); h.rest_pos, h.rest_rot = (bx, by), brot
                else:
                    pr = chain[k - 1]; h.rest_pos, h.rest_rot = pr.place_pos, pr.place_rot
                if h.idx is None: h.idx = 0 if h.rest_pos[0] < h.actor.motion_at(h.tg)["x"] else 1
                h.carry_local = CARRY_LOCAL[h.idx]
                gw = grip_world(h.grip, h.s, h.rest_rot); h.contact = (h.rest_pos[0] - gw[0], h.rest_pos[1] - gw[1])
                m0 = h.actor.motion_at(h.tg); cs_ = h.actor.s * m0["scale"]; shx = m0["x"] + (-1 if h.idx == 0 else 1) * 56 * cs_; shy = m0["y"] + SHOULDER[1] * cs_
                excess = max(0.0, math.hypot(h.contact[0] - shx, h.contact[1] - shy) - MAX_REACH * cs_)
                h.pull = h.lift + excess / 700.0   # a prop beyond reach is eased onto the hand at no more than ~1000 px/s, never flung
                if h.tr is not None:
                    pl = h.place_spec or {}; m = h.actor.motion_at(h.tr)
                    if "x" in pl and "y" in pl: h.place_pos = (float(pl["x"]), float(pl["y"]))
                    else:
                        side = -1 if h.idx == 0 else 1
                        h.place_pos = (m["x"] + float(pl.get("dx", side * 110.0)), m["y"] - GROUND_Y * h.s + float(pl.get("dy", 0.0)))
                    h.place_rot = float(pl.get("rot", 0.0))
                else: h.place_pos, h.place_rot = None, h.hold_rot
                self.holds.append(h)
            self.by_prop[pi] = chain

    # -------------------------------------------------------------- per-frame: arms
    def arm_overrides(self, actor, t, st, neutral):
        """{arm index: arm spec} for the actor's hands that are reaching, carrying or placing at time t. st = dict(x, y, s, lean, bob, sq)
        is the body transform the actor is about to be drawn with; neutral = the arm specs it would otherwise use."""
        if not self.active: return {}
        self._build(); out = {}
        for h in self.holds:
            if h.actor is not actor or t < h.t0: continue
            if h.tr is not None and t > h.tr + h.ret: continue
            tgt, w = self._hand_goal(h, t, st)
            spec, hand = arm_ik(h.idx, tgt)
            if w < 1:
                en, hn, _show = _arm(neutral[h.idx]); m = 1 if h.idx == 0 else -1
                e = _lerp2(en, spec[1], w); hh = _lerp2(hn, spec[2], w); spec = ("xy", e, hh, True)
                hand = (hh[0] * m, hh[1])
            out[h.idx] = spec
            wx, wy = body_to_world(hand[0], hand[1], st["x"], st["y"], st["s"], st["lean"], st["bob"], st["sq"]); self.frame[h.key] = (t, (wx, wy), st["s"], actor.look.get("skin"))
        return out

    def _hand_goal(self, h, t, st):
        w2b = lambda pt: world_to_body(pt[0], pt[1], st["x"], st["y"], st["s"], st["lean"], st["bob"], st["sq"])
        if t < h.tg: return w2b(h.contact), _smooth((t - h.t0) / max(1e-6, h.tg - h.t0))
        if t < h.tg + h.lift: return _lerp2(w2b(h.contact), h.carry_local, ease(_clamp01((t - h.tg) / h.lift))), 1.0
        if h.tr is None or t < h.tr - h.place_dur: return h.carry_local, 1.0
        place_hand = (h.place_pos[0] - grip_world(h.grip, h.s, h.place_rot)[0], h.place_pos[1] - grip_world(h.grip, h.s, h.place_rot)[1])
        if t <= h.tr: return _lerp2(h.carry_local, w2b(place_hand), ease(_clamp01((t - (h.tr - h.place_dur)) / h.place_dur))), 1.0
        return w2b(place_hand), 1.0 - _smooth((t - h.tr) / max(1e-6, h.ret))

    # -------------------------------------------------------------- per-frame: props
    def held_hand(self, pi, t):
        """(x, y, character scale, skin colour) of the hand gripping prop pi at time t, to redraw it in front of the prop; None when not held."""
        if not self.active: return None
        self._build()
        for h in self.by_prop.get(pi, ()):
            if h.tg <= t and (h.tr is None or t <= h.tr):
                fr = self.frame.get(h.key)
                if fr is not None and abs(fr[0] - t) < 1e-9: return fr[1][0], fr[1][1], fr[2], fr[3]
        return None

    def prop_state(self, pi, t):
        """(x, y, rot) for a carried prop at time t, or None when the prop is not (yet) under carry control (draw it with its own motion)."""
        if not self.active: return None
        self._build(); chain = self.by_prop.get(pi)
        if not chain: return None
        if t < chain[0].tg: return None
        cur = None
        for h in chain:
            if t < h.tg: break
            cur = h
        if cur is None: return None
        h = cur
        if h.tr is not None and t > h.tr: return h.place_pos[0], h.place_pos[1], h.place_rot
        fr = self.frame.get(h.key)
        if fr is None or abs(fr[0] - t) > 1e-9: pos, rot = h.rest_pos, h.rest_rot; follow = None   # actor not drawn this frame: keep the prop where it was
        else:
            rot = lerp(h.rest_rot, h.hold_rot, ease(_clamp01((t - h.tg) / h.pull)))
            gw = grip_world(h.grip, h.s, rot); follow = (fr[1][0] + gw[0], fr[1][1] + gw[1])
        if follow is not None:
            pull = ease(_clamp01((t - h.tg) / h.pull)); pos = _lerp2(h.rest_pos, follow, pull)
            if h.tr is not None and t > h.tr - h.place_dur:
                q = ease(_clamp01((t - (h.tr - h.place_dur)) / h.place_dur)); pos = _lerp2(pos, h.place_pos, q); rot = lerp(rot, h.place_rot, q)
        return pos[0], pos[1], rot
