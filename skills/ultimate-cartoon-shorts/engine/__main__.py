"""ReachMora 2D long-form engine CLI.  python3 -m engine <command> <project_dir> [options]

  sentences <P> [--minutes M]   number the sentences of P/script.txt (use these indices in story.json)
  join      <P> a.mp3 b.mp3 ..  join voiceover parts into P/voice.wav (0.45 s pauses)
  align     <P>                 voice.* + script.txt -> P/timing.json (word-level timing)
  plan      <P>                 check story.json against the timing; print the shot table
  stills    <P> [--shots 0,5,9] [--fracs .3,.7]   contact sheets in P/work/sheet_*.jpg
  render    <P> [--jobs N] [--shots ...] [--res 720] [--format landscape|portrait|portrait-fit]
            render shot segments (resumable), including cue-driven character actions. Portrait is 9:16 (1080x1920 default; 720x1280 draft).
            Landscape remains 1920x1080 default or 1280x720 draft.
            portrait-fit (V13.5): renders the full 16:9 picture and, at `final`, places it WHOLE inside a 9:16 frame with a blurred
            background. Nothing is cropped (portrait crops the scene to its centre ~1/3). Pass the same --format to `final`.
  audio     <P> [--mood M] [--music-db -6] [--sfx-db -6]   (V12.3: defaults follow the policy in engine/mixlevels.py)
                                music + SFX + mix + loudness -> P/work/mix.wav
  final     <P> [--title T]     mux -> P/out/<title>[_portrait][_720p].mp4 (named after the rendered video)
  qa        <P | video.mp4>     check the FINISHED mp4: streams, fps, A/V length, loudness, black/frozen spans;
                                writes out/<name>_qa.json and out/<name>_qa_sheet.jpg (also runs after 'final')
  all       <P> [--res 720] [--format landscape|portrait|portrait-fit]
                                align (if needed), plan, render, audio, final
  characters <P>                V12.2 character test sheet -> P/work/characters_N.jpg (lineup + detail). Look at it before use.
"""
import json, os, sys, time

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); __package__ = "engine"


def arg(name, default=None):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 >= len(sys.argv) or sys.argv[i + 1].startswith("--"): raise SystemExit(f"{name} needs a value, e.g. {name} 720")
        return sys.argv[i + 1]
    return default


MIN_SHOT_S = 0.30  # a spoken shot shorter than this is almost always a timing/alignment fault


def short_shots(tl):
    return [(s["k"], (s["f1"] - s["f0"]) / 30.0) for s in tl.shots if s["sents"] and (s["f1"] - s["f0"]) / 30.0 < MIN_SHOT_S]


def ints(s): return [int(x) for x in s.split(",")] if s else None


def main():
    if len(sys.argv) < 3: print(__doc__); return
    cmd, P = sys.argv[1], os.path.abspath(sys.argv[2])
    # These commands import the Skia-based renderer. Fail before loading it so a
    # missing native Skia package produces setup instructions, not a traceback.
    if cmd in ("align", "plan", "stills", "render", "all", "characters"):
        from .dependencies import require_render_dependencies
        require_render_dependencies()
    if arg("--res"): os.environ["RM_RES"] = arg("--res")  # must be set before kit import (workers inherit it)
    if arg("--format"):
        from .geometry import is_fit
        if is_fit(arg("--format")): os.environ["RM_FORMAT"] = "landscape"; os.environ["RM_FIT"] = "1"   # V13.5: full picture, letterboxed into 9:16 at the final mux
        else: os.environ["RM_FORMAT"] = arg("--format").lower()
    from .timing import sentences, align
    if cmd == "qa":  # needs only ffmpeg/ffprobe, never Skia
        from .qa import run_qa, resolve_target
        rep_ = run_qa(resolve_target(P)); sys.exit(1 if rep_["status"] == "FAIL" else 0)
    if cmd == "join":  # join numbered voice parts into P/voice.wav with 0.45 s pauses
        import subprocess
        parts = sys.argv[3:]; lst = os.path.join(P, "parts.txt"); gap = os.path.join(P, "gap.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.45", gap], check=True)
        norm_ = []
        for i, p in enumerate(parts):
            q = os.path.join(P, f"part{i:02d}.wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-ac", "1", "-ar", "48000", q], check=True); norm_.append(q)
        with open(lst, "w") as fh:
            for i, q in enumerate(norm_): fh.write(("" if i == 0 else f"file '{gap}'\n") + f"file '{q}'\n")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, os.path.join(P, "voice.wav")], check=True)
        for q in norm_ + [gap, lst]: os.remove(q)
        print("joined", len(parts), "parts ->", os.path.join(P, "voice.wav")); return
    if cmd == "characters":  # V12.2: needs only story.json and Skia, no voice or timing
        from .dependencies import require_render_dependencies
        require_render_dependencies()
        from .charsheet import build_sheets
        story_ = json.load(open(os.path.join(P, "story.json"), encoding="utf-8"))
        paths_, warns_ = build_sheets(story_, os.path.join(P, "work"))
        print("\n".join(paths_)); [print("WARNING:", w) for w in warns_]; return
    if cmd == "sentences":
        ss = sentences(open(os.path.join(P, "script.txt"), encoding="utf-8").read()); nw = sum(len(s.split()) for s in ss)
        for i, s in enumerate(ss): print(f"{i:3d}  {s}")
        print(f"\n{len(ss)} sentences, {nw} words, about {nw / 150:.1f} min at 150 wpm ({nw / 140:.1f}-{nw / 160:.1f} min)"); return
    stale = None
    if cmd == "all":
        from .timing import timing_staleness
        stale = timing_staleness(P)
        if stale: print(f"re-aligning: {stale}")
    if cmd in ("align", "all") and (cmd == "align" or stale):
        from .render import voice_path
        from .timing import source_fingerprint
        script_text = open(os.path.join(P, "script.txt"), encoding="utf-8").read()
        ss = sentences(script_text); t = time.time()
        T = align(ss, voice_path(P)); T["source"] = source_fingerprint(script_text, voice_path(P)); json.dump(T, open(os.path.join(P, "timing.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"aligned {len(T['sentences'])} sentences, {T['duration']:.1f} s of voice, method={T['method']} matched={T['matched']:.0%} ({time.time() - t:.0f}s)")
        if T["method"] == "fallback": print("WARNING: no speech model; timing is estimated from pauses. Check the plan carefully.")
        bad = [s for s in T["sentences"] if s["end"] - s["start"] < .25]
        if bad: print("very short sentences (check):", [s["i"] for s in bad])
        if cmd == "align": return
    if cmd in ("plan", "render") and os.path.exists(os.path.join(P, "timing.json")):
        from .timing import timing_staleness
        why = timing_staleness(P)
        if why and "no source fingerprint" not in why: raise SystemExit(f"STOP: {why}. Run: python3 -m engine align {P}")
        if why: print(f"WARNING: {why}. Run align once to add it.")
    if cmd in ("plan", "all"):
        from .render import load_project, whip_flags
        story, tl, cast = load_project(P); wh = whip_flags(tl)
        for s, w in zip(tl.shots, wh):
            sp = s["spec"]; rng_ = f"{s['sents'][0]}-{s['sents'][-1]}" if s["sents"] else "silent"
            print(f"#{s['k']:3d} {sp.get('kind', 'wide'):9s} {sp.get('set', ''):16s} {s['t0']:7.2f}-{s['t1']:7.2f} ({s['t1'] - s['t0']:4.1f}s) sents {rng_:9s}{' whip' if w else ''}")
            if sp.get("visual_intent"):
                print(f"      VISUAL: {sp['visual_intent']}")
            actor_specs = list(sp.get("chars", []))
            if sp.get("who") and sp.get("actions"):
                actor_specs.append({"id": sp.get("who"), "actions": sp.get("actions", [])})
            for actor_spec in actor_specs:
                actions = actor_spec.get("actions", [])
                if actions:
                    summary = ", ".join(f"{a.get('type')} @ {a.get('at')} ({a.get('duration', .9)}s)" for a in actions)
                    print(f"      ACTIONS [{actor_spec.get('id', '?')}]: {summary}")
        print(f"\n{len(tl.shots)} shots, {tl.duration / 60:.2f} min, {tl.total_frames} frames")
        for w in tl.warn: print("WARNING:", w)
        from .audio import resolve_mood
        _, mood_warn = resolve_mood(story.get("mood"))
        if mood_warn: print("WARNING:", mood_warn)
        for k_, d_ in short_shots(tl): print(f"WARNING: shot {k_} lasts only {d_:.2f}s; check the alignment (plan/render stop below {MIN_SHOT_S:.2f}s unless story.json has \"allow_short_shots\": true)")
        # build every shot once so cue warnings and bad params surface before rendering
        from .render import setup, _G
        from .shots import build
        setup(P); n0 = len(tl.warn)
        for s in _G["tl"].shots: build(s, _G["tl"], _G["cast"], _G["env"])
        for w in _G["tl"].warn[n0:]: print("WARNING:", w)
        from .workflow import gate_report
        import json as _j
        gate_report(P, _G["story"], tl, [x.get("text", "") for x in _j.load(open(os.path.join(P, "timing.json"), encoding="utf-8"))["sentences"]], stop=False)
        if cmd == "plan": return
    if cmd == "stills":
        from .render import stills
        fr = [float(x) for x in arg("--fracs", ".5").split(",")]; stills(P, ints(arg("--shots")), fr); return
    if cmd in ("render", "all"):
        from .render import render_all, load_project
        story_, tl_, _ = load_project(P)
        from .workflow import gate_report
        import json as _j
        gate_report(P, story_, tl_, [x.get("text", "") for x in _j.load(open(os.path.join(P, "timing.json"), encoding="utf-8"))["sentences"]], stop=True)
        bad_ = short_shots(tl_)
        if bad_ and not story_.get("allow_short_shots"):
            raise SystemExit("STOP: " + ", ".join(f"shot {k} is {d:.2f}s" for k, d in bad_) + f" (under {MIN_SHOT_S:.2f}s). This is nearly always a timing fault; "
                             "re-check the voice/script and run align again, or set \"allow_short_shots\": true in story.json if it is intended.")
        j = arg("--jobs"); done_ = render_all(P, int(j) if j else None, ints(arg("--shots")))
        if cmd == "render": return
        if not done_: raise SystemExit("STOP: the video was not assembled (some shots are missing), so audio/final were skipped.")
    if cmd in ("audio", "all"):
        from .audio import build, loudness
        from .mixlevels import MUSIC_DB, SFX_DB   # V12.3: was hard-coded -17 / -9 (V12.1 values), which overrode the -6 dB policy
        raw = build(P, arg("--mood"), float(arg("--music-db", MUSIC_DB)), float(arg("--sfx-db", SFX_DB)))
        loudness(raw, os.path.join(P, "work", "mix.wav"))
        if cmd == "audio": return
    if cmd in ("final", "all"):
        from .audio import mux
        story = json.load(open(os.path.join(P, "story.json"), encoding="utf-8"))
        out = mux(P, arg("--title", story.get("title", "final")))
        from .qa import run_qa
        try: rep_ = run_qa(out)
        except Exception as exc: print(f"QA could not run ({exc}). Inspect the file manually."); return
        if rep_["status"] == "FAIL": sys.exit(1)  # V12.1: a failed check is no longer reported as success
        return
    if cmd not in ("all",): print(__doc__)


if __name__ == "__main__":
    main()
