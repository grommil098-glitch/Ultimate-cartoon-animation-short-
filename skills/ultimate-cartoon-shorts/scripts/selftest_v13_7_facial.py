#!/usr/bin/env python3
"""V13.7 facial-animation tests: word-driven mouth shapes, speech emphasis, independent per-eye direction, and compatibility with old stories.
Pure-Python checks always run; Skia/engine checks run when skia-python is importable."""
import math, os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
P = F = 0


def check(ok, msg):
    global P, F
    if ok: P += 1; print("PASS:", msg)
    else: F += 1; print("FAIL:", msg)


from engine import articulation as A

V = A.visemes
check(V("mom", .6) == ["flat", "o", "flat"], "visemes: lip-closing consonants and a round vowel (mom)")
check(V("she", .4) == ["wide"] and V("down", .4) == ["o"] and V("and", .4) == ["open"], "visemes: ee, oo and ah vowels pick wide / o / open")
check(V("make", .5) == ["flat", "open"], "visemes: silent final e is not voiced")
check(V("Tomas.", .6) == ["o", "flat", "open"] and V("BANG!", .5) == ["flat", "open"], "visemes ignore case and punctuation")
check(V("", .3) == ["mid"] and V("123", .3) == ["mid"], "visemes: a word with no letters falls back to mid")
check(all(len(V(w, .18)) <= 2 for w in ("Tomas.", "mom", "please", "understand")), "visemes: short words are thinned so no shape lasts under ~0.09 s")
check(all(set(V(w, 2.0)) <= {"open", "wide", "o", "flat", "mid"} for w in ("rhythm", "strengths", "queue", "yes", "ok")), "visemes only use shapes the puppet can draw")
check(A.viseme_at("mom", .6, 0.0) == "flat" and A.viseme_at("mom", .6, .5) == "o" and A.viseme_at("mom", .6, 1.0) == "flat", "viseme_at walks through the word")
check(A.mouth_shape("closed", "open") is None and A.mouth_shape(None, "open") is None, "a silent voice keeps the resting mouth")
check(A.mouth_shape("mid", "open") == "mid" and A.mouth_shape("open", "open") == "open" and A.mouth_shape("open", "wide") == "wide" and A.mouth_shape("mid", "o") == "o" and A.mouth_shape("open", "flat") == "flat", "loudness and word shape combine as designed")
check(A.speech_emphasis("Hello", .5) == {} and A.speech_emphasis("Hello?", .5)["brow"] > 0 and A.speech_emphasis("Hello?", .5)["nod"] == 0, "a question lifts the brows only")
check(A.speech_emphasis("Stop!", .5)["nod"] > 0 and A.speech_emphasis("NEVER", .5)["brow"] > 0 and A.speech_emphasis("I", .5) == {}, "exclamations and ALL-CAPS words lift the brows and dip the head")
check(A.speech_emphasis("Stop!", 0)["brow"] == 0 and A.speech_emphasis("Stop!", 1)["brow"] < 1e-9 and A.speech_emphasis("Stop!", .5) == A.speech_emphasis("Stop!", .5), "emphasis rises and falls within the word and is deterministic")

try:
    import skia
    from engine import kit
    have = True
except Exception as e:
    have = False; print("SKIPPED: Skia not importable:", str(e)[:80])

if have:
    spec = kit.make_look(dict(skin="tan", hair="short", outfit="hoodie", color="#3B6EA8"))

    def px(**kw):
        s = skia.Surface(500, 620); c = s.getCanvas(); c.clear(skia.Color(230, 225, 210)); kit.draw_char(c, 250, 560, 1.0, spec, **kw)
        im = s.makeImageSnapshot(); return bytes(im.tobytes()) if hasattr(im, "tobytes") else bytes(im.toarray())
    check(px(mouth="wide") != px(mouth="mid") and px(mouth="wide") != px(mouth="open") and px(mouth="wide") != px(mouth="grin"), "the new 'wide' (ee) mouth is drawn and differs from the others")
    check(px(look=(-1, 0)) == px(look=(-1, 0), look2=(-1, 0)), "look2 equal to look is the same picture as no look2")
    check(px() == px(look2=None), "look2 omitted reproduces the previous drawing exactly")
    check(px(look=(-1, 0), look2=(1, 0)) != px(look=(-1, 0)) and px(look=(0, 0), look2=(0, -1), eyes="wide") != px(eyes="wide"), "the right eye can look somewhere else than the left")
    check(px(look=(.9, 0), look2=(-.9, 0)) != px(look=(-.9, 0), look2=(.9, 0)), "cross-eyed differs from wall-eyed")

    td = tempfile.mkdtemp(prefix="rm_face_"); proj = os.path.join(td, "p")
    shutil.copytree(os.path.join(ROOT, "scripts", "fixtures", "v13-7-articulation-demo"), proj)
    run = lambda *a: subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True)
    ok = run("scripts/make_test_voice.py", os.path.join(proj, "script.txt"), os.path.join(proj, "voice.wav")).returncode == 0 and all(run("-m", "engine", s, proj).returncode == 0 for s in ("align", "plan"))
    check(ok, "demo project aligns and plans")
    if ok:
        from engine import render as R, shots as SH
        import numpy as np
        R.setup(proj); tl = R._G["tl"]
        sh = SH.build(tl.shots[3], tl, R._G["cast"], R._G["env"]); mira = next(a for a in sh.actors if a.d["id"] == "mira")
        n_words = sum(len(tl.S[i].get("words", [])) for i in tl.shots[3]["sents"])
        tw = tl.talk_words(tl.shots[3], True)
        check(len(tw) == n_words and all(b > a for a, b, _ in tw) and all(tw[i][1] <= tw[i + 1][0] + 1e-9 for i in range(len(tw) - 1)), "Timeline.talk_words: one span per word, in order, no overlaps")
        check(tl.talk_words(tl.shots[3], None) == [] and tl.talk_words(tl.shots[3], False) == [], "no talk, no word spans")
        check(mira.visemes_on and mira.word_at(tw[0][0] + .05)[0] == tw[0][2] and mira.word_at(tw[0][0] - 1) is None, "Actor finds the spoken word at a time (and none outside speech)")
        rec = []; orig = SH.draw_char
        SH.draw_char = lambda c, x, y, s, sp, **kw: (rec.append(kw.get("mouth")), orig(c, x, y, s, sp, **kw))[1]
        try:
            def mouths(on):
                mira.visemes_on = on; rec.clear(); fr = R.Frame()
                for f in range(sh.f0, sh.f1):
                    R.draw_frame(sh, fr, f, False, False)
                return [m for m in rec]
            fr_on = mouths(True); fr_off = mouths(False)
        finally: SH.draw_char = orig; mira.visemes_on = True
        used_on = set(fr_on); used_off = set(fr_off)
        check({"wide", "o"} & used_on and len(used_on) >= 4, f"lip sync uses several word-driven shapes while talking {sorted(used_on)}")
        check(not ({"wide", "o"} & used_off), "visemes:false restores the V13.6 loudness-only mouth (no wide / o)")
        check(fr_on != fr_off, "word-driven mouths differ from loudness-only mouths")
        f_mid = sh.f0 + int((tw[1][0] + .1 - sh.t0) * R.FPS)
        a = R.Frame(); b = R.Frame(); R.draw_frame(sh, a, f_mid, False, False); R.draw_frame(sh, b, f_mid, False, False)
        check(np.array_equal(a.buf, b.buf), "a lip-synced frame renders identically twice (deterministic)")
        sh1 = SH.build(tl.shots[1], tl, R._G["cast"], R._G["env"]); m1 = next(x for x in sh1.actors if x.d["id"] == "mira")
        check(m1.base.get("look_r") is None and "look_r" in m1.base, "old stories: no right-eye field, so both eyes follow look")
        m1.d["look_r"] = "left"; check(m1.look_vec(m1.d["look_r"], sh1.t0) == (-1.0, 0.0), "look_r accepts the same targets as look")
    shutil.rmtree(td, ignore_errors=True)

print(f"V13.7 facial tests: {P} PASS, {F} FAIL"); sys.exit(1 if F else 0)
