#!/usr/bin/env python3
"""V13.7 character-articulation tests (Phase: character articulation + the facial pieces that ship with it).
Pure-Python checks always run; the Skia/engine checks run when skia-python is importable (otherwise they are reported as SKIPPED)."""
import copy, json, math, os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
P = F = 0


def check(ok, msg):
    global P, F
    if ok: P += 1; print("PASS:", msg)
    else: F += 1; print("FAIL:", msg)


from engine import articulation as A, actor_motion as AM

# ---- articulation maths
tr = [A.trapezoid(i / 200) for i in range(201)]
check(abs(tr[0]) < 1e-9 and abs(tr[-1] - 1) < 1e-9, "trapezoid starts at 0 and ends at 1")
check(all(b >= a - 1e-12 for a, b in zip(tr, tr[1:])), "trapezoid never goes backwards")
check(tr[2] < 0.01 * 2 * 1.2 and A.trapezoid(.5) == 0.5, "trapezoid eases in (slow first frames) and is centred")
check(abs((tr[100] - tr[99]) * 200 - 1 / (1 - .15)) < 0.02, "trapezoid cruise speed is 1/(1-r)")
check(A.gait_envelope(0, 1, 3) == 0 and A.gait_envelope(3.5, 1, 3) == 0 and abs(A.gait_envelope(2, 1, 3) - 1) < 1e-9, "gait envelope is 0 outside, 1 mid-walk")
check(0 < A.gait_envelope(1.1, 1, 3) < A.gait_envelope(1.2, 1, 3) < 1, "gait envelope ramps up smoothly after the start")
check(0 < A.gait_envelope(2.9, 1, 3) < A.gait_envelope(2.8, 1, 3), "gait envelope ramps down before the stop")
check(abs(A.gait_envelope(1.1, 1, 1.2) - A.gait_envelope(1.1, 1, 1.2)) == 0 and A.gait_envelope(1.1, 1, 1.2) <= 1, "very short moves stay in range")
check(A.anticipation(.5, 1) == 0 and A.anticipation(1.2, 1) == 0 and 0.9 < A.anticipation(.999, 1) <= 1 and 0 < A.anticipation(1.05, 1) < 1, "anticipation bumps just before the start and releases after")
check(A.follow_through(.9, 1) == 0 and A.follow_through(1.5, 1) == 0 and A.follow_through(1.1, 1) > 0 and min(A.follow_through(1 + i * .01, 1) for i in range(45)) < 0, "follow-through overshoots, rebounds and ends")
ph = [A.blink_phase(i / 100, 2.5, 0.7) for i in range(2500)]
check(set(ph) <= {0, 1, 2} and 2 in ph and 1 in ph, "blink uses open/half/closed")
check(0.01 < ph.count(2) / len(ph) < 0.12, "blink keeps eyes open most of the time")
check(ph == [A.blink_phase(i / 100, 2.5, 0.7) for i in range(2500)], "blink is deterministic")
dbl = [A.blink_phase(5.0 + .26 + .05, 2.5, 0.0)]; check(dbl[0] in (1, 2), "every third blink is a double blink (n=2 repeats at +0.26 s)")
sac = [A.saccade(i / 30, 1.3) for i in range(300)]
check(all(abs(x) <= .351 and abs(y) <= .2 for x, y in sac) and len(set(sac)) > 3, "idle eye drift is small and varies")
check(sac == [A.saccade(i / 30, 1.3) for i in range(300)], "idle eye drift is deterministic")
check(A.dir_vector(0, 0) == (0, 0) and A.dir_vector(500, 0)[0] == 1 and A.dir_vector(-500, 500) == (-1, 1), "dir_vector is clamped to -1..1")
check(all(-1 <= a <= 1 and -1 <= b <= 1 for a, b in A.LOOK_DIRS.values()) and "camera" in A.LOOK_DIRS, "named eye directions are valid")
for kind in A.REACT_KINDS:
    end = A.react(kind, 1.0); mid = [A.react(kind, i / 20) for i in range(21)]
    check(all(math.isfinite(v) for r in mid for v in r.values() if isinstance(v, float)) and
          all(abs(end.get(k, 0)) < 0.08 for k in ("face", "nod", "tilt", "squash", "lean")), f"reaction '{kind}' is finite and settles to rest")
check(A.react("startle", .1).get("eyes") == "wide" and A.react("flinch", .1).get("eyes") == "closed", "startle widens, flinch closes the eyes")

# ---- action primitives: old behaviour unchanged (golden values captured from V13.6) and new actions
acts = [dict(type="walk_to", _t=1.0, duration=1.0, to_x=900), dict(type="jump", _t=2.5, duration=.8, height=100),
        dict(type="run", _t=3.5, duration=1.0, to_x=300), dict(type="tremble", _t=4.8, duration=.5)]
gold = {0.5: (500.0, 800.0, False, False, 0), 1.5: (700.0, 800.0, True, False, 1), 2.0: (900.0, 800.0, False, False, 1), 2.9: (900.0, 700.0, False, False, 1),
        3.9: (692.7051, 800.0, False, True, -1), 4.4: (314.683, 800.0, False, True, -1), 5.0: (294.1185, 802.7968, False, False, -1)}
same = True
for t, (gx, gy, gw, gr, gd) in gold.items():
    m = AM.evaluate_actions(copy.deepcopy(acts), t, 500, 800)
    same &= abs(m["x"] - gx) < 1e-3 and abs(m["y"] - gy) < 1e-3 and m["walking"] == gw and m["running"] == gr and m["direction"] == gd
check(same, "walk_to / jump / run / tremble give exactly the V13.6 results")
sit = [dict(type="sit", _t=1.0, duration=1.0), dict(type="stand", _t=3.0, duration=1.0)]
vals = [AM.evaluate_actions(sit, t, 0, 0)["sit"] for t in (0.5, 1.5, 2.0, 2.9, 3.5, 4.5)]
check(vals[0] == 0 and 0 < vals[1] < 1 and vals[2] == 1 and vals[3] == 1 and 0 < vals[4] < 1 and vals[5] == 0, "sit eases down, holds, and stand eases back up")
tn = [dict(type="turn", _t=1.0, duration=1.0, to_face=.7), dict(type="turn", _t=3.0, duration=1.0, to_face=-.5)]
m1 = AM.evaluate_actions(tn, 1.5, 0, 0); m2 = AM.evaluate_actions(tn, 3.5, 0, 0); m0 = AM.evaluate_actions(tn, .5, 0, 0)
check(m0["face_to"] is None and m1["face_to"] == .7 and 0 < m1["face_k"] < 1 and m2["face_from"] == .7 and m2["face_to"] == -.5, "turn chains from the previous turn")
mv = AM.evaluate_actions(acts, 1.5, 500, 800)
check(mv["move_end"] == 2.0 and 0 < mv["move_u"] < 1, "move progress and end time are reported")
story = dict(cast={"a": {}}, shots=[dict(kind="wide", s=[0], chars=[dict(id="a", actions=[dict(type="turn", at="+0.1", duration=.4), dict(type="turn", at="+0.1", duration=.4, to_face=3),
                                                                                         dict(type="sit", at="+0.2", duration=.5), dict(type="stand", at="+1", duration=.5)])])])
errs = AM.validate_actor_actions(story)
check(len(errs) == 2 and any("needs to_face" in e for e in errs) and any("between -1 and 1" in e for e in errs), "validator rejects a turn without to_face or with an out-of-range value, accepts sit/stand")

# ---- skia-dependent checks
try:
    import skia
    from engine import kit
    have_skia = True
except Exception as e:
    have_skia = False; print("SKIPPED: Skia not importable:", str(e)[:80])

if have_skia:
    spec = kit.make_look(dict(skin="tan", hair="short", outfit="hoodie", color="#3B6EA8"))
    for p, (l, r) in kit.POSES.items(): assert l in kit.ARM and r in kit.ARM, p
    check(True, "every pose uses defined arm shapes")
    check(all(e[0] in ("dot", "half", "wide", "closed") and e[1] in ("smile", "smirk", "flat", "o", "mid", "open", "grin", "gritted") for e in kit.EMOTIONS.values()), "every emotion uses a drawable eye and mouth shape")
    check(len(kit.POSES) == 25 and len(kit.EMOTIONS) == 21 and {"reach", "clap", "cheer"} <= set(kit.POSES) and {"grin", "scared", "skeptical"} <= set(kit.EMOTIONS), "V13.6 names kept, V13.7 names added")

    def px(**kw):
        s = skia.Surface(500, 620); c = s.getCanvas(); c.clear(skia.Color(230, 225, 210)); kit.draw_char(c, 250, 560, 1.0, spec, **kw)
        return s.makeImageSnapshot().tobytes() if hasattr(s.makeImageSnapshot(), "tobytes") else bytes(s.makeImageSnapshot().toarray())
    base = px()
    check(base == px(look=(0, 0), lean=0, nod=0, arm_swing=0, sit=0, brow2=None), "new draw_char parameters at their defaults reproduce the old drawing exactly")
    for name, kw in dict(look_left=dict(look=(-1, 0)), look_up=dict(look=(0, -1)), lean=dict(lean=5), nod=dict(nod=1), swing=dict(arm_swing=1), sit=dict(sit=1),
                         grin=dict(mouth="grin"), gritted=dict(mouth="gritted"), brow2=dict(brow=0, brow2=1)).items():
        check(px(**kw) != base, f"draw_char '{name}' changes the picture")
    check(px(look=(-1, 0)) != px(look=(1, 0)), "eyes look left differently from right")

    # ---- engine-level: real project render through Actor
    td = tempfile.mkdtemp(prefix="rm_art_"); proj = os.path.join(td, "p"); shutil.copytree(os.path.join(ROOT, "scripts", "fixtures", "v13-7-articulation-demo"), proj)
    run = lambda *a: subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True)
    r = run("scripts/make_test_voice.py", os.path.join(proj, "script.txt"), os.path.join(proj, "voice.wav"))
    ok = r.returncode == 0 and all(run("-m", "engine", s, proj).returncode == 0 for s in ("align", "plan"))
    check(ok, "demo project aligns and plans")
    if ok:
        from engine import render as R, shots as SH
        import numpy as np
        R.setup(proj); tl = R._G["tl"]

        def frame(i, sec):
            shot = SH.build(tl.shots[i], tl, R._G["cast"], R._G["env"]); f = min(shot.f0 + int(sec * R.FPS), shot.f1 - 1); fr = R.Frame(); R.draw_frame(shot, fr, f, False, False)
            return fr.buf[..., :3].copy()
        a, b = frame(0, 1.6), frame(0, 1.6)
        check(np.array_equal(a, b), "the same frame renders identically twice (deterministic)")
        walk = [frame(0, s) for s in (.2, .5, 1.0, 1.2, 2.0, 2.6)]
        check(all(not np.array_equal(walk[i], walk[i + 1]) for i in range(5)), "the path walk changes from frame to frame")
        sh0 = SH.build(tl.shots[0], tl, R._G["cast"], R._G["env"]); mira = next(x for x in sh0.actors if x.d["id"] == "mira")
        xs = [mira.motion_at(sh0.t0 + k / 30)["x"] for k in range(0, 90)]
        v = [abs(b_ - a_) for a_, b_ in zip(xs, xs[1:])]
        check(v[1] < 0.4 * max(v), "path walk eases in: first-frame speed is well below cruise speed")
        check(abs(xs[0] - 300) < 5, "path walk starts at its x position")
        check(any(np.abs(frame(1, 0.2).astype(int) - frame(1, 1.6).astype(int)).sum() > 0 for _ in [0]), "eye tracking/beat shot changes over time")
        sh2 = SH.build(tl.shots[2], tl, R._G["cast"], R._G["env"]); tom = next(x for x in sh2.actors if x.d["id"] == "tomas")
        check(len(tom.reacts) == 1 and tom.reacts[0][1] == "startle", "react beat key is read")
        lv_t = tom.look_vec("mira", sh2.t0 + .5)
        check(lv_t is not None and lv_t[0] < 0, "look: <character id> resolves to an eye vector toward that character")
        check(tom.look_vec("left", 0) == (-1.0, 0.0) and tom.look_vec([0, 0], 0) is not None and tom.look_vec("nobody", 0) is None, "look accepts names, points, and ignores unknown targets")
    shutil.rmtree(td, ignore_errors=True)

print(f"V13.7 articulation tests: {P} PASS, {F} FAIL"); sys.exit(1 if F else 0)
