#!/usr/bin/env python3
"""Real end-to-end smoke test (V12.1): needs skia-python + ffmpeg (skips cleanly if they are missing).

    python3 scripts/smoke_render.py [--keep]

Builds a synthetic voice for examples/v9-rocket-demo, then runs align, plan, stills, render (landscape, 360p, so it
takes about a minute on one CPU), audio, final and QA on a temporary copy, and checks the MP4. Unlike the offline
self-tests it draws real pixels, so a Skia API change or a broken set/prop shows up here."""
import os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def main():
    from engine.dependencies import dependency_problems
    problems = dependency_problems()
    if problems:
        print("SKIP: smoke render needs the renderer dependencies:"); [print("  -", p) for p in problems]; return 0
    td = tempfile.mkdtemp(prefix="rm_smoke_"); proj = os.path.join(td, "p")
    shutil.copytree(os.path.join(ROOT, "examples", "v9-rocket-demo"), proj)
    run = lambda *a: subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True)
    r = run("scripts/make_test_voice.py", os.path.join(proj, "script.txt"), os.path.join(proj, "voice.wav")); assert r.returncode == 0, r.stderr
    ok = True
    for step in (["align", proj], ["plan", proj], ["stills", proj, "--fracs", ".5"], ["all", proj, "--res", "360", "--format", "landscape"]):
        r = run("-m", "engine", *step); good = r.returncode == 0
        print(("PASS" if good else "FAIL") + f": engine {step[0]}"); ok &= good
        if not good: print((r.stdout + r.stderr)[-1500:]); break
    if ok:
        outs = [f for f in os.listdir(os.path.join(proj, "out")) if f.endswith(".mp4")]
        r = run("-m", "engine", "qa", os.path.join(proj, "out", outs[0])) if outs else None
        good = bool(outs) and r.returncode == 0; print(("PASS" if good else "FAIL") + ": final MP4 exists and passes QA"); ok &= good
        if not good and r: print(r.stdout[-1500:])
    if "--keep" in sys.argv: print("kept", td)
    else: shutil.rmtree(td, ignore_errors=True)
    print("SMOKE " + ("PASSED" if ok else "FAILED")); return 0 if ok else 1


if __name__ == "__main__": sys.exit(main())
