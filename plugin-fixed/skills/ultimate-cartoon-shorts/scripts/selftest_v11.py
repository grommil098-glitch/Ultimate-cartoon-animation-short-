#!/usr/bin/env python3
"""V11 regression tests for the bugs fixed after the V10 audit.

Runs without a GPU or real video render. If skia-python is missing it substitutes a stub so the
engine's Python logic (validation, cue matching, cache keys, camera maths) still executes; when real
skia is installed the real module is used. These tests do NOT replace a visual review of a real render.
"""
from __future__ import annotations
import contextlib, io, json, math, os, shutil, struct, subprocess, sys, tempfile, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
EXAMPLES = ["marshmallow", "v9-rocket-demo", "v10-clone-action-demo"]


def check(cond, msg):
    if not cond: raise SystemExit(f"FAIL: {msg}")
    print(f"PASS: {msg}")


def ensure_skia():
    try:
        import skia  # noqa: F401
        return False
    except Exception:
        from unittest.mock import MagicMock
        class _Meta(type):
            def __getattr__(cls, n): return MagicMock()
        class _Paint(metaclass=_Meta):
            def __init__(self, *a, **k): pass
            def __getattr__(self, n): return MagicMock()
        class _Font:
            def __init__(self, *a, **k): pass
            def measureText(self, t, *a, **k): return 22.0 * len(str(t))
            def __getattr__(self, n): return MagicMock(return_value=10.0)
        sk = MagicMock(); sk.Paint = _Paint; sk.Font = _Font
        sys.modules["skia"] = sk
        if "soundfile" not in sys.modules:
            try: import soundfile  # noqa: F401
            except Exception: sys.modules["soundfile"] = MagicMock()
        return True


def synth_project(example, dst):
    """Copy an example and fabricate timing.json + a short wav so load_project/setup logic can run."""
    from engine.timing import sentences, norm
    if os.path.exists(dst): shutil.rmtree(dst)
    shutil.copytree(ROOT / "examples" / example, dst)
    ss = sentences(open(os.path.join(dst, "script.txt"), encoding="utf-8").read())
    t = 0.4; out = []
    for i, s in enumerate(ss):
        ws = [w for w in s.split() if norm(w)]; dur = max(1.2, len(ws) / 2.6)
        out.append(dict(i=i, text=s, start=round(t, 3), end=round(t + dur, 3),
                        words=[dict(w=w, n=norm(w), t=round(t + dur * k / max(1, len(ws)), 3)) for k, w in enumerate(ws)]))
        t += dur + 0.35
    T = dict(duration=round(t + .5, 3), method="fallback", matched=0.0, sentences=out)
    json.dump(T, open(os.path.join(dst, "timing.json"), "w"))
    sr = 16000; n = int(sr * T["duration"])
    with wave.open(os.path.join(dst, "voice.wav"), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(i / 20.0))) for i in range(n)))
    return len(ss)


# ---------------------------------------------------------------- child processes (format is fixed at import)
def child_camera():
    ensure_skia()
    import numpy as np
    from engine import render as R, kit
    class FC:
        def __init__(s): s.m = np.eye(3); s.st = []
        def save(s): s.st.append(s.m.copy())
        def restore(s): s.m = s.st.pop()
        def scale(s, x, y=None): y = x if y is None else y; s.m = s.m @ np.diag([x, y, 1.0])
        def translate(s, x, y): t = np.eye(3); t[0, 2] = x; t[1, 2] = y; s.m = s.m @ t
        def rotate(s, deg):
            a = math.radians(deg); s.m = s.m @ np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        def map(s, x, y): v = s.m @ np.array([x, y, 1.0]); return v[0], v[1]
    c = FC(); R._cam(c, 1.0, 960, 545, 0); px, py = c.map(960, 545)
    ok = abs(px - kit.OW / 2) < 1 and abs(py - kit.OH / 2) < 1
    print(f"{'PASS' if ok else 'FAIL'}: {os.environ.get('RM_FORMAT', 'landscape')} {kit.OW}x{kit.OH}: camera focus lands at ({px:.0f},{py:.0f}), centre is ({kit.OW / 2:.0f},{kit.OH / 2:.0f})")
    sys.exit(0 if ok else 1)


def child_portrait_warnings():
    ensure_skia()
    from engine import render as R
    tmp = tempfile.mkdtemp(); bad = []
    for ex in ("v9-rocket-demo", "v10-clone-action-demo"):
        synth_project(ex, os.path.join(tmp, ex))
        story, tl, cast = R.load_project(os.path.join(tmp, ex))
        w = [x for x in tl.warn if "9:16 crop" in x]
        if w: bad += [f"{ex}: {x[:120]}" for x in w]
    # a landscape-staged story MUST be flagged
    story = {"shots": [{"kind": "wide", "chars": [{"id": "a", "x": 420}, {"id": "b", "x": 1390}]}]}
    flagged = R.portrait_staging_warnings(story)
    ok = not bad and len(flagged) == 2
    print(f"{'PASS' if ok else 'FAIL'}: portrait staging warnings: shipped demos clean, bad x flagged ({len(flagged)}/2) {bad}")
    shutil.rmtree(tmp, ignore_errors=True); sys.exit(0 if ok else 1)


def run_child(name, fmt, res="720"):
    env = dict(os.environ, RM_FORMAT=fmt, RM_RES=res, PYTHONPATH=str(ROOT))
    r = subprocess.run([sys.executable, __file__, "--child", name], env=env, capture_output=True, text=True)
    print(r.stdout.strip())
    check(r.returncode == 0, f"{name} ({fmt}, {res}p)" + ("" if r.returncode == 0 else "\n" + r.stderr[-800:]))


# ---------------------------------------------------------------- parent tests
def test_splitter():
    from engine.timing import sentences
    cases = [
        ("He asked for more time. The answer was no. Noah walked away.", 3),
        ("Noah said no. Mia left the room.", 2),
        ('She shook her head and said, "No." Then she left.', 2),
        ('"Wait!" he shouted. Noah ran.', 2),
        ("\u201cWait!\u201d he shouted. Noah ran.", 2),
        ('"Wait. Stop!" he shouted. Noah ran.', 3),
        ('"I did it." Everyone called him a hero.', 2),
        ('"Mia!" Noah called. She turned.', 2),
        ("Dr. Lee arrived at 5 p.m. Noah waved.", 2),
        ("Wait... what? He froze.", 2),
        ("The No. 5 bus came. Noah got on.", 2),
        ("He lived in the U.S. Mia lived in Mt. Fuji.", 2),
        ("Martin Luther King Jr. spoke well. Noah listened.", 2),
    ]
    bad = [(t, len(sentences(t)), n) for t, n in cases if len(sentences(t)) != n]
    check(not bad, f"sentence splitter handles {len(cases)} edge cases (no/No., quotes, tags, abbreviations) {bad}")
    out = sentences('She said, "No." Then she left.')
    check(out[0].endswith('"No."'), "closing quote stays with the sentence it closes")
    counts = {ex: len(sentences((ROOT / "examples" / ex / "script.txt").read_text(encoding="utf-8"))) for ex in EXAMPLES}
    check(counts == {"marshmallow": 41, "v9-rocket-demo": 5, "v10-clone-action-demo": 15}, f"example scripts still split into the same sentence counts {counts}")


def test_materialize():
    from engine.actor_motion import evaluate_actions, validate_actor_actions
    acts = [dict(type="materialize", duration=1.5, _t=2.0)]
    vals = [evaluate_actions(acts, t, 0, 0, alpha=0.22)["alpha"] for t in (1.9, 2.0, 2.05, 2.5, 3.0, 3.6)]
    check(min(vals) >= 0.219 and vals[-1] == 1.0, "materialize on a translucent character restores smoothly (no blink to zero)")
    hid = [dict(type="materialize", duration=1.0, _t=1.0, start_hidden=True)]
    v = [evaluate_actions(hid, t, 0, 0, alpha=1.0)["alpha"] for t in (1.0, 1.5, 2.0)]
    check(v[0] == 0.0 and v[-1] == 1.0, "start_hidden materialize still appears from nothing")
    def story(actor): return {"cast": {"a": {}}, "shots": [{"s": [0], "chars": [dict(actor, id="a")]}]}
    check(bool(validate_actor_actions(story({"actions": [{"type": "materialize", "at": "+0.2"}]}))), "no-op materialize on a fully visible character is rejected")
    check(validate_actor_actions(story({"alpha": .2, "actions": [{"type": "materialize", "at": "+0.2"}]})) == [], "materialize on a translucent character is accepted")


def test_caches():
    from engine import render as R
    tmp = tempfile.mkdtemp(); P = os.path.join(tmp, "p"); synth_project("v10-clone-action-demo", P); os.makedirs(P + "/work")
    def build():
        story, tl, cast = R.load_project(P); wh = R.whip_flags(tl)
        env = R.Env(tl, R.voice_path(P), os.path.join(P, "work", "mouth.json"))
        return [R.seg_hash(tl, i, wh, env) for i in range(len(tl.shots))]
    def edit(fn):
        s = json.load(open(P + "/story.json")); fn(s); json.dump(s, open(P + "/story.json", "w"), indent=1); return build()
    base = build(); same = build()
    check(base == same, "unchanged story keeps identical segment hashes (cache still works)")
    h1 = edit(lambda s: s["cast"]["noah"].__setitem__("color", "#FF0000"))
    check(h1 != base, "editing the cast invalidates cached segments")
    cap_story = json.load(open(P + "/story.json")); cap_story["captions"] = {"enabled": True}; json.dump(cap_story, open(P + "/story.json", "w"), indent=1)
    try: build(); refused = False
    except SystemExit: refused = True
    check(refused, "a story that still sets captions is refused (V12.2: captions were removed)")
    h2 = edit(lambda s: s.pop("captions", None))
    check(h2 == h1, "removing the old captions key leaves the cast-edit hashes unchanged")
    mj = P + "/work/mouth.json"; k_old = json.load(open(mj))["key"]
    sr = 16000; n = int(sr * json.load(open(P + "/timing.json"))["duration"])
    with wave.open(P + "/voice.wav", "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(9000 * math.sin(i / 7.0) * (1 if (i // 4000) % 2 else .1))) for i in range(n)))
    build(); check(json.load(open(mj))["key"] != k_old, "replacing the voice rebuilds the lip-sync track")
    json.dump(["open"] * 10, open(mj, "w")); build()
    check(isinstance(json.load(open(mj)), dict), "legacy V10 mouth.json is ignored and rebuilt")
    shutil.rmtree(tmp, ignore_errors=True)


def test_examples_plan():
    from engine import render as R
    tmp = tempfile.mkdtemp()
    for ex in EXAMPLES:
        P = os.path.join(tmp, ex); synth_project(ex, P)
        story, tl, cast = R.load_project(P)
        bad = [w for w in tl.warn if "cue" in w.lower() or "school" in w.lower() or "location" in w.lower()]
        check(not bad, f"example '{ex}' validates with no warnings {bad}")
    shutil.rmtree(tmp, ignore_errors=True)


def test_mux_names():
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        print("SKIP: ffmpeg/ffprobe not found; output-name test skipped"); return
    from engine.audio import mux
    for (w, h, exp) in [(1920, 1080, "T.mp4"), (1280, 720, "T_720p.mp4"), (1080, 1920, "T_portrait.mp4"), (720, 1280, "T_portrait_720p.mp4")]:
        tmp = tempfile.mkdtemp(); os.makedirs(tmp + "/work")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=blue:s={w}x{h}:d=1:r=10", "-pix_fmt", "yuv420p", tmp + "/work/video.mp4"], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=d=1", tmp + "/work/mix.wav"], check=True)
        from engine.timing import engine_version; open(tmp + "/work/video.version", "w").write(engine_version())
        with contextlib.redirect_stdout(io.StringIO()): out = mux(tmp, "T")
        check(os.path.basename(out) == exp, f"{w}x{h} final is named {exp}")
        shutil.rmtree(tmp, ignore_errors=True)



def test_v11_1_dependencies_and_portrait_flash():
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    setup = (ROOT / "scripts" / "setup.sh").read_text(encoding="utf-8")
    check("skia-python" in req, "skia-python is listed as an installable project dependency")
    check("pip install -r requirements.txt" in setup, "setup script installs the shared requirements list")
    check("import numpy, scipy, soundfile, skia" in setup, "setup verifies Skia and the core audio/render imports")

    deps = (ROOT / "engine" / "dependencies.py").read_text(encoding="utf-8")
    cli = (ROOT / "engine" / "__main__.py").read_text(encoding="utf-8")
    check('"skia"' in deps and '"ffmpeg"' in deps, "dependency checker verifies Skia-Python and FFmpeg")
    check("require_render_dependencies()" in cli, "renderer CLI checks dependencies before loading the renderer")

    render = (ROOT / "engine" / "render.py").read_text(encoding="utf-8")
    check("skia.Rect(0, 0, OW, OH)" in render, "portrait payoff flash covers the full output canvas")
    import re as _re
    ver = _re.search(r'VERSION = "(v\d+-[\d.]+)"', render)
    check(bool(ver) and ver.group(1) not in ("v11-1.0", "v11-1.1"), f"render cache version ({ver.group(1) if ver else '?'}) differs from the V11/V11.1 cache versions")

def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--child":
        {"camera": child_camera, "portrait_warnings": child_portrait_warnings}[sys.argv[2]](); return
    stubbed = ensure_skia()
    if stubbed: print("NOTE: skia-python not installed here; using a stub (logic tests only, nothing is drawn).")
    test_splitter(); test_materialize(); test_caches(); test_examples_plan(); test_v11_1_dependencies_and_portrait_flash()
    for fmt in ("landscape", "portrait"):
        run_child("camera", fmt, "720"); run_child("camera", fmt, "1080")
    run_child("portrait_warnings", "portrait", "720")
    test_mux_names()
    print("\nV11 regression tests complete. They do not replace visual review or a real MP4 render.")


if __name__ == "__main__":
    main()
