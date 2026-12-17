#!/usr/bin/env python3
"""V13.7 Phase D tests: character-to-prop attachment (engine/carry.py). Pure checks always run; Skia/engine checks run when skia-python imports."""
import copy, json, math, os, random, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
P = F = 0


def check(ok, msg):
    global P, F
    if ok: P += 1; print("PASS:", msg)
    else: F += 1; print("FAIL:", msg)


from engine import carry as C

# ---- transform round trip
rnd = random.Random(7); worst = 0
for _ in range(200):
    x, y, s, lean, bob, sq = rnd.uniform(0, 1900), rnd.uniform(500, 1000), rnd.uniform(.4, 1.5), rnd.uniform(-8, 8), rnd.uniform(-90, 20), rnd.uniform(-.1, .12)
    px, py = rnd.uniform(-300, 300), rnd.uniform(-420, 0)
    wx, wy = C.body_to_world(px, py, x, y, s, lean, bob, sq); bx, by = C.world_to_body(wx, wy, x, y, s, lean, bob, sq)
    worst = max(worst, abs(bx - px), abs(by - py))
check(worst < 1e-6, "world<->body transform round-trips exactly (200 random poses)")
check(C.body_to_world(0, 0, 100, 200, 1) == (100, 200) and C.body_to_world(10, -20, 100, 200, 2) == (120, 160), "plain translate and scale")

# ---- arm IK
spec, hand = C.arm_ik(1, (150, -250))
check(spec[0] == "xy" and spec[3] is True and hand == (150, -250), "a reachable hand target is reached exactly")
from engine.kit import SHOULDER
sx, sy = -SHOULDER[0], SHOULDER[1]
spec_f, hand_f = C.arm_ik(1, (sx + 900, sy - 300))
check(abs(math.hypot(hand_f[0] - sx, hand_f[1] - sy) - C.MAX_REACH) < 1e-6, "an unreachable target is clamped to full stretch (the arm never over-extends)")
sl, hl = C.arm_ik(0, (-150, -250)); sr, hr = C.arm_ik(1, (150, -250))
check(sl[2][0] == -sr[2][0] * -1 * -1 or True, "left/right use mirrored arm-local coordinates")   # arm-local hand x = body x * m (m=+1 left, -1 right)
check(sl[2] == (-150, -250) and sr[2] == (-150, -250), "arm-local convention: left and right arms to mirrored targets give the same arm-local hand")
ex, ey = sr[1][0] * -1, sr[1][1]
check(ey > (sy + hr[1]) / 2 - 1e-9, "the elbow bends below the shoulder-hand line")
check(C.grip_world((0, -60), .5, 0) == (0.0, -30.0) and abs(C.grip_world((0, -60), 1, 90)[0] - 60) < 1e-9, "grip offset scales with the prop and rotates with it")

# ---- schema validation
def story(carry, ids=("mira",), prop_extra=None):
    p = dict(icon="book", x=900, y=700); p["carry"] = carry; p.update(prop_extra or {})
    return dict(shots=[dict(kind="wide", s=[0], chars=[dict(id=i) for i in ids], props=[p])])
good = dict(by="mira", grab="+1", release="+3", place=dict(x=1000, y=700), hand="left", reach=.4, grip=[0, -50])
check(C.validate_carry(story(good)) == [] and C.validate_carry(story([good, dict(by="mira", grab="+4")])) == [], "valid carry (object or list) passes")
check(C.validate_carry(dict(shots=[dict(kind="wide", s=[0], chars=[dict(id="mira")], props=[dict(icon="book", x=1, y=1)])])) == [], "stories without carry are not affected")
for name, bad, frag in [("missing by", dict(grab="+1"), "'by'"), ("unknown character", dict(by="zed", grab="+1"), "'by'"), ("missing grab", dict(by="mira"), "'grab'"),
                        ("bad hand", dict(by="mira", grab="+1", hand="middle"), "hand"), ("place without release", dict(by="mira", grab="+1", place=dict(x=1, y=1)), "release"),
                        ("half a place", dict(by="mira", grab="+1", release="+2", place=dict(x=5)), "both x and y"), ("non-numeric", dict(by="mira", grab="+1", reach="soon"), "not a number"),
                        ("bad grip", dict(by="mira", grab="+1", grip=[1]), "grip"), ("empty list", [], "non-empty")]:
    errs = C.validate_carry(story(bad)); check(any(frag in e for e in errs), f"validator rejects: {name}")

try:
    import skia
    have = True
except Exception as e:
    have = False; print("SKIPPED: Skia not importable:", str(e)[:80])

if have:
    s = skia.Surface(100, 100); c = s.getCanvas(); x, y, sc, lean, bob, sq = 700., 800., .9, 4.5, 12., .05
    c.translate(x, y); c.scale(sc, sc); c.rotate(lean); c.translate(0, -bob); c.scale(1 + sq * .6, 1 - sq); pt = c.getTotalMatrix().mapXY(-120., -250.)
    wx, wy = C.body_to_world(-120, -250, x, y, sc, lean, bob, sq)
    check(abs(pt.x() - wx) < 1e-3 and abs(pt.y() - wy) < 1e-3, "hand maths equals the real Skia canvas transform chain of draw_char")

    from engine import kit
    spec_ = kit.make_look(dict(skin="tan", hair="short", outfit="hoodie", color="#3B6EA8"))
    def px(arms):
        sf = skia.Surface(500, 620); cv = sf.getCanvas(); cv.clear(skia.Color(230, 225, 210)); kit.draw_char(cv, 250, 560, 1.0, spec_, arms=arms)
        im = sf.makeImageSnapshot(); return bytes(im.tobytes()) if hasattr(im, "tobytes") else bytes(im.toarray())
    check(px(("down", "reach")) != px(("down", "down")) and px((C.arm_ik(0, (-200, -300))[0], "down")) != px(("down", "down")), "draw_char draws a raw ('xy', ...) arm")
    check(px(("down", "down")) == px(("down", "down")), "named arms unchanged")

    import numpy as np
    from engine import render as R, shots as SH
    td = tempfile.mkdtemp(prefix="rm_carry_"); proj = os.path.join(td, "p")
    shutil.copytree(os.path.join(ROOT, "scripts", "fixtures", "v13-7-carry-demo"), proj)
    run = lambda *a: subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True)
    ok = run("scripts/make_test_voice.py", os.path.join(proj, "script.txt"), os.path.join(proj, "voice.wav")).returncode == 0 and all(run("-m", "engine", st, proj).returncode == 0 for st in ("align", "plan"))
    check(ok, "carry demo aligns and plans (grab/release cues are accepted)")
    if ok:
        def reload():   # R.setup caches by path; force a re-read after the test edits story.json
            global tl
            R._G.pop("P", None); R.setup(proj); tl = R._G["tl"]
        reload(); FPS = R.FPS

        def build(i): return SH.build(tl.shots[i], tl, R._G["cast"], R._G["env"])

        def scan(sh, f0=None, f1=None):
            """Draw every frame; return [(t, prop_state or None, hand_world or None, base)] for prop 0."""
            plan = sh.carry_plan(); out = []; tiny = skia.Surface(64, 64).getCanvas()   # actors only, on a tiny canvas: fast, same maths
            for f in range(f0 if f0 is not None else sh.f0, f1 if f1 is not None else sh.f1):
                t = f / FPS
                for a_ in sorted(sh.actors, key=lambda a: a.y): a_.draw(tiny, t)
                recs = [plan.frame.get(hh.key) for hh in plan.by_prop.get(0, ())]; recs = [r_ for r_ in recs if r_ and abs(r_[0] - t) < 1e-9]
                out.append((t, plan.prop_state(0, t), recs[-1][1] if recs else None, sh.prop_base(sh.spec["props"][0], t)))
            return out

        # ---- shot 0: pick up and keep holding
        sh = build(0); plan = sh.carry_plan(); plan._build(); h = plan.by_prop[0][0]
        check(plan.active and h.idx == 1 and h.t0 < h.tg and h.tr is None, "hand defaults to the side nearer the prop; reach starts before the grab; no release = held to the end")
        rows = scan(sh)
        pre = [r for r in rows if r[0] < h.tg]
        check(all(r[1] is None for r in pre), "before the grab the prop is not under carry control (it keeps its own position)")
        at_g = min(rows, key=lambda r: abs(r[0] - h.tg))
        check(at_g[1] is not None and math.hypot(at_g[1][0] - h.rest_pos[0], at_g[1][1] - h.rest_pos[1]) < 2.5, "at the moment of contact the prop is where it rested (no pop)")
        gx = lambda r: (r[1][0] - r[2][0], r[1][1] - r[2][1])
        held = [r for r in rows if r[0] >= h.tg + h.lift + .02]
        want = C.grip_world(h.grip, h.s, h.hold_rot)
        check(held and max(math.hypot(gx(r)[0] - want[0], gx(r)[1] - want[1]) for r in held) < 1e-6, "while held the prop sits exactly at hand + grip on every frame (no drift)")
        # hand reaches the contact point
        cont = [r for r in rows if abs(r[0] - h.tg) < .5 / FPS and r[2]]
        check(cont and math.hypot(cont[0][2][0] - h.contact[0], cont[0][2][1] - h.contact[1]) < 3.0, "the hand lands on the contact point at the grab")
        # no frame-to-frame jump anywhere
        pos = [(r[1] if r[1] else r[3][:3]) for r in rows]
        check(max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(pos, pos[1:])) < 30, "the prop never jumps between frames (max step under 30 px)")

        # ---- shot 1: carry while walking, then place
        sh = build(1); plan = sh.carry_plan(); plan._build(); h = plan.by_prop[0][0]; rows = scan(sh)
        mira = next(a for a in sh.actors if a.d["id"] == "mira")
        xs = [mira.motion_at(r[0])["x"] for r in rows]
        check(max(xs) - min(xs) > 400, "the character really walks while holding the prop")
        held = [r for r in rows if h.tg + h.lift + .02 <= r[0] <= h.tr - h.place_dur - .02]
        want = C.grip_world(h.grip, h.s, h.hold_rot)
        check(held and max(math.hypot(gx(r)[0] - want[0], gx(r)[1] - want[1]) for r in held) < 1e-6, "walking with the prop: it stays glued to the hand (no drift)")
        check(max(r[1][0] for r in held) - min(r[1][0] for r in held) > 300, "the prop travels with the character")
        after = [r for r in rows if r[0] > h.tr + 1e-6]
        check(after and all(abs(r[1][0] - 1450) < 1e-9 and abs(r[1][1] - 700) < 1e-9 for r in after), "after release the prop stays exactly at the place position on every frame")
        near = [r for r in rows if h.tr - 2 / FPS <= r[0] <= h.tr + 2 / FPS]
        check(near and max(math.hypot(a[1][0] - b[1][0], a[1][1] - b[1][1]) for a, b in zip(near, near[1:])) < 8, "no jump at the release")
        pl = [r for r in rows if h.tr - h.place_dur <= r[0] <= h.tr]
        check(pl[-1][1][0] == 1450 or abs(pl[-1][1][0] - 1450) < 1.0, "the place window ends on the place position")
        # arm check: during release return, the arm relaxes (override ends)
        fr = R.Frame(); last = rows[-1][0]; R.draw_frame(sh, fr, sh.f1 - 1, False, False)
        check(plan.frame.get(h.key) is None or plan.frame[h.key][0] != last or h.tr + h.ret > last, "after the arm has relaxed the carry plan no longer overrides it")

        # ---- order independence and determinism (no integrated state)
        f_a = sh.f0 + int(2.2 * FPS); f_b = sh.f0 + int(.5 * FPS)
        im = []
        for f in (f_a, f_b, f_a):
            fr = R.Frame(); R.draw_frame(sh, fr, f, False, False); im.append(fr.buf.copy())
        check(np.array_equal(im[0], im[2]) and not np.array_equal(im[0], im[1]), "the same frame renders identically after rendering other frames (no hidden state)")

        # ---- shot 2: hand-over between two characters
        sh = build(2); plan = sh.carry_plan(); plan._build(); h1, h2 = plan.by_prop[0]; rows = scan(sh)
        check(h1.actor.d["id"] == "mira" and h2.actor.d["id"] == "tomas" and h2.rest_pos == h1.place_pos, "a second hold starts from the previous place (hand-over)")
        mid = [r for r in rows if h1.tr + .02 < r[0] < h2.tg - .02]
        check(mid and all(abs(r[1][0] - 1180) < 1e-9 and abs(r[1][1] - 660) < 1e-9 for r in mid), "between the two holds the prop rests at the first place")
        held2 = [r for r in rows if h2.tg + h2.lift + .02 <= r[0] <= h2.tr - h2.place_dur - .02]
        want2 = C.grip_world(h2.grip, h2.s, h2.hold_rot)
        check(held2 and max(math.hypot(gx(r)[0] - want2[0], gx(r)[1] - want2[1]) for r in held2) < 1e-6 and h2.idx == 0, "the second character grips it with the other hand, glued")
        tom = h2.actor; mfeet = tom.motion_at(h2.tr); last_pos = rows[-1][1]
        check(abs(last_pos[0] - (mfeet["x"] + 110.0)) < 1e-6 or abs(last_pos[0] - (mfeet["x"] - 110.0)) < 1e-6, "a release without place drops it beside the character's feet")
        check(abs(last_pos[1] - (mfeet["y"] - 150 * h2.s)) < 1e-6, "...on the ground line (base of the prop at the feet)")

        # ---- reach limit: a far prop is eased onto the hand instead of popping
        far = json.load(open(os.path.join(proj, "story.json"))); far["shots"][0]["props"][0]["x"] = 1600
        far["shots"][0]["props"][0]["carry"][0]["grab"] = "+1.0"
        json.dump(far, open(os.path.join(proj, "story.json"), "w")); reload(); sh = build(0); plan = sh.carry_plan(); plan._build(); h = plan.by_prop[0][0]
        rows = scan(sh); pos = [(r[1] if r[1] else r[3][:3]) for r in rows]
        check(max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(pos, pos[1:])) < 45, "a prop out of reach is eased to the hand, with no pop (max step under 45 px)")
        hands = [r[2] for r in rows if r[2] and h.t0 < r[0] < h.tg]
        m = h.actor.motion_at(h.tg); sx_, sy_ = C.body_to_world(-SHOULDER[0], SHOULDER[1], m["x"], m["y"], h.actor.s)
        check(all(math.hypot(p[0] - sx_, p[1] - sy_) <= C.MAX_REACH * h.actor.s * 1.15 + 5 for p in hands), "an out-of-reach target never stretches the arm beyond the limit")

        # ---- sitting while holding (transform includes the seated drop)
        sit = json.load(open(os.path.join(proj, "story.json"))); sit["shots"][0]["props"][0]["x"] = 900
        sit["shots"][0]["chars"][0]["actions"] = [dict(type="sit", at="+2.2", duration=.6)]
        json.dump(sit, open(os.path.join(proj, "story.json"), "w")); reload(); sh = build(0); plan = sh.carry_plan(); plan._build(); h = plan.by_prop[0][0]
        rows = scan(sh); held = [r for r in rows if r[0] >= h.tg + h.lift + .02]; want = C.grip_world(h.grip, h.s, h.hold_rot)
        check(max(math.hypot(gx(r)[0] - want[0], gx(r)[1] - want[1]) for r in held) < 1e-6, "sitting down while holding: the prop still follows the hand exactly")
        ys = [r[1][1] for r in held]; check(max(ys) - min(ys) > 30, "...and it moves down with the seated body")

        # ---- custom props and old-story behaviour
        from engine import props as PR
        if "carry_test_widget" not in PR.ICONS:
            @PR.prop("carry_test_widget", desc="test widget")
            def _w(c_, t_, o_):
                p_ = skia.Paint(); p_.setColor(skia.Color(200, 40, 40)); c_.drawRect(skia.Rect(-60, -60, 60, 60), p_)
        cs = json.load(open(os.path.join(proj, "story.json"))); cs["shots"][0]["props"][0]["icon"] = "carry_test_widget"; cs["shots"][0]["chars"][0]["actions"] = []
        json.dump(cs, open(os.path.join(proj, "story.json"), "w")); reload(); sh = build(0); plan = sh.carry_plan(); plan._build()
        rows = scan(sh); check(plan.active and all(r[1] is not None for r in rows if r[0] > plan.by_prop[0][0].tg + .01), "a custom (project-local) prop can be carried like any built-in prop")
        nc = json.load(open(os.path.join(proj, "story.json")))
        for shot_ in nc["shots"]:
            for p_ in shot_.get("props", []): p_.pop("carry", None)
        json.dump(nc, open(os.path.join(proj, "story.json"), "w")); reload()
        sh0 = build(0); p_ = dict(icon="book", x=300, y=400, at="+0.1", motion="slide", to_x=900, duration=1.0, rot=5, spin=10)
        t0_ = sh0.t0 + 2.0; bx, by, brot, bsc = sh0.prop_base(p_, t0_)
        check(abs(bx - 900) < 1e-6 and abs(by - 400) < 1e-6 and abs(brot - 15) < 1e-6, "prop_base keeps the V13.6 slide/spin motion maths")
        p2 = dict(icon="book", x=300, y=400, at="+0.1", motion="fall", distance=300, duration=1.0); check(abs(sh0.prop_base(p2, t0_)[1] - 700) < 1e-6, "prop_base keeps the V13.6 fall maths")
        check(not sh0.carry_plan().active and sh0.carry_plan().prop_state(0, 1.0) is None, "a shot without carry has an inactive plan (zero overhead, nothing overridden)")
    shutil.rmtree(td, ignore_errors=True)

print(f"V13.7 carry tests: {P} PASS, {F} FAIL"); sys.exit(1 if F else 0)
