#!/usr/bin/env python3
"""V12 regression tests: living camera, cue lead, soft background logic, final-MP4 QA, package check.

Runs offline. If skia-python is missing a stub is used (logic only, nothing is drawn). The QA tests use real
ffmpeg on generated test videos and are skipped when ffmpeg is absent. These tests do NOT replace looking at
a real render.
"""
from __future__ import annotations
import copy, json, math, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import selftest_v11 as v11  # noqa: E402  (shared helpers: check, ensure_skia, synth_project)

check = v11.check


def test_camera_math():
    from engine.camera import catmull_rom, drift, kick, bg_mix, blur_rgba
    import numpy as np
    pts = [[700, 545], [960, 480], [1200, 545], [1300, 600]]
    ok = all(math.dist(catmull_rom(pts, i / (len(pts) - 1)), pts[i]) < 1e-6 for i in range(len(pts)))
    check(ok, "camera path passes exactly through every via-point")
    check(catmull_rom(pts, 0) == (700.0, 545.0) and catmull_rom(pts, 1) == (1300.0, 600.0), "camera path starts and ends on its first/last point")
    mx = max(max(abs(drift(t / 10, 8, seed)[0]), abs(drift(t / 10, 8, seed)[1])) for t in range(0, 300) for seed in (0, 7, 91))
    check(mx <= 8.0001 and drift(3.3, 0) == (0.0, 0.0), f"hold drift stays within its amplitude (max {mx:.2f}px) and is off at 0")
    check(drift(2.0, 8, 5) == drift(2.0, 8, 5), "drift is deterministic (cache-safe)")
    ks = [dict(t=2.0, amp=14, dur=0.35, roll=1.2)]
    check(kick(1.99, ks) == (0.0, 0.0, 0.0) and kick(2.35, ks) == (0.0, 0.0, 0.0), "kick is zero before it starts and after it ends")
    mid = kick(2.1, ks); late = kick(2.3, ks)
    check(max(abs(mid[0]), abs(mid[1])) <= 14 and abs(late[0]) <= abs(14) * (1 - 0.3 / 0.35) ** 2 + 1e-9, "kick stays within amp and decays toward zero")
    check(bg_mix(1.0, 0.5, {}) == 0.0, "no bg_blur means a fully sharp background")
    cam = {"bg_blur": 6, "bg_focus": [0, 1]}
    check(bg_mix(0, 0.0, cam) == 0.0 and abs(bg_mix(0, 1.0, cam) - 1.0) < 1e-9 and 0 < bg_mix(0, 0.5, cam) < 1, "bg_focus ramps from sharp to soft over the shot")
    cam_r = dict(cam, rack_dur=0.5)
    check(bg_mix(1.9, 0.2, cam_r, rack_t=2.0) == 0.0 and bg_mix(2.6, 0.2, cam_r, rack_t=2.0) == 1.0 and 0 < bg_mix(2.25, 0.2, cam_r, rack_t=2.0) < 1, "rack focus pulls around its cue")
    img = np.zeros((60, 80, 4), np.uint8); img[:, 40:] = 255; img[..., 3] = 255
    soft = blur_rgba(img, 4)
    check(soft.shape == img.shape and soft.dtype == np.uint8 and (soft[..., 3] == 255).all(), "background blur keeps shape, dtype and opacity")
    check(0 < int(soft[30, 40, 0]) < 255 and abs(int(soft[30, 40, 0]) - 128) < 40 and blur_rgba(img, 0) is img, "background blur softens a hard edge (and sigma 0 is a no-op)")


def test_camera_validation():
    from engine.camera import validate_camera
    timing = {"sentences": [{"i": 0, "text": "The door slammed shut."}, {"i": 1, "text": "Noah froze."}]}
    def story(cam): return {"shots": [{"s": [0, 1], "cam": cam}]}
    good = {"zoom": [1, 1.1], "path": [[800, 500], [1100, 520]], "drift": 8, "bg_blur": 6, "bg_focus": [0, 1], "rack_at": "slammed", "rack_dur": 0.5,
            "kicks": [{"at": "slammed shut", "amp": 14, "dur": 0.35, "roll": 1.2, "sound": True}]}
    check(validate_camera(story(good), timing) == [], "a complete valid V12 camera passes validation")
    bad_cases = {
        "unknown key": {"zoomm": 1}, "one-point path": {"path": [[1, 2]]}, "drift too large": {"drift": 100}, "blur too large": {"bg_blur": 50},
        "bad bg_focus": {"bg_focus": [0, 2]}, "kick without cue": {"kicks": [{"amp": 5}]}, "cue not in narration": {"kicks": [{"at": "exploded loudly"}]},
        "rack cue not in narration": {"bg_blur": 4, "rack_at": "dragon"}, "negative amp": {"kicks": [{"at": "slammed", "amp": -3}]}}
    missed = [n for n, c in bad_cases.items() if not validate_camera(story(c), timing)]
    check(not missed, f"validation rejects malformed camera settings ({len(bad_cases)} cases) {missed}")


def build_demo_shots(story_edit=None):
    from engine import render as R
    from engine.shots import build
    tmp = tempfile.mkdtemp(); P = os.path.join(tmp, "p"); v11.synth_project("v10-clone-action-demo", P)
    if story_edit:
        s = json.load(open(P + "/story.json")); story_edit(s); json.dump(s, open(P + "/story.json", "w"))
    story, tl, cast = R.load_project(P); os.makedirs(P + "/work", exist_ok=True)
    env = R.Env(tl, R.voice_path(P), os.path.join(P, "work", "mouth.json"))
    return tmp, tl, cast, env, [build(s, tl, cast, env) for s in tl.shots]


def test_cue_lead_and_shot_integration():
    from engine.camera import validate_camera
    tmp, tl, cast, env, shots = build_demo_shots()
    sh = next(s for s in tl.shots if s["sents"]); word = tl.S[sh["sents"][0]]["words"][2]
    exact = tl.out(word["t"]); phrase = word["w"]
    tl.lead = 0.067; got = tl.cue(sh, phrase)
    check(abs(got - max(sh["t0"], exact - 0.067)) < 1e-9, f"phrase cues land 2 frames before the word (default lead {tl.lead})")
    tl.lead = 0.0; check(abs(tl.cue(sh, phrase) - max(sh["t0"], exact)) < 1e-9, "cue_lead 0 restores exact word time")
    tl.lead = 0.067; check(abs(tl.cue(sh, 0.5) - (sh["t0"] + (sh["t1"] - sh["t0"]) * .5)) < 1e-9 and abs(tl.cue(sh, "+1.5") - (sh["t0"] + 1.5)) < 1e-9, "fraction and +seconds cues are not shifted")
    shutil.rmtree(tmp, ignore_errors=True)

    def edit(s):
        sents = s["shots"][0]["s"]; s["shots"][0]["cam"] = {"zoom": [1.0, 1.1], "path": [[800, 520], [1000, 480], [1150, 540]], "drift": 8, "bg_blur": 6, "bg_focus": [0, 1]}
    tmp, tl, cast, env, shots = build_demo_shots(edit)
    s0 = shots[0]
    z, fx, fy, rot = s0.camera(0.0); z1, fx1, fy1, _ = s0.camera(1.0)
    check(abs(fx - 800) < 1e-6 and abs(fx1 - 1150) < 1e-6, "Shot.camera follows the curved path from its first to its last point")
    dx, dy, dr = s0.camera_extra(s0.t0 + 3.0)
    check(abs(dx) <= 8.001 and abs(dy) <= 8.001 and dr == 0.0, "Shot.camera_extra applies bounded drift without roll")
    s0.prepare()
    check(s0.bg_soft is not None and shots[1].bg_soft is None, "prepare() builds the soft background only for shots that ask for bg_blur")
    shutil.rmtree(tmp, ignore_errors=True)


def test_camera_demo():
    from engine import render as R
    tmp = tempfile.mkdtemp(); P = os.path.join(tmp, "p"); v11.synth_project("v12-camera-demo", P)
    story, tl, cast = R.load_project(P)
    check(not [w for w in tl.warn if "cue" in w.lower()], "the V12 camera demo's cue words ('burst', 'shouted', 'finally') all resolve")
    check(sum(1 for sh in story["shots"] if sh.get("cam")) >= 6, "the V12 camera demo really uses the new cam keys")
    shutil.rmtree(tmp, ignore_errors=True)


def test_soft_background_drawing():
    from engine import shots as S
    class Rec:
        def __init__(s): s.calls = []
        def drawImage(s, img, x, y, samp=None, paint=None): s.calls.append(("soft" if img == "SOFT" else "sharp", paint is not None))
    class FakeShot:
        cam = {"bg_blur": 6, "bg_focus": [0, 1]}; rack_t = None; cur_t = 0.0; cur_u = 0.0; bg = "SHARP"; bg_soft = "SOFT"; _soft_failed = False
    fs = FakeShot(); c = Rec()
    fs.cur_u = 0.0; S.Shot.draw_bg(fs, c); check(c.calls == [("sharp", False)], "mix 0 draws only the sharp background")
    c = Rec(); fs.cur_u = 0.5; S.Shot.draw_bg(fs, c); check(c.calls == [("sharp", False), ("soft", True)], "mid mix crossfades: sharp then soft with alpha")
    c = Rec(); fs.cur_u = 1.0; S.Shot.draw_bg(fs, c); check(c.calls == [("soft", False)], "mix 1 draws only the soft background")
    class Boom(Rec):
        def drawImage(s, img, x, y, samp=None, paint=None):
            if img == "SOFT": raise RuntimeError("skia refused")
            super().drawImage(img, x, y, samp, paint)
    fs2 = FakeShot(); fs2.cur_u = 0.5; c = Boom()
    import contextlib, io
    with contextlib.redirect_stderr(io.StringIO()): S.Shot.draw_bg(fs2, c)
    check(fs2._soft_failed and c.calls[-1][0] == "sharp", "a Skia error in the soft background falls back to the sharp background instead of crashing")


def test_qa_on_real_video():
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        print("SKIP: ffmpeg/ffprobe not found; QA video tests skipped"); return
    from engine.qa import run_qa, parse_spans, parse_loudness
    f, b = parse_spans("freeze_start: 2.0\nfreeze_duration: 1.0\nblack_start:2 black_end:3 black_duration:1")
    check(f == [dict(start=2.0, duration=1.0)] and b[0]["duration"] == 1.0, "QA parses freeze/black log lines")
    check(parse_loudness("I:         -14.2 LUFS\nLRA:         3.1 LU\nPeak:       -1.4 dBFS") == (-14.2, 3.1, -1.4), "QA parses the loudness summary")
    tmp = tempfile.mkdtemp(); F = ["ffmpeg", "-v", "error", "-y"]
    def run(*a): subprocess.run(F + list(a), check=True)
    run("-f", "lavfi", "-i", "testsrc2=s=720x1280:r=30:d=8", "-f", "lavfi", "-i", "anoisesrc=d=8:c=pink:a=0.5:r=44100", "-af", "loudnorm=I=-14:TP=-4:LRA=7", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", tmp + "/good.mp4")
    run("-f", "lavfi", "-i", "testsrc2=s=720x1280:r=30:d=2", "-f", "lavfi", "-i", "color=c=black:s=720x1280:r=30:d=1", "-f", "lavfi", "-i", "color=c=0x336699:s=720x1280:r=30:d=4",
        "-f", "lavfi", "-i", "testsrc2=s=720x1280:r=30:d=2", "-f", "lavfi", "-i", "sine=f=440:d=9", "-filter_complex", "[0:v][1:v][2:v][3:v]concat=n=4:v=1:a=0[v]", "-map", "[v]", "-map", "4:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", tmp + "/bad.mp4")
    run("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", tmp + "/noaudio.mp4")
    r = {n: run_qa(f"{tmp}/{n}.mp4", verbose=False) for n in ("good", "bad", "noaudio")}
    check(r["good"]["status"] == "PASS", "QA passes a clean 30 fps video with -14 LUFS audio")
    check(any(abs(x["start"] - 2.0) < .15 and abs(x["duration"] - 1.0) < .2 for x in r["bad"]["black"]), "QA finds a 1 s black gap at 2 s")
    check(any(abs(x["start"] - 3.0) < .3 and x["duration"] > 3.0 for x in r["bad"]["freeze"]), "QA finds a 4 s frozen span at 3 s")
    check(r["bad"]["status"] == "FAIL" and r["noaudio"]["status"] == "FAIL", "QA fails a video with black/frozen spans and a video with no audio")
    check(os.path.exists(f"{tmp}/good_qa_sheet.jpg") and os.path.exists(f"{tmp}/good_qa.json"), "QA writes its report and contact sheet")
    shutil.rmtree(tmp, ignore_errors=True)


def test_package_check():
    import package_check
    tmp = tempfile.mkdtemp(); work = Path(tmp) / ROOT.name
    shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    rep = package_check.run(work)
    check(not rep.fails(), f"the package itself passes the package check {[r for r in rep.fails()]}")
    def mutated(fn):
        w2 = Path(tmp) / "m" / ROOT.name
        if w2.parent.exists(): shutil.rmtree(w2.parent)
        shutil.copytree(work, w2); fn(w2); return package_check.run(w2)
    def add_doc(line): return lambda w: (w / "references" / "story-format.md").open("a", encoding="utf-8").write("\n" + line + "\n")
    check(bool(mutated(add_doc("See `engine/does_not_exist.py` for details.")).fails()), "package check catches a doc that names a missing file")
    check(bool(mutated(add_doc("Run `python3 -m engine frobnicate` now.")).fails()), "package check catches a doc that names a non-existent command")
    check(bool(mutated(lambda w: (w / "requirements.txt").write_text("numpy\nsoundfile\n")).fails()), "package check catches a third-party import missing from requirements.txt")
    check(bool(mutated(lambda w: (w / "engine" / "__pycache__").mkdir()).fails()), "package check catches stray caches")
    check(bool(mutated(lambda w: (w / "SKILL.md").write_text((w / "SKILL.md").read_text(encoding="utf-8").replace("name: ultimate-cartoon-shorts-engine", "name: other-name", 1), encoding="utf-8")).fails()), "package check catches a skill name that differs from its folder")
    check(bool(mutated(lambda w: (w / "examples" / "marshmallow" / "story.json").write_text("{bad json")).fails()), "package check catches invalid example JSON")
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    stubbed = v11.ensure_skia()
    if stubbed: print("NOTE: skia-python not installed here; using a stub (logic tests only, nothing is drawn).")
    test_camera_math(); test_camera_validation(); test_cue_lead_and_shot_integration(); test_camera_demo(); test_soft_background_drawing()
    test_qa_on_real_video(); test_package_check()
    print("\nV12 regression tests complete. They do not replace visual review or a real MP4 render.")


if __name__ == "__main__":
    main()
