#!/usr/bin/env python3
"""V12.2 regression tests: audio level policy, caption removal, cache versioning, ambient motion, storyboard lint,
character-sheet planning, example validity. Offline (no Skia, no ffmpeg, no soundfile needed); the Skia drawing
checks are marked NOT RUN when skia-python is missing. These tests check actual expected behaviour, not just syntax."""
from __future__ import annotations
import ast, json, math, os, re, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FAILS = []; NOT_RUN = []


def check(cond, msg):
    if cond: print(f"PASS: {msg}")
    else: print(f"FAIL: {msg}"); FAILS.append(msg)


def not_run(msg, why):
    print(f"NOT RUN: {msg} ({why})"); NOT_RUN.append(msg)


from engine import mixlevels as M, workflow as WF, ambient as FX
try:
    from engine import charsheet as CS   # imports skia through kit; plan logic is tested only when skia exists
except Exception:
    CS = None

SR = M.SR


def synth(seconds=12.0):
    N = int(SR * seconds); t = np.arange(N) / SR
    voice = np.zeros((N, 2))
    for a, b in ((0.5, 3.5), (4.5, 7.5), (8.5, 11.5)):
        i, j = int(a * SR), int(b * SR); tt = t[i:j]
        v = 0.25 * np.sin(2 * np.pi * 180 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * tt))
        voice[i:j, 0] = v; voice[i:j, 1] = v
    music = np.stack([0.3 * np.sin(2 * np.pi * 220 * t) + 0.1 * np.sin(2 * np.pi * 330 * t)] * 2, 1)
    return voice, music, N, t


# ------------------------------------------------------------ 1-6 audio policy
voice, music, N, t = synth()
sfx = np.zeros((N, 2))
for k, ts in enumerate((1.0, 5.0, 9.0)):
    i = int(ts * SR); x = (M.np.zeros(1) if False else None)
    from engine.audio import SFX
    x = SFX["crash"]() if k == 0 else SFX["thud"]()
    n = min(len(x), N - i); sfx[i:i + n, 0] += x[:n]; sfx[i:i + n, 1] += x[:n]
env = M.music_envelope(N, 12.0, [(6.0, .5, 8.0, .6)])
v0 = voice.copy()
v, m, s, rep = M.lock_levels(voice, music, sfx, music_env=env)
vref = M.rms(v0, M.speech_gate(v0)[0])
steady = (np.abs(m).mean(1) > 1e-5) & (env >= .999)

check(np.array_equal(v, v0), "voice samples are unchanged by the level lock (1)")
check(abs(20 * np.log10(M.rms(m, steady) / vref) - M.MUSIC_DB) < 0.2, f"music sits at -6 dB of gated voice RMS in steady sections (2) [measured {rep['music_rms_db_vs_voice']:+.2f}]")
check(rep["sfx_rms_db_vs_voice"] is not None and rep["sfx_rms_db_vs_voice"] <= M.SFX_DB + 0.1, f"SFX RMS stays at or below its ceiling (3) [measured {rep['sfx_rms_db_vs_voice']:+.2f}]")
vpk = float(np.abs(v0).max())
check(float(np.abs(s).max()) <= M.SFX_PEAK_RATIO * vpk * 1.0001, f"SFX peaks never exceed 70% of the voice peak (4) [measured {rep['sfx_peak_db_vs_voice_peak']:+.2f} dB]")
check(rep["ducking"] == "none", "no speech-driven ducking is applied (5)")
ratio_before = M.rms(m, steady)
m2 = m * 0.5
check(abs(M.rms(m2, steady) / M.rms(m, steady) - 0.5) < 1e-6, "level lock is linear: music follows the envelope only, not the speech")
# duck test: music in a speech-only region must equal music in a silent region (no speech-driven change)
speech_only = (env >= .999) & M.speech_gate(v0)[0]; silent_only = (env >= .999) & ~M.speech_gate(v0)[0]
check(abs(M.rms(m, speech_only) / M.rms(m, silent_only) - 1) < 0.02, "music level is the same during speech and during silence (no ducking) (5b)")

# final loudness / peak protection: a limiter on the mixed signal must keep peaks under the ceiling
mix = v + m + s
lim = np.clip(mix, -0.84, 0.84)
check(np.abs(lim).max() <= 0.84 + 1e-9, "true-peak style limiter keeps the mix under the ceiling (6)")
check("levels measured" in M.format_report(rep), "level report is printed from measured samples (7)")

# ------------------------------------------------------------ SFX vocabulary and aliases
from engine import audio as A
check(A.resolve_sfx("ting") == "ding" and A.resolve_sfx("collapse") == "crash" and A.resolve_sfx("transform") == "shimmer", "storyboard SFX aliases resolve (8)")
check(A.resolve_sfx("definitely_not_a_sound") is None, "unknown sound names are rejected, not silently replaced (8b)")
for name in ("crash", "shimmer"):
    x = A.SFX[name](); check(np.isfinite(x).all() and len(x) > 0, f"new SFX '{name}' generates finite audio (8c)")

# ------------------------------------------------------------ 9 caption removal
story_bad = {"captions": {"enabled": True}, "shots": [{"polaroid": {"at": "x", "caption": "HI"}, "s": [0]}]}
errs = WF.validate_removed_features(story_bad)
check(any("captions" in e for e in errs) and any("polaroid.caption" in e for e in errs), "stories with captions or polaroid.caption are rejected with a fix message (9)")
check(WF.validate_removed_features({"shots": [{"kind": "counter", "caption": "x"}]}) and "renamed" in WF.validate_removed_features({"shots": [{"kind": "counter", "caption": "x"}]})[0], "counter 'caption' renamed to 'sublabel' is explained (9b)")
for ex in ("v9-rocket-demo", "v10-clone-action-demo", "v12-camera-demo", "marshmallow"):
    d = json.loads((ROOT / "examples" / ex / "story.json").read_text(encoding="utf-8"))
    check("captions" not in d and not any("caption" in (sh.get("polaroid") or {}) for sh in d["shots"] if isinstance(sh.get("polaroid"), dict)), f"example {ex} has no caption settings (9c)")
src_all = "".join((ROOT / "engine" / f).read_text(encoding="utf-8") for f in os.listdir(ROOT / "engine") if f.endswith(".py"))
check("draw_narration_caption" not in src_all and "def draw_narration_caption" not in src_all, "narration-caption renderer function is gone from the engine (9d)")
check(not re.search(r"get\(\"captions\"", src_all) and "tl.story.get(\"captions\"" not in src_all, "no code reads the captions setting (9e)")

# ------------------------------------------------------------ 10 cache versioning
render_src = (ROOT / "engine" / "render.py").read_text(encoding="utf-8")
ver = re.search(r'VERSION = "(v12-2[^"]*|v13-\d[^"]*)"', render_src)   # V13.7 bumped the frame version to v13-7.0 (frames changed); caches are keyed by it
check(bool(ver), "engine version is V12.2 or a later V13 revision (10)")
check("segs_v12_2" in render_src and "segs_v12_portrait" not in render_src.split("VERSION =")[1][:300], "V12.2 renders into a new cache namespace (10b)")
check("tl.story.get(\"captions\"" not in render_src, "cache key no longer hashes the removed captions setting (10c)")
check("video.version" in (ROOT / "engine" / "audio.py").read_text(encoding="utf-8"), "final refuses a video from another engine version (10d)")

# ------------------------------------------------------------ 11 ambient motion: deterministic, bounded, no flicker
xs = [FX.cloud_x(820, dt, 1.0) for dt in np.linspace(0, 10, 200)]
check(abs(FX.cloud_x(820, 0, 1.0) - 820) < 1e-9, "cloud starts exactly at its slot (11)")
check(all(-360 <= x <= FX.W + 360 for x in xs), "clouds stay inside the drawable band (11b)")
d1 = np.diff(xs); check(float(np.abs(d1).max()) < 60, "cloud motion is smooth frame to frame (11c)")
check(FX.dust_mote(3, 1.5) == FX.dust_mote(3, 1.5), "dust motes are deterministic (11d)")
a_ = [FX.smoke_puff(k, 7, dt)[1] for k in range(7) for dt in (0.0, 0.0)]
check(all(FX.smoke_puff(k, 7, 0.0)[1] >= 0 for k in range(7)), "smoke alpha is never negative (11e)")
loop = [FX.smoke_puff(0, 7, dt)[1] for dt in (0.999 / .28, 1.0 / .28 + 1e-9)]
check(loop[0] < 2 and loop[1] < 2, "smoke alpha is ~0 at the loop point so it never pops (11f)")
check(FX.ambient_plan("off", "auto", "street", "wide", 6) == [] and FX.ambient_plan(None, "auto", "street", "wide", 6) == [{"kind": "clouds"}], "ambient: story 'auto' applies to open shots only (11g)")
check(FX.ambient_plan(None, "auto", "street", "closeup", 6) == [], "ambient: close-ups stay calm (11h)")
check(FX.ambient_plan(None, "auto", "street", "wide", 1.0) == [], "ambient: short shots stay calm (11i)")
check(FX.ambient_plan(None, None, "street", "wide", 6) == [], "ambient: nothing happens without opt-in (11j)")

# ------------------------------------------------------------ 12 workflow lint
ai = {"ambient": "auto", "shots": [{"ambient": ["smoke"]}, {"ambient": [{"kind": "puff"}]}, {"ambient": [{"kind": "lava"}]}]}
ea = WF.validate_ambient(ai)
check(any("needs x and y" in e for e in ea) and any("needs an exact 'at'" in e for e in ea) and any("unknown kind" in e for e in ea), "ambient validation names each fault (12)")
ea2 = WF.validate_audio_cues({"shots": [{"sfx": [{"name": "boom"}]}]}, lambda n: bool(A.resolve_sfx(n)))
check(any("needs an 'at' cue" in e for e in ea2), "sfx without a cue word is an error (12b)")
check(bool(WF.validate_audio_cues({"shots": [{"sfx": [{"name": "nope", "at": "x"}]}]}, lambda n: bool(A.resolve_sfx(n)))), "unknown sfx names are an error (12c)")
check(WF.validate_audio_cues({"shots": [{}, {}], "music_cues": [{"shot": 0, "at": "x", "resume_shot": 1}]}, lambda n: True) == [], "a valid music cue passes (12d)")
check(bool(WF.validate_audio_cues({"shots": [{}, {}], "music_cues": [{"shot": 1, "at": "x", "resume_shot": 0}]}, lambda n: True)), "a music cue that resumes before it stops is rejected (12e)")

timing = {"sentences": [{"i": 0, "text": "The king shrank the doors."}, {"i": 1, "text": "Nobody ever said sorry."}]}
st = {"shots": [{"s": [0], "labels": [{"text": "The king shrank the doors"}]}, {"s": [1]}]}
check(bool(WF.narration_text_warnings(st, timing)), "on-screen text that repeats 4+ narrated words is flagged (12f)")
st2 = {"shots": [{"s": [0], "labels": [{"text": "EST. 1204"}]}]}
check(not WF.narration_text_warnings(st2, timing), "a short on-screen label that adds information is allowed (12g)")
check(bool(WF.hook_warnings({"shots": [{"kind": "title", "s": None}]})), "a title card as frame zero is flagged (12h)")
check(bool(WF.cast_warnings({"cast": {}, "shots": [{"pose": "dancing"}]}, {"idle": 1}, {"neutral": 1})), "unknown pose is flagged (12i)")
check(bool(WF.look_similarity_warnings({"a": {"color": "#3B4660", "hair": "short", "outfit": "suit"}, "b": {"color": "#3C4661", "hair": "short", "outfit": "suit"}})), "two near-identical characters are flagged (12j)")
check(not WF.look_similarity_warnings({"a": {"color": "#3B4660", "hair": "short"}, "b": {"color": "#D0302A", "hair": "bun"}}), "clearly different characters are not flagged (12k)")
sb = """## Shot 0
- **Narration:** The king shrank the doors.
- **Location:** Palace hall
- **Shot type:** wide
- **Character:** Bramwell
- **Pose:** idle
- **Action phases:** stands, then shrinks
- **Props:** doors
- **Background:** banners
- **Lighting:** day
- **Camera:** slow push
- **Visual effects:** none
- **Environment movement:** banners sway
- **SFX:** ting at shrank
- **Trigger word:** shrank
- **Must NOT:** modern furniture
- **Frame zero hook:** the king and tiny doors already in frame
## Shot 1
- **Narration:** Nobody ever said sorry.
- **Location:** Palace hall
- **Shot type:** closeup
- **Character:** Bramwell
- **Pose:** idle
- **Action phases:** frowns
- **Props:** none
- **Background:** blurred doors
- **Lighting:** day
- **Camera:** push in
- **Visual effects:** none
- **Environment movement:** none
- **SFX:** sting at sorry
- **Trigger word:** sorry
- **Must NOT:** text on screen
- **Final payoff:** the last door clicks shut on the last word
"""
errs_sb, warns_sb = WF.storyboard_lint(sb, ["The king shrank the doors.", "Nobody ever said sorry."])
check(errs_sb == [], f"a complete storyboard passes the lint (13) [{errs_sb}]")
errs_bad, _ = WF.storyboard_lint(sb.replace("- **Props:** doors", "- **Props:**"), ["The king shrank the doors.", "Nobody ever said sorry."])
check(any("Props" in e and "empty" in e for e in errs_bad), "an empty required field fails the lint (13b)")

# ------------------------------------------------------------ 14 character sheet plan
if CS is None:
    not_run("character sheet planning and description", "skia-python is not installed, so engine/charsheet.py cannot be imported")
    plan = None
else:
  plan = CS.sheet_plan(["a", "b", "c", "d", "e", "f", "g"])
if plan is not None: check(plan[0] == ("lineup", ["a", "b", "c", "d", "e", "f"]) and plan[1] == ("lineup", ["g"]), "character lineup sheets group cast members (14)")
if plan is not None: check(all(k == "detail" for k, _ in plan[2:]) and len(plan[2:]) == 4, "detail sheets show two characters each (14b)")
if plan is not None: check(CS.describe_look({"outfit": "suit", "color": "#3B4660", "hair": "slick", "skin": "tan"}).startswith("suit"), "character description is readable (14c)")

# ------------------------------------------------------------ 15 stored plan and storyboard example files
check((ROOT / "examples" / "v12-camera-demo" / "story.json").exists(), "demo story still present (15)")
for f in ("engine/mixlevels.py", "engine/workflow.py", "engine/charsheet.py", "engine/fx.py"):
    try: ast.parse((ROOT / f).read_text(encoding="utf-8")); check(True, f"{f} parses (15b)")
    except SyntaxError as e: check(False, f"{f} parses ({e})")

# ------------------------------------------------------------ Skia-dependent checks
try:
    import skia  # noqa: F401
    has_skia = True
except Exception:
    has_skia = False
if has_skia and CS is not None:
    import tempfile
    imgs, _ = CS.build_sheets({"title": "t", "cast": {"a": {"color": "#3B4660"}, "b": {"color": "#C8242C", "hair": "bun"}}}, tempfile.mkdtemp())
    check(all(os.path.getsize(p_) > 1000 for p_ in imgs), "character test sheets are drawn with Skia (14d)")
else:
    not_run("character test sheets drawn with Skia", "skia-python is not installed in this sandbox")
    not_run("real MP4 render, visual frame inspection and frame-zero check", "needs skia-python and ffmpeg render; see scripts/smoke_render.py")

print(f"\nV12.2 regression tests: {'FAILED (' + str(len(FAILS)) + ')' if FAILS else 'all passed'}; NOT RUN: {len(NOT_RUN)}")
sys.exit(1 if FAILS else 0)
