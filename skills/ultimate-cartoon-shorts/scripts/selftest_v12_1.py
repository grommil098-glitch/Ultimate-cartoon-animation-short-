#!/usr/bin/env python3
"""V12.1 regression tests for the fixes made after the first real Skia render. Offline: no rendering needed."""
from __future__ import annotations
import json, os, re, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def check(cond, msg):
    if not cond: raise SystemExit(f"FAIL: {msg}")
    print(f"PASS: {msg}")


def main():
    from engine.timing import sentences, source_fingerprint, timing_staleness
    # 1. speech tags with lowercase / possessive / clause subjects stay attached to their quote
    cases = {
        "\u201cRun!\u201d the boy yelled, and he ran. Everyone followed.": 2,
        "\"Wait!\" Noah's mother shouted from the door. He froze.": 2,
        "\"Stop,\" she said. \"Why?\" he asked.": 2,
        "\"I quit!\" Mia Lee shouted. The room froze.": 2,
        "\"Go.\" Nobody moved. Then it ended.": 3,
        "He said \"no.\" Then left.": 2,
    }
    for text, n in cases.items(): check(len(sentences(text)) == n, f"sentence split: {text[:44]!r} -> {n}")
    check(sentences("\u201cRun!\u201d the boy yelled, and he ran.")[0].endswith("ran."), "quote + lowercase-subject tag is ONE sentence")

    # 2. moods: every Stage 2 tone resolves; unknown names warn instead of silently becoming 'mystery'
    from engine.audio import MOODS, resolve_mood
    for tone in ("emotional", "suspenseful", "funny", "bittersweet", "uplifting"):
        k, w = resolve_mood(tone); check(k in MOODS and w is None, f"mood for tone '{tone}' -> '{k}'")
    check(resolve_mood("zzz")[1] is not None and resolve_mood("zzz")[0] == "mystery", "unknown mood warns and falls back to mystery")
    for sj in (ROOT / "examples").glob("*/story.json"):
        m = json.loads(sj.read_text(encoding="utf-8")).get("mood")
        check(resolve_mood(m)[1] is None, f"{sj.parent.name}: mood '{m}' is valid")

    # 3. stale timing is detected (script edit, new voice) and a fresh one is accepted
    with tempfile.TemporaryDirectory() as td:
        P = Path(td); (P / "script.txt").write_text("One two three. Four five six.", encoding="utf-8"); (P / "voice.wav").write_bytes(b"RIFF0000voice-a")
        check(timing_staleness(str(P)) == "timing.json is missing", "missing timing.json is reported")
        (P / "timing.json").write_text(json.dumps({"sentences": [], "source": source_fingerprint("One two three. Four five six.", str(P / "voice.wav"))}))
        check(timing_staleness(str(P)) is None, "timing that matches script + voice is fresh")
        (P / "script.txt").write_text("One two three. Four five seven.", encoding="utf-8")
        check("script" in (timing_staleness(str(P)) or ""), "an edited script makes timing stale")
        (P / "script.txt").write_text("One two three. Four five six.", encoding="utf-8"); (P / "voice.wav").write_bytes(b"RIFF0000voice-b")
        check("voice" in (timing_staleness(str(P)) or ""), "a new voice file makes timing stale")
        (P / "timing.json").write_text(json.dumps({"sentences": []}))
        check("fingerprint" in (timing_staleness(str(P)) or ""), "an old timing.json without a fingerprint is flagged")

    # 4. final refuses an old video/mix; concat removes a stale video
        (P / "work").mkdir(); (P / "story.json").write_text("{}"); v = P / "work" / "video.mp4"; a = P / "work" / "mix.wav"
        v.write_bytes(b"x"); a.write_bytes(b"x"); old = time.time() - 100; os.utime(v, (old, old)); os.utime(a, (old, old))
        from engine.timing import engine_version
        (P / "work" / "video.version").write_text(engine_version())  # V12.2: the fixture carries the engine stamp
        from engine.audio import mux
        try: mux(str(P), "t"); ok = False
        except SystemExit as e: ok = "newer than" in str(e)
        check(ok, "final refuses a video older than story.json")
        v.unlink()
        try: mux(str(P), "t"); ok = False
        except SystemExit as e: ok = "missing" in str(e)
        check(ok, "final refuses when work/video.mp4 is missing")
    src = (ROOT / "engine" / "render.py").read_text(encoding="utf-8")
    check("os.remove(stale_video)" in src and "return concat(P)" in src, "a partial render deletes the old video and reports failure")

    # 5. CLI behaviour
    main_src = (ROOT / "engine" / "__main__.py").read_text(encoding="utf-8")
    check("timing_staleness(P)" in main_src and "if cmd in (\"align\", \"all\") and (cmd == \"align\" or stale)" in main_src, "`all` re-aligns when script or voice changed")
    check("sys.exit(1)" in main_src.split("cmd in (\"final\", \"all\")")[1], "`final` exits 1 when the QA check FAILs")
    check("allow_short_shots" in main_src and "MIN_SHOT_S" in main_src, "render stops on sub-0.3 s spoken shots")
    try:
        from engine.render import default_jobs
        check(default_jobs() >= 1, f"default_jobs() = {default_jobs()}")
    except (ImportError, SystemExit):
        print("NOT RUN: default_jobs() check (skia-python not installed in this sandbox)")

    # 6. fallback aligner: a short sentence can no longer snap onto the next sentence's onset
    import numpy as np
    from engine.timing import align
    try:
        import soundfile as sf
    except ImportError:
        sf = None
        print("NOT RUN: fallback aligner check (soundfile not installed in this sandbox)")
    with tempfile.TemporaryDirectory() as td:
      if sf is not None:
        sr = 16000; segs = []; pos = 0.4; parts = [np.zeros(int(.4 * sr))]
        for n in (6, 2, 7, 5):  # words per sentence; the 2-word one is the risky short sentence
            d = n / 2.6; t = np.arange(int(d * sr)) / sr; parts += [.2 * np.sin(2 * np.pi * 130 * t) * np.minimum(1, np.minimum(t, d - t) * 30), np.zeros(int(.8 * sr))]
        sf.write(os.path.join(td, "v.wav"), np.concatenate(parts).astype("float32"), sr)
        ss = ["a b c d e f.", "g h.", "i j k l m n o.", "p q r s t."]
        T = align(ss, os.path.join(td, "v.wav")); dur = [s["end"] - s["start"] for s in T["sentences"]]
        check(T["method"] == "fallback" and min(dur) > .5 and all(T["sentences"][i]["start"] < T["sentences"][i + 1]["start"] for i in range(3)),
              f"fallback timing keeps every sentence > 0.5 s and in order ({', '.join(f'{x:.2f}' for x in dur)})")

    # 7. new set, demo fixes
    try:
        from engine.sets import SETS
        check("bedroom" in SETS, "a real `bedroom` set exists")
    except ImportError:
        print("NOT RUN: `bedroom` set registration check (skia-python not installed in this sandbox)")
    demo = json.loads((ROOT / "examples" / "v12-camera-demo" / "story.json").read_text(encoding="utf-8"))
    check(demo["shots"][1]["set"] == "bedroom", "demo shot 1 (bedroom) uses the bedroom set")
    check("caption" not in demo["shots"][14]["polaroid"], "V12.2: the demo payoff polaroid has no caption (captions removed; the payoff is visual)")
    print("\nV12.1 regression tests complete. Run scripts/smoke_render.py for the real-pixels check.")


if __name__ == "__main__":
    main()
