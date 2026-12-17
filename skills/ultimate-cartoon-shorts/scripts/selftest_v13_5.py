#!/usr/bin/env python3
"""V13.5 tests: portrait-fit (full picture inside 9:16) and the portrait closeup staging. Needs ffmpeg for the mux checks."""
import os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1; print("PASS:", name)
    else: fail += 1; print("FAIL:", name)
from engine.geometry import fit_filter, is_fit, output_size
check("fit names are recognised, portrait/landscape are not fit", is_fit("portrait-fit") and is_fit("FIT") and not is_fit("portrait") and not is_fit("landscape"))
for res in (360, 720, 1080):
    f, w, h = fit_filter(res); check(f"fit {res}: output is {output_size(res, 'portrait')} (9:16, even)", (w, h) == output_size(res, "portrait") and w % 2 == 0 and h % 2 == 0 and abs(w / h - 9 / 16) < .01)
src = open(os.path.join(ROOT, "engine", "__main__.py"), encoding="utf-8").read(); au = open(os.path.join(ROOT, "engine", "audio.py"), encoding="utf-8").read(); sh = open(os.path.join(ROOT, "engine", "shots.py"), encoding="utf-8").read()
check("CLI maps --format portrait-fit to a landscape render plus RM_FIT", 'is_fit(arg("--format"))' in src and 'os.environ["RM_FIT"] = "1"' in src)
check("final mux wraps the 16:9 video with the fit filter and names it _portrait_fit", "fit_filter(vh)" in au and "_portrait_fit" in au)
check("portrait closeups are centred and shrunk", 'x = 960; d["x"] = x; cs = 1.75' in sh)
if shutil.which("ffmpeg"):
    T = tempfile.mkdtemp()
    try:
        v = os.path.join(T, "in.mp4"); o = os.path.join(T, "out.mp4"); f, w, h = fit_filter(360)
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=10:duration=1", v], capture_output=True, text=True); check("made a 640x360 test clip", r.returncode == 0)
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-filter_complex", f, "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", o], capture_output=True, text=True); check("fit filter runs in ffmpeg", r.returncode == 0)
        p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", o], capture_output=True, text=True).stdout.strip(); check("fitted video is 360x640", p == "360,640")
        # the whole source picture must be in the middle: compare the fitted centre band with the source scaled to 360 wide
        a = os.path.join(T, "a.png"); b = os.path.join(T, "b.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", o, "-frames:v", "1", "-vf", "crop=360:202:0:219", a]); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-frames:v", "1", "-vf", "scale=360:202", b])
        from PIL import Image, ImageChops
        d = ImageChops.difference(Image.open(a).convert("RGB"), Image.open(b).convert("RGB")); mean = sum(sum(px) for px in d.getdata()) / (3 * d.size[0] * d.size[1]); check(f"centre band is the whole source picture, uncropped (mean diff {mean:.1f})", mean < 12)
    finally: shutil.rmtree(T, ignore_errors=True)
else: print("SKIP: ffmpeg not installed; mux checks not run")

# ---- V13.5 part 2: backgrounds, circle removal, location check, set request, ChatGPT pack wording
import json
vocab = json.load(open(os.path.join(ROOT, "handoff", "vocab.json"), encoding="utf-8"))
check("vocab lists the new sets shopping_mall, mall and restaurant", all(x in vocab["sets"] for x in ("shopping_mall", "mall", "restaurant")))
rn = open(os.path.join(ROOT, "engine", "render.py"), encoding="utf-8").read()
check("polaroid circle removed (no red arc drawn around the hero)", "ink(18, RED)" not in rn and "addArc" not in rn)
check("polaroid picture effect kept (frozen frame card, tilt, border, flash)", "c.rotate(-4.0 * k)" in rn and "c.drawImageRect(img," in rn and "fl = max(0, 1 - (t - pol" in rn)
check("only polaroid shots get a new cache key", '"pol-noring" if' in rn)
from engine.visual import location_consistency
def loc(set_, text, **kw): return location_consistency({"shots": [dict({"kind": "wide", "s": [0], "set": set_}, **kw)]}, [text])
check("mall narration on the wrong set is an error", any("shopping_mall" in e for e in loc("street", "She walked into the shopping mall.")["errors"]))
check("restaurant narration on the wrong set is an error", any("restaurant" in e for e in loc("office", "They sat in the restaurant.")["errors"]))
check("mall narration on shopping_mall is clean", not loc("shopping_mall", "She walked into the shopping mall.")["errors"])
check("a real place on a plain void background warns", any("plain background" in w for w in loc("void", "He waited at the station for hours.")["warnings"]))
check("location_ok silences the plain-background warning", not loc("void", "He waited at the station for hours.", location_ok=True)["warnings"])
gd = open(os.path.join(ROOT, "chatgpt-pack", "STORY_JSON_GUIDE.md"), encoding="utf-8").read(); ins = open(os.path.join(ROOT, "chatgpt-pack", "CHATGPT_INSTRUCTIONS.md"), encoding="utf-8").read()
check("ChatGPT guide lists the new sets", "shopping_mall" in gd and "restaurant" in gd)
check("duration is settled in the single approval message with all four options (V13.6)", "FIRST MESSAGE - the single approval" in ins and all(x in ins for x in ("1) 30-60 s", "2) 60-90 s", "3) 90-120 s", "4) 120-150 s")))
check("ZIP rule: must really open it, must say when it cannot", "When the user uploads a ZIP" in ins and "I cannot open this ZIP" in ins and "Never claim you read a file you could not open" in ins)
check("script analysis comes before the four files and covers every visual element", ins.index("6a. S4 SCRIPT ANALYSIS") < ins.index("7. S6: create these four files") and all(w in ins for w in ("CHARACTERS", "LOCATIONS -> SETS", "PROPS AND PRODUCTS", "FURNITURE, DECOR, BUILDINGS", "CLOTHING AND ACCESSORIES")))
check("final quality control lists all 10 items (incl. no circle, duration)", "FINAL QUALITY CONTROL" in ins and "(10) the length the user approved" in ins and "no circle or ring" in ins)
check("set check command and SET request format exist", "`SET CHECK`" in ins and "## SET 1. <snake_case_name>" in ins)
try: import skia; have_skia = True
except Exception: have_skia = False
if have_skia:
    import subprocess as sp, tempfile as tf
    T3 = tf.mkdtemp(); run = lambda *a: sp.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True)
    try:
        open(os.path.join(T3, "script.txt"), "w").write("The runner climbed the temple steps at dawn.\n")
        json.dump({"title": "t", "cast": {"runner": {"name": "R"}}, "shots": [{"kind": "wide", "s": [0], "set": "temple_steps", "chars": [{"id": "runner", "x": 900}], "visual_intent": "Stone temple steps at dawn, runner climbing."}]}, open(os.path.join(T3, "story.json"), "w"))
        r = run("scripts/import_handoff.py", T3); rq = open(os.path.join(T3, "prop_request.md")).read() if os.path.exists(os.path.join(T3, "prop_request.md")) else ""
        check("unknown set is an import error that drafts a SET request", "PROP REQUEST:" in r.stdout and "## SET 1. temple_steps" in rq and "temple steps" in rq)
        check("existing set name is refused by new_sets.py", run("scripts/new_sets.py", T3, "--stub", "restaurant").returncode == 2)
        r = run("scripts/new_sets.py", T3, "--stub", "temple_steps", "--desc", "stone temple steps at dawn", "--alias", "temple"); check("set stub written", r.returncode == 0 and "@set_background" in open(os.path.join(T3, "sets_custom.py")).read())
        r = run("scripts/new_sets.py", T3); man = json.load(open(os.path.join(T3, "new_sets.json"))) if os.path.exists(os.path.join(T3, "new_sets.json")) else {}
        check("set registers, previews and writes manifest + NEW_SETS.md", r.returncode == 0 and os.path.exists(os.path.join(T3, "set_preview.png")) and man.get("sets", [{}])[0].get("name") == "temple_steps" and "temple_steps" in open(os.path.join(T3, "NEW_SETS.md")).read())
        r = run("scripts/import_handoff.py", T3); check("import accepts the custom set", "OK: story.json written" in r.stdout)
        r = run("scripts/prop_scan.py", T3); check("scan is clean once the set exists", r.returncode == 0)
    finally: shutil.rmtree(T3, ignore_errors=True)
else: print("SKIP: skia not installed; set-request flow not run")


# ---- V13.5 part 3: FREE ChatGPT plan (no subscription): wording, paste cards, staged fallback, story parts, derived storyboard
pack = os.path.join(ROOT, "chatgpt-pack"); rd = lambda n: open(os.path.join(pack, n), encoding="utf-8").read()
st_, c1, c2, ins2 = rd("00_START_HERE.md"), rd("FREE_PASTE_1_START.md"), rd("FREE_PASTE_2_GUIDE.md"), rd("CHATGPT_INSTRUCTIONS.md")
check("start text says no subscription and never tells the user to make a custom GPT", "No subscription is needed" in st_ and "make a new **Project** (or a custom GPT)" not in st_ and "(or a custom GPT)" not in st_)
check("free route needs no uploads; project route needs at most 1 upload (free projects hold 5 files)", "uses NO uploads" in st_ and "upload only `STORY_JSON_GUIDE.md`" in st_)
check("free-plan limits are named (uploads, data analysis) and the paste route is the main route", "only a few per day" in st_ and "FREE_PASTE_1_START.md" in st_ and "FREE_PASTE_2_GUIDE.md" in st_)
check("free mode never assumes a capability and never pretends", "Never assume a capability" in ins2 and "Never say a file was read, created, checked or changed unless it really was" in ins2)
check("fallbacks for no file creation, no file reading, no web search", "FILE: <exact file name>" in ins2 and "Cannot read a file or ZIP: ask the user to paste" in ins2 and "No live search was available" in ins2)
check("staged workflow S3..S6 (V13.6 low-request: one approval, no per-stage status lines)", all(f"S{i}" in ins2 for i in range(3, 7)) and "LOW-REQUEST MODE" in ins2 and "Never repeat a finished stage" in ins2)
check("progress note, PROGRESS and RESUME commands, no repeated analysis", "PROGRESS NOTE (copy this whole block" in ins2 and "RESUME:" in ins2 and "Do NOT redo finished stages or the analysis" in ins2)
check("limit or full chat: free way on (wait, or a NEW chat + paste + progress note + RESUME)", "open a NEW chat (free users can start one at once)" in ins2 and "type RESUME" in ins2)
check("story.json can be sent in parts, storyboard.md may be skipped", "story_part1.json" in ins2 and "story_part2.json" in ins2 and "storyboard.md skipped: Claude derives it from story.json" in ins2)
check("free paste card 1 = instructions + free mode + research rules, no upload needed", "FREE CHATGPT MODE" in c1 and "RESEARCH_RULES" in c1 and "Ready. Paste the idea card you chose." in c1 and len(c1) < 22000)
check("free paste card 2 = full guide with valid names + a 2-shot format sample, small enough to paste", "shopping_mall" in c2 and "FORMAT SAMPLE" in c2 and '"shots":[' in c2 and len(c2) < 16000)
check("ChatGPT asks for card 2 instead of guessing names", "FREE_PASTE_2_GUIDE.md so I have the exact valid names" in ins2)
check("the original five-file workflow is still there", all(x in ins2 for x in ("sources.md", "asset_check.md", "storyboard.md", "story.json", "script.txt", "SCRIPT ANALYSIS", "FINAL QUALITY CONTROL", "APPROVE")))
import subprocess as sp2, tempfile as tf2, glob as gl
EX = os.path.join(ROOT, "examples", "v13-ancient-civilizations-grid")
def fresh(parts=False):
    T = tf2.mkdtemp(); shutil.copy(os.path.join(EX, "script.txt"), T); d = json.load(open(os.path.join(EX, "story.json"), encoding="utf-8")); sh = d["shots"]
    if parts:
        a_ = dict(d); a_["shots"] = sh[:4]; json.dump(a_, open(os.path.join(T, "story_part1.json"), "w")); json.dump({"shots": sh[4:8]}, open(os.path.join(T, "story_part2.json"), "w")); json.dump(sh[8:], open(os.path.join(T, "story_part3.json"), "w"))
    else: json.dump(d, open(os.path.join(T, "story.json"), "w"))
    return T, len(sh)
imp = lambda T, *x: sp2.run([sys.executable, "scripts/import_handoff.py", T, *x], cwd=ROOT, capture_output=True, text=True)
T4, n4 = fresh(parts=True)
try:
    r = imp(T4); sj = os.path.join(T4, "story.json")
    check("story_part1..3.json are joined into one story.json and pass the import check", r.returncode == 0 and f"joined 3 story parts (4 + 4 + {n4 - 8} shots) into {n4} shots" in r.stdout and os.path.exists(sj) and len(json.load(open(sj))["shots"]) == n4)
    check("a missing storyboard.md is derived from story.json (free-plan fallback), not an error", os.path.exists(os.path.join(T4, "storyboard.md")) and "derived from story.json" in r.stdout)
finally: shutil.rmtree(T4, ignore_errors=True)
T5, _ = fresh(parts=True)
try:
    r = imp(T5, "--check"); check("--check on parts writes nothing (no story.json, no storyboard.md, no merged file)", r.returncode == 0 and not any(os.path.exists(os.path.join(T5, n)) for n in ("story.json", "storyboard.md", "story_from_chatgpt.json", "handoff_report.md")))
    open(os.path.join(T5, "story_part2.json"), "w").write("this is not json"); r = imp(T5); check("a broken part is refused with a clear message", r.returncode == 2 and "story_part2.json" in r.stdout and "not valid JSON" in r.stdout)
finally: shutil.rmtree(T5, ignore_errors=True)
T6, _ = fresh(parts=True)
try:
    os.remove(os.path.join(T6, "story_part2.json")); r = imp(T6); check("a missing middle part is caught by the sentence-coverage check", r.returncode == 1 and "starts at sentence 8 but the previous shot ended at 3" in r.stdout)
finally: shutil.rmtree(T6, ignore_errors=True)

print(f"\nV13.5 tests: {ok} PASS, {fail} FAIL"); sys.exit(1 if fail else 0)
