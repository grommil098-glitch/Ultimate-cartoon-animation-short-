"""Shot library. Each shot is built from its story.json spec + timeline, and drawn per frame:
world (cached background + actors + world props) -> lighting -> overlays -> grade -> screen overlays."""
import math, random
import skia
from .kit import *
import sys
from .camera import catmull_rom, drift as cam_drift, kick as cam_kick, bg_mix, blur_rgba
from .sets import SETS, block
from .props import DOCS, draw_prop, sleeve, bills, arrow
from .fx import poplabel, stamp, tag, lower_third, typed, ring, bubble, number_badge, ambient_plan, draw_ambient, draw_puff
from .actor_motion import evaluate_actions
from . import articulation as ART
from .carry import CarryPlan

PADX, PADY = 420, 260
LABEL_SLOTS = [(330, -5), (560, 4), (780, -3), (200, 5)]


def colr(v, d=LIME): return NAMED.get(v, v) if v else d


class Actor:
    """A cast member with pose beats, cue-driven body actions, blinks and voice lip-sync."""
    def __init__(self, shot, d, x, y, s, face):
        self.sh = shot; self.d = d; self.look = shot.cast[d["id"]]; self.x = d.get("x", x); self.y = y; self.s = d.get("s", s)
        self.face = d.get("face", face); self.ph = (sum(map(ord, d["id"])) % 17) / 3.0
        self.base = dict(pose=d.get("pose", "idle"), emotion=d.get("emotion", "neutral"), face=self.face, look=d.get("look"), head=d.get("head", 0), look_r=d.get("look_r"))
        self.beats = sorted([dict(b, t=shot.cue(b.get("at"))) for b in shot.spec.get("beats", []) if b.get("who", d["id"]) == d["id"]]
                            + [dict(b, t=shot.cue(b.get("at"))) for b in d.get("beats", [])], key=lambda b: b["t"])
        self.reacts = [(b["t"], b["react"]) for b in self.beats if b.get("react") in ART.REACT_KINDS]   # V13.7 optional beat key
        self._mv = None
        _talk = d.get("talk", shot.spec.get("talk") if shot.spec.get("who") == d["id"] else None)
        self.talk = shot.tl.talk_spans(shot.sh, _talk)
        self.talk_words = shot.tl.talk_words(shot.sh, _talk)   # V13.7: per-word spans for word-driven mouth shapes
        self.visemes_on = bool(d.get("visemes", getattr(shot.tl, "story", {}).get("visemes", True)))
        self.walk = d.get("walk"); self.enter = d.get("enter"); self.exit = d.get("exit")
        self.actions = [dict(a, _t=shot.cue(a.get("at"))) for a in d.get("actions", [])]
        self.start_hidden = any(a.get("type") == "materialize" and a.get("start_hidden") for a in self.actions)
        self.head = (self.x, self.y - 420 * self.s)

    def state(self, t):
        st = dict(self.base); prev = dict(self.base); tb = self.sh.t0
        for b in self.beats:
            if t >= b["t"]:
                prev = dict(st); tb = b["t"]
                for k in ("pose", "emotion", "face", "look", "head", "look_r"):
                    if k in b: st[k] = b[k]
        return st, prev, tb

    def base_position(self, t):
        t0, t1 = self.sh.t0, self.sh.t1; x = float(self.x); y = float(self.y); walking = False
        if self.walk:
            u = K(t, t0 + .1, max(.5, (t1 - t0) - .4)); x = lerp(self.walk[0], self.walk[1], ART.trapezoid(u, .14)); walking = 0 < u < 1
        elif self.enter:
            u = K(t, t0, 1.1); x0 = -260 if self.enter == "left" else W + 260; x = lerp(x0, self.x, ease_out(u)); walking = u < .97
        if self.exit:
            u = K(t, t1 - 1.1, 1.0); x1 = -300 if self.exit == "left" else W + 300
            if u > 0: x = lerp(x, x1, u * u); walking = True
        return x, y, walking

    def base_span(self, t):
        """(start, end) of the entry/exit/path walk that is active, for the gait envelope; None if the actor is not on such a walk."""
        t0, t1 = self.sh.t0, self.sh.t1
        if self.exit and t >= t1 - 1.1: return (t1 - 1.1, t1)
        if self.walk: s = t0 + .1; return (s, s + max(.5, (t1 - t0) - .4))
        if self.enter: return (t0, t0 + 1.1)
        return None

    def base_dir(self):
        if self.exit: return 1 if self.exit == "right" else -1
        if self.walk: return 1 if self.walk[1] >= self.walk[0] else -1
        if self.enter: return 1 if self.enter == "left" else -1
        return 0

    def moves(self):
        """[(start, end, direction)] of every walk/run the actor makes in this shot (cached; deterministic)."""
        if self._mv is None:
            t0, t1 = self.sh.t0, self.sh.t1; out = []
            if self.walk: s = t0 + .1; out.append((s, s + max(.5, (t1 - t0) - .4), 1 if self.walk[1] >= self.walk[0] else -1))
            for a in self.actions:
                if a.get("type") in ("run", "walk_to", "move_to", "step_back"):
                    dest = a.get("to") if isinstance(a.get("to"), dict) else {}; tx = a.get("to_x", dest.get("x"))
                    if tx is None: continue
                    sx = self.motion_at(a["_t"])["x"]
                    out.append((a["_t"], a["_t"] + max(.001, float(a.get("duration", .9))), 1 if float(tx) >= sx else -1))
            self._mv = out
        return self._mv

    def look_vec(self, spec, t):
        """Eye direction for a beat's "look": a named direction, a character id in this shot (eye tracking), or an [x, y] point."""
        if spec is None: return None
        hx, hy = self.base_position(t)[:2]; hy -= 420 * self.s
        if isinstance(spec, str):
            if spec in ART.LOOK_DIRS: return ART.LOOK_DIRS[spec]
            tg = next((a for a in self.sh.actors if a.d.get("id") == spec and a is not self), None)
            if tg is None: return None
            tx, ty = tg.base_position(t)[:2]; return ART.dir_vector(tx - hx, ty - 420 * tg.s - hy)
        if isinstance(spec, dict) and "x" in spec and "y" in spec: return ART.dir_vector(float(spec["x"]) - hx, float(spec["y"]) - hy)
        if isinstance(spec, (list, tuple)) and len(spec) == 2: return ART.dir_vector(float(spec[0]) - hx, float(spec[1]) - hy)
        return None

    def motion_at(self, t):
        x, y, base_walking = self.base_position(t)
        alpha = float(self.d.get("alpha", 1.0))
        if self.start_hidden and not any(t >= a["_t"] for a in self.actions if a.get("type") == "materialize"):
            alpha = 0.0
        def target_position(cid):
            target = next((a for a in self.sh.actors if a.d.get("id") == cid), None)
            return target.base_position(t)[:2] if target and target is not self else None
        motion = evaluate_actions(self.actions, t, x, y, alpha=alpha, target_position=target_position)
        motion["walking"] = motion["walking"] or base_walking
        return motion

    def word_at(self, t):
        """(word text, progress 0..1, span seconds) of the word being spoken at t, or None."""
        for a, b, w in self.talk_words:
            if a - .02 <= t < b: return w, max(0.0, min(1.0, (t - a) / max(1e-6, b - a))), b - a
        return None

    def mouth_at(self, t):
        for a, b in self.talk:
            if a - .02 <= t <= b: return self.sh.mouth(t)
        return None

    def draw(self, c, t):
        st, prev, tb = self.state(t); t0, t1 = self.sh.t0, self.sh.t1
        eyes, mouth, brow, btilt, ex = EMOTIONS.get(st["emotion"], EMOTIONS["neutral"])
        k = K(t, tb, .3); pa = POSES.get(prev["pose"], POSES["idle"]); pb = POSES.get(st["pose"], POSES["idle"])
        arms = tuple((pa[i], pb[i], k) if pa[i] != pb[i] and k < 1 else pb[i] for i in range(2))
        face = lerp(prev["face"], st["face"], back(k, 1.2)) if prev["face"] != st["face"] else st["face"]
        motion = self.motion_at(t); x, y = motion["x"], motion["y"]
        scale = self.s * motion["scale"]; legs = None; walking = motion["walking"] or motion["running"]
        bob = 2 + 2 * math.sin(t * 3 + self.ph); tilt = 1.4 * math.sin(t * 2.2 + self.ph)
        lean = nod = asw = sqx = 0.0; brow2 = ex.get("brow2")
        # --- V13.7 facial: eyebrows blend between emotions; eyes pass through half-closed on a change
        if tb > t0 and prev["emotion"] != st["emotion"]:
            peyes, _pm, pbrow, pbtilt, pex = EMOTIONS.get(prev["emotion"], EMOTIONS["neutral"]); kk = ease(K(t, tb, .2)); brow_t = brow
            brow = lerp(pbrow, brow, kk); btilt = lerp(pbtilt, btilt, kk)
            if "brow2" in ex or "brow2" in pex: brow2 = lerp(pex.get("brow2", pbrow), ex.get("brow2", brow_t), kk)
            if t - tb < .06 and peyes != eyes and "closed" not in (peyes, eyes): eyes = "half"
        # --- V13.7 turning (action "turn") and eye direction / tracking (beat key "look")
        if motion.get("face_to") is not None:
            f0 = motion["face_from"] if motion["face_from"] is not None else face; face = lerp(f0, motion["face_to"], back(motion["face_k"], 1.2))
        vc = self.look_vec(st.get("look"), t); vp = self.look_vec(prev.get("look"), t)
        if vc is None and vp is None: lookv = ART.saccade(t, self.ph)
        else:
            vc = vc or (0.0, 0.0); vp = vp or (0.0, 0.0); kl = ease(K(t, tb, .12))
            lookv = (lerp(vp[0], vc[0], kl), lerp(vp[1], vc[1], kl)); face = max(-1.0, min(1.0, face + lookv[0] * .3)); tilt -= lookv[1] * 2
        vcr = self.look_vec(st.get("look_r"), t); vpr = self.look_vec(prev.get("look_r"), t); look2 = None   # V13.7 optional separate right-eye direction
        if vcr is not None or vpr is not None:
            vcr = vcr or (0.0, 0.0); vpr = vpr or (0.0, 0.0); kr = ease(K(t, tb, .12)); look2 = (lerp(vpr[0], vcr[0], kr), lerp(vpr[1], vcr[1], kr))
        tilt += lerp(float(prev.get("head", 0) or 0), float(st.get("head", 0) or 0), ease(K(t, tb, .25)))
        # --- gait: the cycle eases in and out; arms swing; body leans; anticipation before, follow-through after
        env = 0.0; start = t0
        if walking:
            spans = []
            if motion["walking"] or motion["running"]: spans.append((motion["move_t0"], motion["move_end"] if motion["move_end"] is not None else t + 1.0))
            bs = self.base_span(t)
            if bs: spans.append(bs)
            if spans:
                start, end = max(spans, key=lambda sp: ART.gait_envelope(t, sp[0], sp[1])); env = ART.gait_envelope(t, start, end)
            run = motion["running"]; speed = 18 if run else 11; ph = (t - start) * speed
            legs = walk_legs(ph, stride=(66 if run else 46) * env, lift=(34 if run else 20) * env)
            bob = lerp(bob, (12 if run else 7) * abs(math.sin(ph)), env); tilt = lerp(tilt, (6 if run else 3) * math.sin(ph), env)
            asw = math.sin(ph) * env * .9
            dr = motion["direction"] or self.base_dir()
            lean += dr * (5.0 if run else 1.6) * env
            if "face" not in self.d and dr: face = lerp(face, .7 * dr, ART.smoothstep(env * 1.6))
        else:
            sqx += .012 * math.sin(2 * math.pi * t / 3.4 + self.ph); lean += .5 * math.sin(t * .45 + self.ph); asw = .08 * math.sin(t * 1.4 + self.ph)
        for (a_, b_, dr_) in self.moves():
            an = ART.anticipation(t, a_); lean -= dr_ * 4 * an; sqx += .05 * an; lean += dr_ * 4 * ART.follow_through(t, b_)
        for act in self.actions:
            if act.get("type") == "jump":
                ja = act["_t"]; jd = max(.1, float(act.get("duration", .9))); sqx += .09 * ART.anticipation(t, ja, .16, .08)
                if ja <= t < ja + jd: sqx -= .05 * math.sin(math.pi * (t - ja) / jd)
        # --- V13.7 reactions (beat key "react")
        eyes_o = None
        for rt, kind in self.reacts:
            dur = ART.REACT_KINDS[kind]
            if rt <= t < rt + dur:
                r = ART.react(kind, (t - rt) / dur); face += r.get("face", 0); nod += r.get("nod", 0); tilt += r.get("tilt", 0)
                sqx += r.get("squash", 0); lean += r.get("lean", 0); brow += r.get("brow", 0); eyes_o = r.get("eyes", eyes_o)
        tilt += motion["tremble_angle"]
        bob += abs(motion["tremble_y"]) * .25
        m = self.mouth_at(t); wd = self.word_at(t) if (m and self.visemes_on) else None
        if m:
            vshape = ART.mouth_shape(m, ART.viseme_at(wd[0], wd[2], wd[1])) if wd else None   # V13.7: the word being spoken picks the shape
            mouth = vshape or {'open': 'open', 'mid': 'mid', 'closed': mouth if mouth in ('smile', 'smirk', 'flat', 'grin', 'gritted') else 'flat'}[m]
            bob += 3 if m == 'open' else 0
            if wd: em = ART.speech_emphasis(wd[0], wd[1]); brow += em.get("brow", 0); nod += em.get("nod", 0)
        if self.d.get("gesture_talk") and m and st["pose"] == "idle" and not walking:   # V13.7 optional: talking hands (alternating, deterministic)
            side = int(t * .7 + self.ph) % 2; kg = .5 - .5 * math.cos(2 * math.pi * (t * 1.3 + self.ph))
            arms = tuple(("down", "gesture", kg * .9) if i == side else "down" for i in range(2))
        if eyes != 'closed':
            bp = ART.blink_phase(t, 2.5, self.ph)
            if bp == 2: eyes = 'closed'
            elif bp == 1 and eyes in ('dot', 'wide'): eyes = 'half'
        if eyes_o: eyes = eyes_o
        if st["pose"] in ("facepalm",): eyes = 'closed'
        sq = .06 * math.sin(K(t, t0, .26) * math.pi) + (.06 * math.sin(K(t, tb, .26) * math.pi) if tb > t0 else 0) + sqx
        if getattr(self.sh, "ambient_on", False):  # V12.2 secondary motion: a short squash when a jump lands
            for act in self.actions:
                if act.get("type") == "jump":
                    end = act["_t"] + max(.1, float(act.get("duration", .9)))
                    if end <= t < end + .3: sq += .08 * math.sin(math.pi * (t - end) / .3)
        sweat = (t - t0) * 1.1 if ex.get('sweat') else -1
        sparkle = (t - tb) / .3 if ex.get('sparkle') and t - tb < 1.2 else 0
        layer = motion["alpha"] < .999
        if layer:
            paint = skia.Paint(); paint.setAlphaf(motion["alpha"]); c.saveLayer(None, paint)
        if self.sh.dark_ok:
            c.drawOval(skia.Rect(x - 110 * scale, y - 22 * scale, x + 110 * scale, y + 22 * scale), fp((0, 0, 0), 110, blur=8))
        plan = self.sh.carry_plan()
        if plan.active:   # V13.7: reach for / carry / place props with this character's hand (engine/carry.py)
            ov = plan.arm_overrides(self, t, dict(x=x, y=y, s=scale, lean=lean, bob=bob - 92 * motion.get("sit", 0.0), sq=sq), arms)
            if ov: arms = tuple(ov.get(i, arms[i]) for i in (0, 1))
        draw_char(c, x, y, scale, self.look, face=face, eyes=eyes, mouth=mouth, brow=brow, brow_tilt=btilt, arms=arms,
                  tilt=tilt + (-4 if st["emotion"] in ("smug", "sad", "tired") else 0), bob=bob, squash=sq, sweat=sweat,
                  light=1 if face < 0 else -1, rim='#FFE6B0' if self.sh.night else None, legs=legs, pupil=ex.get('pupil', 0), sparkle=sparkle,
                  look=lookv, lean=lean, nod=nod, arm_swing=asw, sit=motion.get("sit", 0.0), brow2=brow2, look2=look2)
        if layer: c.restore()
        self.head = (x, y + HEAD_CY * scale)


class Shot:
    kind = "base"; card = False; vig = .64

    def __init__(self, sh, tl, cast, env):
        self.sh = sh; self.spec = sh["spec"]; self.tl = tl; self.cast = cast; self.env = env
        self.t0, self.t1 = sh["t0"], sh["t1"]; self.f0, self.f1 = sh["f0"], sh["f1"]
        self.time = self.spec.get("time", "night"); self.night = self.time == "night"; self.dark_ok = True
        self.setname = self.spec.get("set"); self.info = None; self.bg = None; self.mask = None
        self.actors = []; self.cam = self.spec.get("cam", {}); self.shakes = []; self.events = []
        self.labels = []
        for i, L in enumerate(self.spec.get("labels", [])):
            y, rot = LABEL_SLOTS[i % len(LABEL_SLOTS)]
            self.labels.append(dict(L, t=self.cue(L.get("at"), .25 + .2 * i), y=L.get("y", y), rot=L.get("rot", rot)))
            self.events.append(("pop", self.labels[-1]["t"]))
        st = self.spec.get("stamp")
        if st:
            self.stamp = dict(st, t=self.cue(st.get("at"), .6)); self.shakes.append(self.stamp["t"]); self.events.append(("thud", self.stamp["t"]))
        else: self.stamp = None
        self.extra_sfx = [(e["name"], self.cue(e.get("at"))) for e in self.spec.get("sfx", [])]
        # V12 camera extras (see engine/camera.py): impact kicks, focus-pull cue, soft-background state
        self.cam_kicks = []
        for k in (self.cam.get("kicks") or []):
            kt = self.cue(k.get("at"), .3); self.cam_kicks.append(dict(k, t=kt))
            if k.get("sound"): self.events.append(("thud", kt))
        self.rack_t = self.cue(self.cam["rack_at"], .3) if self.cam.get("rack_at") is not None else None
        self.cur_t = self.t0; self.cur_u = 0.0; self.bg_soft = None; self._soft_failed = False
        for prop in self.spec.get("props", []):
            motion = prop.get("motion")
            if motion == "launch": self.extra_sfx.append(("boom", self.cue(prop.get("at"))))
            elif motion in ("fly", "slide"): self.extra_sfx.append(("whoosh", self.cue(prop.get("at"))))
            elif motion == "fall": self.extra_sfx.append(("thud", self.cue(prop.get("at")) + float(prop.get("duration", .9))))
        actor_specs = list(self.spec.get("chars", []))
        if self.spec.get("who") and self.spec.get("actions"):
            actor_specs.append({"id": self.spec.get("who"), "actions": self.spec.get("actions", [])})
        for actor_spec in actor_specs:
            for action in actor_spec.get("actions", []):
                kind = action.get("type")
                sound = {"run": "steps", "walk_to": "steps", "move_to": "steps", "step_back": "steps",
                         "merge_into": "whoosh", "materialize": "ding", "tremble": "tick"}.get(kind)
                if sound in ("steps", "tick"):
                    # (name, time, duration, step period): sound lasts as long as the action and a run steps faster than a walk
                    dur = max(0.2, float(action.get("duration", 0.9)))
                    period = math.pi / 18 if kind == "run" else math.pi / 11 if sound == "steps" else 0.07
                    self.extra_sfx.append((sound, self.cue(action.get("at")), dur, period))
                elif sound: self.extra_sfx.append((sound, self.cue(action.get("at"))))
        pol = self.spec.get("polaroid")
        self.pol = dict(pol, t=self.cue(pol.get("at"), .7)) if pol else None
        if self.pol: self.events.append(("shutter", self.pol["t"]))
        self.frozen = None

    def cue(self, at, default=0.0):
        return self.tl.cue(self.sh, at, default * (self.t1 - self.t0) if default <= 1 else default)

    def mouth(self, t): return self.env.mouth(t)

    # --- background + light caching
    def build_bg(self, c):  # override for non-set shots
        o = dict(self.spec); o.setdefault("time", self.time)
        self.info = SETS[self.setname or "void"](c, o)

    def prepare(self):
        """Cache the static background, the light map (multiply) and the glow map (add) for the whole shot."""
        PW, PH = W + 2 * PADX, H + 2 * PADY
        self.plan_ambient()
        a, surf = np_surface(PW, PH); c = surf.getCanvas(); c.clear(C((0, 0, 0))); c.save(); c.translate(PADX, PADY); self.build_bg(c); c.restore()
        self.bg = np_image(a); info = self.info or {}; self.glow = None
        sigma = float(self.cam.get("bg_blur", 0) or 0)
        if sigma > 0: self.bg_soft = np_image(blur_rgba(a, sigma))   # shallow-depth-of-field look, blurred once per shot
        if info.get("ambient") and info.get("lights") is not None and self.light_on():
            m, ms = np_surface(PW, PH); mc = ms.getCanvas(); mc.clear(C((255, 255, 255))); mc.save(); mc.translate(PADX, PADY)
            night(mc, info["lights"] + self.extra_lights(), info["ambient"]); mc.restore(); self.mask = np_image(m)
        bulbs = list(info.get("bulbs", [])) + self.extra_glow()
        if bulbs:
            g, gs = np_surface(PW, PH); gc = gs.getCanvas(); gc.clear(C((0, 0, 0))); gc.save(); gc.translate(PADX, PADY)
            for b in bulbs: add_light(gc, *b)
            gc.restore(); self.glow = np_image(g)

    def plan_ambient(self):
        """V12.2 environment motion (deterministic, opt-in): story "ambient": "auto" or this shot's own "ambient" list. See engine/fx.py."""
        self.ambient = ambient_plan(self.spec.get("ambient"), self.tl.story.get("ambient"), self.setname, self.kind, self.t1 - self.t0)
        for it in self.ambient:
            if it.get("kind") == "puff": it["t"] = self.cue(it.get("at"))
        amb = self.spec.get("ambient")
        self.ambient_on = amb not in (False, "off") and (bool(amb) or self.tl.story.get("ambient") in ("auto", True))

    def light_on(self): return True
    def extra_lights(self): return [('pool', a.x, a.y - 300 * a.s, 330 * a.s, .55) for a in self.actors]
    def extra_glow(self): return []

    def draw_bg(self, c):
        m = bg_mix(self.cur_t, self.cur_u, self.cam, self.rack_t) if (self.bg_soft is not None and not self._soft_failed) else 0.0
        if m < 0.999: c.drawImage(self.bg, -PADX, -PADY, LINEAR)
        if m > 0.001:
            try:
                if m >= 0.999: c.drawImage(self.bg_soft, -PADX, -PADY, LINEAR)
                else:
                    p = skia.Paint(); p.setAlphaf(m); c.drawImage(self.bg_soft, -PADX, -PADY, LINEAR, p)
            except Exception as exc:  # an optional look must never kill a render: fall back to the sharp background
                self._soft_failed = True; print(f"WARNING: soft background disabled ({exc})", file=sys.stderr)
                c.drawImage(self.bg, -PADX, -PADY, LINEAR)

    # --- per-frame layers
    def world(self, c, t):
        self.draw_bg(c)
        for it in getattr(self, "ambient", ()): draw_ambient(c, it, t, self.t0, self.time)
        for a in sorted(self.actors, key=lambda a: a.y): a.draw(c, t)
        self.world_props(c, t)
        self.draw_reactions(c, t)

    def draw_reactions(self, c, t):
        """Small environmental reactions (V12.2, only when ambient motion is on): a dust puff where a prop lands or a character lands a jump."""
        if not getattr(self, "ambient_on", False): return
        for p in self.spec.get("props", []):
            if p.get("motion") == "fall":
                tl_ = self.cue(p.get("at"), 0) + float(p.get("duration", .9))
                draw_puff(c, t - tl_, float(p.get("x", 960)), float(p.get("y", 760)) + float(p.get("distance", 420)) + 40 * float(p.get("s", .6)), float(p.get("s", .6)) + .4)
        for a in self.actors:
            for act in a.actions:
                if act.get("type") == "jump":
                    tl_ = act["_t"] + max(.1, float(act.get("duration", .9)))
                    if 0 < t - tl_ <= .9: m = a.motion_at(tl_); draw_puff(c, t - tl_, m["x"], m["y"], max(.6, a.s))

    def carry_plan(self):
        """V13.7: the shot's character-to-prop attachment plan (inactive and free when no prop has a "carry" field)."""
        if getattr(self, "_carry", None) is None: self._carry = CarryPlan(self)
        return self._carry

    def prop_base(self, p, t):
        """(x, y, rot, scale) of a prop at time t from its own fields: cue, motion, rotation and pop-in. Exactly the V13.6 behaviour."""
        tt = self.cue(p.get("at"), 0); u = K(t, tt, max(.08, float(p.get("duration", .9))))
        x0, y0 = float(p.get("x", 960 if RM_FORMAT == "portrait" else 1500)), float(p.get("y", 760))
        x, y = x0, y0
        motion = p.get("motion")
        target = p.get("to") if isinstance(p.get("to"), dict) else {}
        if motion == "launch":
            x = x0 + float(p.get("dx", 0)) * ease(u); y = y0 - float(p.get("distance", 520)) * ease(u)
        elif motion == "fly":
            x = lerp(x0, float(target.get("x", p.get("to_x", x0 + 500))), ease(u))
            y = lerp(y0, float(target.get("y", p.get("to_y", y0 - 90))), ease(u)) + 14 * math.sin((t - tt) * 8)
        elif motion == "fall":
            y = y0 + float(p.get("distance", 420)) * ease(u)
        elif motion == "slide":
            x = lerp(x0, float(target.get("x", p.get("to_x", x0 + 420))), ease(u))
            y = lerp(y0, float(target.get("y", p.get("to_y", y0))), ease(u))
        elif motion == "bounce":
            y = y0 - abs(math.sin((t - tt) * float(p.get("rate", 7)))) * float(p.get("height", 70)) * (1 - .35 * u)
        elif motion == "shake":
            x = x0 + math.sin((t - tt) * 35) * float(p.get("amount", 18)) * (1 - u)
        elif target:
            x = lerp(x0, float(target.get("x", x0)), ease(u)); y = lerp(y0, float(target.get("y", y0)), ease(u))
        rot0 = float(p.get("rot", 0)); rot = rot0 + float(p.get("spin", 0)) * u
        if motion == "sway": rot += float(p.get("amount", 4)) * math.sin((t - tt) * float(p.get("rate", 2.2)))      # V12.2: gentle pendulum sway
        elif motion == "float": y -= float(p.get("amount", 10)) * math.sin((t - tt) * float(p.get("rate", 1.6)))   # V12.2: slow bob
        scale = float(p.get("s", .6)) * back(K(t, tt, .35), 1.5)
        if motion == "pulse": scale *= 1 + .09 * math.sin((t - tt) * 9)
        return x, y, rot, scale

    def world_props(self, c, t):
        """Draw exact props with optional cue-triggered movement; coordinates remain design-space pixels. V13.7: a prop with a "carry" field
        follows / is placed by a character's hand once grabbed (see engine/carry.py)."""
        plan = self.carry_plan()
        for pi, p in enumerate(self.spec.get("props", [])):
            tt = self.cue(p.get("at"), 0)
            if t < tt: continue
            x, y, rot, scale = self.prop_base(p, t)
            if plan.active:
                cs = plan.prop_state(pi, t)
                if cs is not None: x, y, rot = cs
            opts = {k: v for k, v in p.items() if k not in ("icon", "x", "y", "s", "at", "rot", "duration", "motion", "to", "to_x", "to_y", "dx", "distance", "spin", "rate", "height", "amount", "carry")}
            draw_prop(c, p["icon"], x, y, scale, t, rot=rot, **opts)
            if plan.active:   # V13.7: the gripping hand is drawn in front of the held prop
                hh = plan.held_hand(pi, t)
                if hh and hh[3]: circ(c, hh[0], hh[1], 13 * hh[2], hh[3], max(5.2, 4.0 / hh[2]) * .8 * hh[2])

    def over(self, c, t):
        for L in self.labels:
            font = MARKER if L.get("font") == "marker" else None; x = L.get("x", self.label_x()); mw = max(400, min(1500, 2 * min(x, W - x) - 140))
            safe_mw = max(220, VIEW_W - 76) if RM_FORMAT == "portrait" else mw
            if RM_FORMAT == "portrait": x = 960
            poplabel(c, L["text"], x, L["y"], t - L["t"], L.get("size", 76 if RM_FORMAT == "portrait" else 120), colr(L.get("color"), LIME if len(self.labels) < 2 or self.labels.index(L) % 2 else CREAM), L["rot"], font, max_w=safe_mw)
        if self.stamp:
            s = self.stamp; x = s.get("x", self.label_x()); mw = max(400, min(1100, 2 * min(x, W - x) - 260))
            if RM_FORMAT == "portrait": x = 960; mw = VIEW_W - 70
            stamp(c, s["text"], x, s.get("y", 640 if self.labels else 420), (t - s["t"]) / .9, s.get("rot", -9), s.get("size", 86 if RM_FORMAT == "portrait" else 130), colr(s.get("color"), RED), max_w=mw)
        b = self.spec.get("bubble")
        if b:
            a = self.actor(b.get("who")); tb = self.cue(b.get("at"), .1)
            hx_, hy_ = (a.head if a else (960, 600))
            bx = b.get("x", 960 if RM_FORMAT == "portrait" else hx_ + (380 if hx_ < 1000 else -380))
            by = b.get("y", max(250, hy_ - 260)); bw = b.get("w", 440 if RM_FORMAT == "portrait" else 560); bh = b.get("h", 280 if RM_FORMAT == "portrait" else 360)
            bubble(c, bx, by, bw, bh, t - tb, b.get("text"), b.get("icon"), (hx_ + (40 if bx > hx_ else -40), hy_ - 60), t, b.get("thought", True))

    def screen(self, c, t):
        if self.spec.get("tag"):
            tag_x = VIEW_LEFT + 20 if RM_FORMAT == "portrait" else 70
            tag(c, self.spec["tag"], (t - self.t0 - .2) / 1.0, x=tag_x, max_w=(VIEW_W - 40) if RM_FORMAT == "portrait" else None)
        lt = self.spec.get("lower_third")
        if lt:
            lt_x = lt.get("x", VIEW_LEFT + 16 if RM_FORMAT == "portrait" else 90)
            lt_y = lt.get("y", 890 if RM_FORMAT == "portrait" else 930)
            lower_third(c, lt["name"], lt.get("sub", ""), t - self.cue(lt.get("at"), .15), lt_x, lt_y)

    def label_x(self):
        xs = [a.x for a in self.actors]
        if RM_FORMAT == "portrait": return 960
        if not xs: return 1420
        return 1440 if sum(xs) / len(xs) < 960 else 480

    def actor(self, id_):
        for a in self.actors:
            if a.d["id"] == id_: return a
        return self.actors[0] if self.actors else None

    def camera(self, u):
        z = self.cam.get("zoom", [1.0, self.default_zoom()]); f = self.cam.get("focus", [[960, 545], [960, 545]])
        if isinstance(f[0], (int, float)): f = [f, f]
        e = ease(u)
        if self.cam.get("path"): fx, fy = catmull_rom(self.cam["path"], e)      # V12 curved move through via-points
        else: fx, fy = lerp(f[0][0], f[1][0], e), lerp(f[0][1], f[1][1], e)
        return lerp(z[0], z[1], e), fx, fy, self.cam.get("rot", 0) * (e - .5)

    def camera_extra(self, t):
        """V12 living-camera offsets at absolute time t: hold drift + impact kicks -> (dx, dy, roll_degrees)."""
        dx, dy = cam_drift(t - self.t0, float(self.cam.get("drift", 0) or 0), self.f0)
        kx, ky, kr = cam_kick(t, self.cam_kicks)
        return dx + kx, dy + ky, kr

    def default_zoom(self): return 1.07

    def sfx_events(self): return self.events + [tuple(e) for e in self.extra_sfx]


# ---------------------------------------------------------------- kinds
class Wide(Shot):
    kind = "wide"

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname
        floor = {"office": 1024, "home": 1030, "street": 1000, "skyline": 1000, "board": 1060,
                 "classroom": 1030, "school": 1030, "school_exterior": 1000, "space_station": 1020,
                 "space": 1020, "orbital_station": 1020, "farm": 1030, "barn": 1030,
                 "hospital": 1030, "clinic": 1030, "supermarket": 1030, "grocery_store": 1030,
                 "bedroom_window": 1030, "void": 1010}.get(self.setname, 1010)
        chars = self.spec.get("chars", [])
        if RM_FORMAT == "portrait":
            default_x = {1: [960], 2: [790, 1130], 3: [730, 960, 1190], 4: [700, 875, 1050, 1225]}.get(len(chars), [960 + (i - (len(chars)-1)/2) * 150 for i in range(len(chars))])
        else:
            default_x = {1: [1000], 2: [700, 1250], 3: [520, 960, 1400]}.get(len(chars), [300 + i * 300 for i in range(len(chars))])
        for i, d in enumerate(chars):
            x = default_x[i] if i < len(default_x) else 960; face = .7 if x < 960 else -.7
            if len(chars) == 1: face = d.get("face", -.3)
            self.actors.append(Actor(self, d, x, d.get("y", floor), d.get("s", 1.0), face))
            if d.get("enter") or d.get("walk"): self.events.append(("steps", self.t0))


class Walk(Wide):
    kind = "walk"

    def __init__(self, sh, tl, cast, env):
        for d in sh["spec"].get("chars", []): d.setdefault("walk", [80, 1700])
        super().__init__(sh, tl, cast, env)


class Closeup(Shot):
    kind = "closeup"; vig = .6

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname
        side = self.spec.get("side", "left"); x = 840 if side == "left" else 1080; face = .72 if side == "left" else -.72
        d = {k: v for k, v in self.spec.items() if k not in ("s", "x", "y", "labels", "props", "stamp", "beats")}
        d["id"] = self.spec["who"]; d["beats"] = []
        d.setdefault("talk", self.spec.get("talk")); d.setdefault("x", x)
        cy, cs = 1390, 2.15
        if RM_FORMAT == "portrait":   # V13.5: the 9:16 window is only ~608 px wide: centre the head and shrink it so shoulders/arms stay in frame (was cut in half)
            x = 960; d["x"] = x; cs = 1.75; cy = 430 + (1390 - 430) / 2.15 * cs
        self.actors.append(Actor(self, d, x, cy, cs, d.get("face", face))); self.dark_ok = False

    def build_bg(self, c):
        blur_begin(c, 13); c.save(); c.translate(-900 if self.spec.get("side", "left") == "right" else -1500, -200); c.scale(1.5, 1.5)
        o = dict(self.spec); o.setdefault("time", self.time); info = SETS[self.setname](c, o); c.restore(); c.restore()
        if info.get("ambient"): night(c, [('pool', 960, 520, 900, .55)], info["ambient"] if self.time != "day" else '#E8E2DA')
        self.info = dict(info, lights=None, bulbs=[])

    def extra_glow(self):
        a = self.actors[0]; return [(a.x - (600 if a.x > 960 else -420), 380, 700, '#FFD98A', 36 if self.night else 18)]

    def default_zoom(self): return 1.05


class Title(Shot):
    kind = "title"; card = True

    def build_bg(self, c): SETS["black"](c, {"color": self.spec.get("bg", "#000000")}); self.info = {}

    def world(self, c, t):
        self.draw_bg(c); txt = self.spec.get("text", ""); sub = self.spec.get("sub")
        if self.sh["sents"]:
            a, b = self.tl.sent_span(self.sh["sents"][0]); b = self.tl.sent_span(self.sh["sents"][-1])[1]; t0, d = a, max(.3, b - a - .15)
        else: t0, d = self.t0 + .15, .45
        title_size = self.spec.get("size", 76 if RM_FORMAT == "portrait" else 140)
        typed(c, txt, t, t0, d, title_size, colr(self.spec.get("color"), '#FFFFFF'), y=H / 2 - (40 if sub else 0))
        if sub and t > t0 + d: label(c, sub, W / 2, H / 2 + 150, fit_size(sub, 44 if RM_FORMAT == "portrait" else 64, VIEW_W - 60 if RM_FORMAT == "portrait" else 1500), GOLD, align='center', skew=-0.1, alpha=K(t, t0 + d, .3))

    def default_zoom(self): return 1.03


class Skyline(Shot):
    kind = "skyline"

    def __init__(self, *a):
        super().__init__(*a); self.setname = "skyline"

    def default_zoom(self): return 1.1


class Table(Shot):
    kind = "table"; vig = .46

    def __init__(self, *a):
        super().__init__(*a); self.setname = "table"; self.dark_ok = False
        self.items = [dict(it, t=self.cue(it.get("at"), .02 + .3 * i)) for i, it in enumerate(self.spec.get("items", [{"type": "newspaper"}]))]
        for it in self.items:
            self.events.append(("paper", it["t"]))
            if it.get("stamp"): it["st"] = self.cue(it["stamp"].get("at"), .65); self.shakes.append(it["st"]); self.events.append(("thud", it["st"]))
            if it.get("ring_at") is not None: it["rt"] = self.cue(it["ring_at"]); self.events.append(("scribble", it["rt"]))
        hid = self.spec.get("hand"); self.hand = make_look(self.cast[hid]) if hid in self.cast else make_look({})

    def light_on(self): return False

    def world(self, c, t):
        self.draw_bg(c); n = len(self.items)
        # slow drift-rotate only the paper layer (a rotated full-frame background is very slow to draw)
        r = self.cam.get("rot", 1.6) * (ease(K(t, self.t0, self.t1 - self.t0)) - .5)
        c.save(); c.translate(960, 540); c.rotate(r); c.translate(-960, -540); self._items(c, t, n); c.restore()

    def _items(self, c, t, n):
        if VIEW_W < W:   # portrait: the 9:16 window is only ~608 px wide, so stack the papers vertically in the centre
            slots = {1: [(960, 545, 3)], 2: [(960, 350, -4), (960, 760, 5)], 3: [(960, 245, -4), (960, 545, 3), (960, 845, -3)]}.get(n, [(960, 150 + i * (780 / max(1, n - 1)), (-1) ** i * 4) for i in range(n)])
        else:
            slots = {1: [(760, 545, 4)], 2: [(560, 560, -5), (1300, 520, 6)], 3: [(480, 560, -6), (1000, 520, 4), (1480, 580, -3)]}.get(n, [(400 + i * 360, 540, (-1) ** i * 5) for i in range(n)])
        for i, it in enumerate(self.items):
            if t < it["t"]: continue
            x, y, rot = slots[i % len(slots)]; k = back(K(t, it["t"], .5), 1.3); fromx = (-900 if i % 2 == 0 else W + 900) if VIEW_W < W else (-900 if x < 960 else W + 900); px = lerp(fromx, x, k)
            c.save(); c.translate(px, y); c.rotate(rot); sc = it.get("scale", (.7 if n == 2 else .55 if n > 2 else .76) if VIEW_W < W else (.82 if n > 1 else 1.0)); c.scale(sc, sc)
            DOCS[it.get("type", "newspaper")](c, it, t, K(t, it.get("rt", 1e9), .45))
            if it.get("stamp"): stamp(c, it["stamp"]["text"], it["stamp"].get("x", -60), it["stamp"].get("y", 220), (t - it["st"]) / .9, -14, it["stamp"].get("size", 96), colr(it["stamp"].get("color"), RED))
            c.restore()
            if i == 0 and t - it["t"] < 2.2:
                hx_ = px - (480 if fromx < 0 else -480); sv = 1 if fromx < 0 else -1
                sleeve(c, hx_ - 560 * sv, 700, hx_, 640, 170, self.hand['suit'], skin=self.hand['skin'])

    def label_x(self): return 960 if (VIEW_W < W or len(self.items) >= 2) else 1440

    def default_zoom(self): return 1.08

    def camera(self, u):
        z, fx, fy, r = super().camera(u); return z, fx, fy, 0.0


class Map(Shot):
    kind = "map"; vig = .55

    def __init__(self, *a):
        super().__init__(*a); self.setname = "map"; self.dark_ok = False
        pl = self.spec.get("places", [{"name": "A"}, {"name": "B"}]); n = len(pl)
        for i, p in enumerate(pl):
            p.setdefault("x", 420 + i * (1080 / max(1, n - 1)) if n > 1 else 960); p.setdefault("y", 640 - (i % 2) * 110)
        self.places = pl; self.rt = self.cue(self.spec.get("at"), .15); self.events.append(("whoosh", self.rt))

    def light_on(self): return False

    def world(self, c, t):
        self.draw_bg(c); pl = self.places; dur = max(1.2, min(2.6, (self.t1 - self.rt) * .7)); u = ease(K(t, self.rt, dur)) * (len(pl) - 1)
        for p in pl:
            for k_, a_ in ((46, 30), (28, 60)): c.drawCircle(p["x"], p["y"], k_, fp('#FFD98A', a_))
            circ(c, p["x"], p["y"], 13, '#FFE9A0', LW * .7); label(c, p["name"], p["x"], p["y"] + 90, fit_size(p["name"], 62, 440), CREAM, align='center', stroke=10)
        def arc(P0, P1, f): return lerp(P0["x"], P1["x"], f), lerp(P0["y"], P1["y"], f) - 190 * math.sin(math.pi * f)
        for j in range(len(pl) - 1):
            seg = min(max(u - j, 0), 1)
            for i in range(0, 41, 2):
                if i / 40 <= seg: c.drawCircle(*arc(pl[j], pl[j + 1], i / 40), 7, fp(RED))
        if u > 0 and len(pl) > 1:
            j = min(int(u), len(pl) - 2); self.vehicle(c, arc(pl[j], pl[j + 1], min(u - j, 1)), t)

    def vehicle(self, c, pos, t):
        v = self.spec.get("vehicle", "train")
        if v in ("none", "off", None, False): return
        c.save(); c.translate(pos[0], pos[1] - 34)
        if v == "plane":
            poly(c, [(-70, 0), (60, -10), (80, 0), (60, 10)], '#E8E8F0', LW * .8); poly(c, [(-10, -4), (20, -60), (34, -60), (20, -4)], '#C8242C', LW * .7); poly(c, [(-60, -2), (-50, -34), (-40, -34), (-44, -2)], '#C8242C', LW * .7)
        elif v == "ship":
            poly(c, [(-80, 0), (80, 0), (60, 30), (-60, 30)], '#C8242C', LW * .8); rect(c, -30, -40, 30, 0, '#F4EFE2', LW * .7); rect(c, -8, -66, 8, -40, INK, LW * .5)
        elif v == "car":
            from .props import ICONS
            c.scale(.35, .35); ICONS['car'](c, t, {})
        else:
            rect(c, -60, -34, 40, 20, '#2B2D3C', LW * .8); rect(c, 40, -50, 76, 20, '#C8242C', LW * .8); rect(c, -44, -58, -20, -34, '#2B2D3C', LW * .7)
            for wx in (-36, 6, 54): circ(c, wx, 24, 13, '#D0A548', LW * .6)
            for i in range(3): c.drawCircle(-34 - i * 26 - (t * 40 % 26), -76 - i * 16, 14 + i * 5, fp('#C9D4FF', 90 - i * 25))
        c.restore()

    def default_zoom(self): return 1.06


class Chart(Shot):
    kind = "chart"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "board"; self.time = self.spec.get("time", "day"); self.night = False
        self.ch = self.spec.get("chart", {}); self.ct = self.cue(self.ch.get("at"), .08)
        if self.spec.get("who"):
            d = dict(id=self.spec["who"], x=140, face=.7, pose=self.spec.get("pose", "point"), emotion=self.spec.get("emotion", "confident"))
            self.actors.append(Actor(self, d, 140, 1060, .95, .7))
        self.events.append(("tick", self.ct))

    def world(self, c, t):
        super().world(c, t); x0, y0, x1, y1 = self.info["board"]; chalk = self.info["chalk"]
        inkc = '#F4F2E8' if chalk else INK; ch = self.ch; vals = ch.get("values", [1, 2, 3]); labs = ch.get("labels", [""] * len(vals))
        title = ch.get("title", ""); unit = ch.get("unit", ""); suf = ch.get("suffix", "")
        if title: label(c, title, (x0 + x1) / 2, y0 + 86, fit_size(title, 70, x1 - x0 - 120), inkc, font=FONT_HAND, align='center', skew=0)
        gx0, gy0, gx1, gy1 = x0 + 120, y0 + 140, x1 - 80, y1 - 90
        c.drawLine(gx0, gy1, gx1, gy1, ink(5, inkc)); c.drawLine(gx0, gy0, gx0, gy1, ink(5, inkc))
        vmax = max(max(vals), 1e-9) * 1.12; n = len(vals); hi = colr(ch.get("color"), '#FF6F61' if ch.get("trend") == "down" else '#5FCB72')
        if ch.get("type", "bar") == "bar":
            bw = (gx1 - gx0) / n * .56
            for i, v in enumerate(vals):
                u = ease_out(K(t, self.ct + i * .18, .7)); cx = gx0 + (i + .5) * (gx1 - gx0) / n; hgt = (gy1 - gy0) * v / vmax * u
                rect(c, cx - bw / 2, gy1 - hgt, cx + bw / 2, gy1, hi if i == ch.get("highlight", n - 1) else ('#8FB8D8' if not chalk else '#A8C8B8'), LW * .8)
                if u > .05 and ch.get("show_values", True): label(c, f"{unit}{fmt(v * u)}{suf}", cx, gy1 - hgt - 18, fit_size(f"{unit}{fmt(v)}{suf}", 48, bw * 1.6), inkc, align='center', skew=0)
                label(c, str(labs[i]) if i < len(labs) else "", cx, gy1 + 56, fit_size(str(labs[i]) if i < len(labs) else "", 42, bw * 1.8), inkc, align='center', skew=0)
        else:
            u = ease(K(t, self.ct, min(2.4, (self.t1 - self.ct) * .7))); pts = [(gx0 + 30 + i * (gx1 - gx0 - 60) / max(1, n - 1), gy1 - (gy1 - gy0) * v / vmax) for i, v in enumerate(vals)]
            p = skia.Path(); p.moveTo(*pts[0]); last = pts[0]; prev = pts[0]
            for i in range(1, n):
                seg = min(max(u * (n - 1) - (i - 1), 0), 1)
                if seg <= 0: break
                q = (lerp(pts[i - 1][0], pts[i][0], seg), lerp(pts[i - 1][1], pts[i][1], seg)); p.lineTo(*q); prev, last = pts[i - 1], q
            c.drawPath(p, ink(12, hi))
            if u > 0 and n > 1: arrow(c, prev, last, hi, 40)
            for i, (px, py) in enumerate(pts):
                if i < len(labs): label(c, str(labs[i]), px, gy1 + 56, fit_size(str(labs[i]), 42, 200), inkc, align='center', skew=0)

    def default_zoom(self): return 1.05


def fmt(v):
    if abs(v) >= 1e9: return f"{v / 1e9:.1f}B".replace(".0B", "B")
    if abs(v) >= 1e6: return f"{v / 1e6:.1f}M".replace(".0M", "M")
    if abs(v) >= 1e4: return f"{v / 1e3:.0f}K"
    if abs(v - round(v)) < 1e-6 or abs(v) >= 100: return f"{round(v):,}"
    return f"{v:.1f}"


class Counter(Shot):
    kind = "counter"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        self.v = self.spec.get("value", {"to": 100}); self.ct = self.cue(self.v.get("at"), .1)
        cmp_ = self.spec.get("compare"); self.cmp = dict(cmp_, t=self.cue(cmp_.get("at"), .6)) if cmp_ else None
        self.events += [("tick", self.ct)] + ([("pop", self.cmp["t"])] if self.cmp else [])

    def build_bg(self, c): self.info = SETS["void"](c, {"color": self.spec.get("color", "#F3E6C8"), "floor": False})

    def world(self, c, t):
        self.draw_bg(c); v = self.v; u = ease_out(K(t, self.ct, v.get("dur", 1.3)))
        if t < self.ct: return
        nf = fmt if v.get("short") else (lambda q: f"{round(q):,}" if abs(v["to"]) >= 100 else f"{q:.1f}".rstrip("0").rstrip("."))
        val = lerp(v.get("from", 0), v["to"], u); txt = f"{v.get('prefix', '')}{nf(val)}{v.get('suffix', '')}"
        full = f"{v.get('prefix', '')}{nf(v['to'])}{v.get('suffix', '')}"; size = fit_size(full, 240, 1500, MARKER); pu = pop(K(t, self.ct, .3))
        y = 470 if self.cmp or self.spec.get("sublabel") else 600
        c.save(); c.translate(960, y); c.rotate(-3); c.scale(pu, pu); label(c, txt, 0, 0, size, colr(v.get("color"), LIME), font=MARKER, align='center', stroke=0, skew=0)
        c.restore()
        if self.spec.get("icon"): draw_prop(c, self.spec["icon"], 300, 560, .9 * back(K(t, self.ct, .4), 1.5), t)
        cap = self.spec.get("sublabel")  # V12.2: was "caption"; a small graphic label under the number, never narration text
        if cap: label(c, cap, 960, y + 130, fit_size(cap, 80, 1500), INK, align='center', skew=-0.1, alpha=K(t, self.ct + .3, .3))
        if self.cmp and t >= self.cmp["t"]:
            k = back(K(t, self.cmp["t"], .35), 1.4); c.save(); c.translate(960, 860); c.scale(k, k); c.rotate(2)
            s_ = self.cmp["text"]; size = fit_size(s_, 70, 1400); w = text_w(s_, size)
            rect(c, -w / 2 - 50, -size, w / 2 + 50, size * .55, '#FFFFFF', LW, r=20); label(c, s_, 0, 0, size, RED, align='center', skew=-0.08)
            c.restore()
            if self.cmp.get("icon"): draw_prop(c, self.cmp["icon"], 1640, 560, .8 * back(K(t, self.cmp["t"], .4), 1.5), t)

    def default_zoom(self): return 1.06


class Icon(Shot):
    kind = "icon"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        ic = self.spec.get("icons", [{"name": "bulb"}]); n = len(ic); xs = {1: [960], 2: [620, 1300], 3: [460, 960, 1460]}.get(n, [300 + i * 1320 / max(1, n - 1) for i in range(n)])
        self.icons = [dict(d, t=self.cue(d.get("at"), .05 + .25 * i), x=d.get("x", xs[i]), y=d.get("y", 470)) for i, d in enumerate(ic)]
        self.events += [("pop", d["t"]) for d in self.icons]
        for d in self.spec.get("chars", []): self.actors.append(Actor(self, d, d.get("x", 1650), 1010, d.get("s", .8), d.get("face", -.6)))

    def build_bg(self, c): self.info = SETS["void"](c, {"color": self.spec.get("color", "#F3E6C8"), "floor": bool(self.spec.get("chars"))})

    def world(self, c, t):
        super().world(c, t)
        for d in self.icons:
            if t < d["t"]: continue
            k = back(K(t, d["t"], .4), 1.6); fl = 8 * math.sin((t - d["t"]) * 2.2); sc = d.get("s", 1.6 if len(self.icons) == 1 else 1.2 if len(self.icons) == 2 else .95)
            draw_prop(c, d["name"], d["x"], d["y"] + fl, sc * k, t, **{x: v for x, v in d.items() if x not in ("name", "x", "y", "s", "at", "t", "label")})
            if d.get("label"):
                s_ = d["label"]; label(c, s_, d["x"], d["y"] + 210 * sc + 70, fit_size(s_, 80, 620 if len(self.icons) < 3 else 520), INK, align='center', skew=-0.1, alpha=K(t, d["t"] + .2, .2))

    def label_x(self): return 960 if len(self.icons) > 1 else 1440

    def default_zoom(self): return 1.06


class ListItem(Shot):
    kind = "list"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        if self.spec.get("who"):
            d = dict(id=self.spec["who"], emotion=self.spec.get("emotion", "confident"), pose=self.spec.get("pose", "explain"), beats=self.spec.get("char_beats", []))
            self.actors.append(Actor(self, d, 1500, 1010, 1.0, -.6))
        self.events.append(("pop", self.t0 + .1))

    def build_bg(self, c): self.info = SETS["void"](c, {"color": self.spec.get("color", "#F3E6C8"), "floor": bool(self.spec.get("who"))})

    def world(self, c, t):
        super().world(c, t); n = self.spec.get("number", 1); txt = self.spec.get("text", "")
        cx = 700 if self.actors else 960; number_badge(c, n, cx, 300, t - self.t0 - .1, colr(self.spec.get("badge"), GOLD))
        lines = wrap(txt, 110, 1000 if self.actors else 1500)
        size = 110 if len(lines) <= 2 else 84; lines = wrap(txt, size, 1000 if self.actors else 1500)
        for i, ln in enumerate(lines[:3]):
            a = K(t, self.t0 + .35 + i * .15, .25); label(c, ln, cx, 560 + i * size * 1.1, size, INK, font=FONT_HAND, align='center', skew=0, alpha=a)
        u = K(t, self.t0 + .5, .5)
        if u > 0 and lines:
            w_ = min(1300, text_w(lines[0], size, FONT_HAND)) * ease(u); y = 560 + (min(3, len(lines)) - 1) * size * 1.1 + 40
            c.drawLine(cx - w_ / 2, y, cx + w_ / 2, y + 6, ink(14, colr(self.spec.get("badge"), GOLD)))

    def default_zoom(self): return 1.05


class Versus(Shot):
    kind = "versus"; vig = .45

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        self.sides = []
        for side, x, face in (("left", 520, .5), ("right", 1400, -.5)):
            d = dict(self.spec.get(side, {})); d.setdefault("x", x); d.setdefault("face", face)
            if d.get("who"):
                d["id"] = d["who"]; self.actors.append(Actor(self, d, x, 1000, d.get("s", 1.0), face))
            self.sides.append(dict(d, t=self.cue(d.get("at"), .05 if side == "left" else .45)))
        self.events += [("pop", s_["t"]) for s_ in self.sides]

    def build_bg(self, c):
        lc, rc = self.spec.get("colors", ['#BFD9F2', '#F6C7B6'])
        c.drawRect(skia.Rect(-900, -700, 960, H + 700), fp(lc)); c.drawRect(skia.Rect(960, -700, W + 900, H + 700), fp(rc))
        c.drawRect(skia.Rect(-900, 1000, W + 900, H + 700), fp((0, 0, 0), 40)); line(c, -900, 1000, W + 900, 1000, LW)
        self.info = dict(floor=1000, ambient=None, lights=[], bulbs=[])

    def world(self, c, t):
        self.draw_bg(c)
        for a in self.actors:
            side = next(s_ for s_ in self.sides if s_.get("id") == a.d["id"])
            if t >= side["t"] - .05: a.draw(c, t)
        zz = skia.Path(); zz.moveTo(960, -700)
        for i in range(30): zz.lineTo(960 + (24 if i % 2 else -24), -700 + i * 80)
        c.drawPath(zz, ink(LW * 1.4)); u = K(t, self.t0 + .2, .35)
        if u > 0:
            c.save(); c.translate(960, 520); k = back(u, 1.6); c.scale(k, k); circ(c, 0, 0, 92, RED, LW * 1.2); label(c, "VS", 0, 34, 100, '#FFFFFF', font=MARKER, align='center', skew=0); c.restore()
        for s_ in self.sides:
            if s_.get("title"): poplabel(c, s_["title"], s_["x"], 180, t - s_["t"], 100, CREAM if s_["x"] < 960 else LIME, -3 if s_["x"] < 960 else 3)

    def default_zoom(self): return 1.04


class Crowd(Shot):
    kind = "crowd"; vig = .55

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname or "void"
        n = int(self.spec.get("count", 21)); r = random.Random(n); palette = ['#3B4660', '#7A5A3C', '#5A6B4A', '#6A4A6A', '#3F5F72', '#8A3A3A', '#C9A04A', '#2F6B9A']
        self.people = []
        rows = 3; per = math.ceil(n / rows)
        for i in range(n):
            row = i // per; x = 160 + (i % per) * (1600 / max(1, per - 1)) + (row % 2) * 40; y = 760 + row * 120; s = .42 + row * .1
            look = make_look(dict(skin=r.choice(list(SKINS)), outfit=r.choice(['suit', 'hoodie', 'tshirt', 'dress']), color=r.choice(palette),
                                  hair=r.choice(['short', 'slick', 'bun', 'long', 'curly', 'bald']), hair_col=r.choice(['#1C1B22', '#6B4A2A', '#C9A04A', '#8A8A92'])))
            self.people.append((x, y, s, look, r.uniform(-.6, .6), r.uniform(0, 6)))
        hid = self.spec.get("highlight"); self.hl = None
        if hid:
            self.hl = dict(t=self.cue(self.spec.get("at"), .5)); mid = len(self.people) // 2 + per // 2
            x, y, s, _, f, ph = self.people[min(mid, n - 1)]; self.people[min(mid, n - 1)] = (x, y, s, self.cast[hid], f, ph); self.hl.update(x=x, y=y, s=s)
            self.events.append(("scribble", self.hl["t"]))

    def build_bg(self, c):
        o = dict(self.spec); o.setdefault("time", self.time); o["floor"] = False; self.info = SETS[self.setname](c, o)

    def world(self, c, t):
        self.draw_bg(c); em = self.spec.get("emotion", "neutral"); e = EMOTIONS.get(em, EMOTIONS["neutral"])
        for (x, y, s, look, f, ph) in self.people:
            draw_char(c, x, y, s, look, face=f, eyes='closed' if blink(t, 2.6, ph) else e[0], mouth=e[1], brow=e[2], brow_tilt=e[3],
                      bob=3 * abs(math.sin(t * 2 + ph)), tilt=2 * math.sin(t * 1.7 + ph), light=-1)
        if self.hl: ring(c, self.hl["x"], self.hl["y"] - 330 * self.hl["s"], 190 * self.hl["s"] + 40, 330 * self.hl["s"] + 40, (t - self.hl["t"]) / .45)

    def light_on(self): return self.time != "day"
    def extra_lights(self): return []


KINDS = dict(wide=Wide, dialogue=Wide, walk=Walk, closeup=Closeup, title=Title, skyline=Skyline, table=Table, map=Map, chart=Chart,
             counter=Counter, icon=Icon, list=ListItem, versus=Versus, crowd=Crowd)


def build(sh, tl, cast, env):
    k = sh["spec"].get("kind", "wide")
    if k not in KINDS: raise SystemExit(f"shot {sh['k']}: unknown kind '{k}'. Kinds: {', '.join(KINDS)}")
    s = KINDS[k](sh, tl, cast, env); s.prepare(); return s
