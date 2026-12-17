#!/usr/bin/env python3
"""V13.4 tests: preflight, output geometry, repaired examples, pack sync. Pure Python (numpy only); no Skia, voice or ffmpeg.
Nothing here renders a frame: it proves the story checks and the pack are consistent with the engine source, not that pictures look right."""
from __future__ import annotations
import ast, copy, glob, json, os, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
OK = FAIL = 0
def check(cond, msg):
    global OK, FAIL
    print(("PASS: " if cond else "FAIL: ") + msg); OK += cond; FAIL += (not cond)

from engine import preflight as PF, geometry as GEO, workflow as WF
from engine.timing import sentences
V = json.load(open(ROOT / "handoff" / "vocab.json", encoding="utf-8"))

# ---------------------------------------------------------------- geometry
check(GEO.output_size(720, "portrait") == (720, 1280) and GEO.output_size(1080, "portrait") == (1080, 1920), "portrait 720/1080 sizes unchanged")
check(GEO.output_size(720) == (1280, 720) and GEO.output_size(1080) == (1920, 1080), "landscape 720/1080 sizes unchanged (cached segments stay valid)")
check(GEO.output_size(360) == (640, 360), "landscape --res 360 is really 640x360 now (V13.3 rendered 1920x1080)")
check(all(w % 2 == 0 and h % 2 == 0 for r in (144, 360, 480, 540, 900) for f in ("landscape", "portrait") for w, h in [GEO.output_size(r, f)]), "every size is even (yuv420p needs it)")
for bad in (50, 5000):
    try: GEO.output_size(bad); check(False, f"res {bad} rejected")
    except ValueError: check(True, f"res {bad} rejected")
check("output_size(RES, RM_FORMAT)" in (ROOT / "engine" / "kit.py").read_text(encoding="utf-8"), "kit.py takes its frame size from geometry.output_size")

# ---------------------------------------------------------------- preflight on crafted stories
SENTS = ["Mia opened the old box.", "A tiny rocket flew out and everyone gasped.", "She laughed and closed it again, forever."]
def story(**over):
    s = dict(title="T", cast={"mia": dict(outfit="hoodie", color="#B8462A"), "bo": dict(outfit="sweater", color="#2A6BB8", hair="bun")}, shots=[
        dict(kind="wide", s=[0], set="home", chars=[dict(id="mia", x=960, emotion="calm", pose="idle", beats=[dict(at="opened", pose="point", emotion="excited")])], visual_intent="Living room: Mia opens an old box on the table, nobody else, no street."),
        dict(kind="wide", s=[1], set="home", chars=[dict(id="mia", x=800, emotion="shocked", pose="idle")], props=[dict(icon="rocket", x=1200, y=600, s=.7, motion="fly", at="flew")], required_props=["rocket"], visual_intent="Living room: a tiny rocket flies out of the box past Mia, no street."),
        dict(kind="closeup", s=[2], set="home", who="mia", emotion="happy", pose="idle", polaroid=dict(at="forever", who="mia"), visual_intent="Close-up of Mia laughing in the living room, no street.")])
    s.update(over); return s
def run(s, sb=None): return PF.run(s, SENTS, V, sb)
e, w = run(story()); check(not e, f"a clean story has no preflight errors {e}")
s = story(); s["shots"][2].pop("who"); e, _ = run(s); check(any("closeup needs" in m for m in e), "closeup without who is an error")
s = story(); s["shots"][0]["who"] = "mia"; s["shots"][0].pop("chars"); e, _ = run(s); check(any("\"who\" is ignored" in m for m in e), "wide with only who (empty room) is an error")
s = story(); s["shots"][1]["props"] = []; e, _ = run(s); check(any("required_props lists 'rocket'" in m for m in e), "required_props that is not drawn is an error")
s = story(); s["shots"][1]["props"][0]["icon"] = "rocketship"; e, _ = run(s); check(not any("required_props" in m for m in e), "an alias of a required prop counts as drawn")
s = story(); s["shots"][0]["chars"][0]["actions"] = [dict(type="run", at="zebra", duration=1, to_x=900)]; e, _ = run(s); check(any("zebra" in m for m in e), "an action cue that is not narrated is an error (engine validator reused)")
s = story(); s["shots"][0]["cam"] = dict(drift=99); e, _ = run(s); check(any("drift" in m for m in e), "bad camera key is an error (engine validator reused)")
s = story(); s["shots"][0]["sfx"] = [dict(name="kaboom", at="opened")]; e, _ = run(s); check(any("kaboom" in m for m in e), "unknown sound is an error")
s = story(); s["shots"][0]["ambient"] = ["smoke"]; e, _ = run(s); check(any("smoke" in m for m in e), "smoke without x/y is an error")
s = story(captions=True); e, _ = run(s); check(any("caption" in m.lower() for m in e), "removed 'captions' is an error")
s = story(); s["shots"][1]["props"][0]["at"] = "and"; e, w = run(s); check(not e, "filler cue is only a warning")
s = story(); s["shots"][1]["props"][0]["at"] = "everyone"; _, w = run(s); check(not any("occurs" in m for m in w), "a once-spoken cue gives no duplicate warning")
S2 = ["The box was old and the box was heavy."]
s2 = dict(title="T", cast=story()["cast"], shots=[dict(kind="wide", s=[0], set="home", chars=[dict(id="mia", x=960, beats=[dict(at="box", pose="idle", emotion="calm")])], visual_intent="x" * 40)])
_, w = PF.run(s2, S2, V); check(any("occurs 2 times" in m for m in w), "a cue spoken twice in a shot warns (engine fires on the first)")
s = story(); s["shots"][2]["polaroid"]["at"] = "closed"; S4 = SENTS[:2] + ["She laughed and closed it again, then walked quietly all the way home, forever."]
_, w = PF.run(s, S4, V); check(any("last sentence" in m for m in w), "a payoff cued far from the last word warns")
s["shots"][2]["polaroid"]["at"] = "forever"; _, w = PF.run(s, S4, V); check(not any("last sentence" in m for m in w), "a payoff cued on the last word does not warn")
s = story(); s["shots"][2].pop("polaroid"); _, w = run(s); check(any("no cued action" in m for m in w) and any("audio treatment" in m for m in w), "final shot with no cue and no twist sound warns")
s = story(); s["shots"][2].pop("polaroid"); s["shots"][2]["sfx"] = [dict(name="ting", at="forever")]; _, w = run(s); check(not any("audio treatment" in m for m in w), "an aliased twist sound (ting) counts")
s = story(); s["shots"][1]["chars"][0]["x"] = 1500; _, w = run(s); check(any("outside the 9:16 crop" in m for m in w), "a character outside the portrait crop warns")
s["shots"][1]["portrait"] = dict(chars=[dict(id="mia", x=900, emotion="shocked", pose="idle")]); _, w = run(s); check(not any("outside the 9:16 crop" in m for m in w), "the shot's own portrait override is honoured (V13.3 warned anyway)")
long_s = story(); S3 = SENTS[:2] + ["She laughed and closed it again forever and then she sat down and told every single person in the whole town about the old box in her hands."]
_, w = PF.run(long_s, S3, V); check(any("on one picture" in m for m in w), "a 30-word shot warns about pacing")
# storyboard
sb = "# t\n\n" + "\n".join(f"## Shot {i}\n" + "\n".join(f"- **{k}:** x" for k in ("Narration", "Location", "Shot type", "Character", "Pose", "Action phases", "Props", "Background", "Lighting", "Camera", "Visual effects", "Environment movement", "SFX", "Trigger word", "Must NOT")) + ("\n- **Frame zero hook:** x" if i == 0 else "") + ("\n- **Final payoff:** x" if i == 2 else "") + "\n" for i in range(2))
e, _ = run(story(), sb); check(any("3 shots" in m and "2 shot blocks" in m for m in e), "storyboard with fewer blocks than shots is an error")
e, w = run(story(), "| a | b |\n|---|---|\n"); check(not e and any("older table format" in m for m in w), "an older table storyboard only warns (same rule as the render gate)")

# ---------------------------------------------------------------- engine sources the preflight mirrors
audio_src = (ROOT / "engine" / "audio.py").read_text(encoding="utf-8")
m = re.search(r"^SFX_ALIASES = dict\((.*?)\)\n", audio_src, re.S | re.M); eng = dict(re.findall(r'(\w+)="(\w+)"', m.group(1)))
check(all(eng.get(k) == v for k, v in PF.SFX_ALIAS.items() if k in eng) and set(PF.SFX_ALIAS) <= set(eng) | {"sting_twist"}, "preflight's sound aliases agree with engine/audio.py")
wf_src = (ROOT / "engine" / "workflow.py").read_text(encoding="utf-8")
check(set(re.search(r"_TWIST_SOUNDS = \{(.*?)\}", wf_src).group(1).replace('"', "").replace(" ", "").split(",")) == PF.TWIST_SOUNDS, "preflight's twist sounds agree with workflow.py")
shots_src = (ROOT / "engine" / "shots.py").read_text(encoding="utf-8"); props_src = (ROOT / "engine" / "props.py").read_text(encoding="utf-8")
check(all(f'"{mo}"' in shots_src or f'"{mo}"' in props_src or mo in props_src for mo in V["motions"]) and {"sway", "float"} <= set(V["motions"]), "vocab prop motions (incl. sway, float) exist in the engine")
check(set(re.findall(r"^\s*(\w+)=(?:Wide|Walk|Closeup)", shots_src, re.M)) <= set(V["kinds"]) and "polaroid" not in V["kinds"], "'polaroid' is not a shot kind in the engine vocabulary")

# ---------------------------------------------------------------- every shipped example passes the real hand-off check
def handoff(d):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "import_handoff.py"), str(d), "--check"], capture_output=True, text=True)
    return r.returncode, r.stdout
exs = sorted(p for p in (ROOT / "examples").glob("*/") if (p / "story.json").exists())
check(len(exs) >= 25, f"{len(exs)} example projects present (21 categories + V12.3 demos + rocket)")
bad = []
for d in exs:
    rc, out = handoff(d)
    if rc != 0: bad.append(d.name)
check(not bad, f"every example passes import_handoff --check with 0 errors {bad}")
check(all(json.loads((d / "story.json").read_text(encoding="utf-8")).get("mood", "mystery") in set(V["moods"]) | set(V["mood_aliases"]) for d in exs), "every example uses a mood the audio engine knows")
check(not any('"kind": "polaroid"' in (d / "story.json").read_text(encoding="utf-8") for d in exs), "no example uses polaroid as a shot kind")
sb_bad = []
for d in exs:
    if not (d / "storyboard.md").exists(): continue
    e, _ = WF.storyboard_lint((d / "storyboard.md").read_text(encoding="utf-8"), sentences((d / "script.txt").read_text(encoding="utf-8")))
    if e and "no '## Shot N' blocks" not in e[0]: sb_bad.append(d.name)
check(not sb_bad, f"every example storyboard passes the render-gate lint {sb_bad}")
for name in ("example", "example_actions"):
    rc, _ = handoff(ROOT / "chatgpt-pack" / name); check(rc == 0, f"chatgpt-pack/{name} passes the hand-off check")
# the old failure mode is caught
with tempfile.TemporaryDirectory() as t:
    d = Path(t); (d / "script.txt").write_text("Mia opened the box.\nIt glowed.\n", encoding="utf-8")
    st = dict(title="T", cast={"mia": {}}, shots=[dict(kind="wide", s=[0], set="home", who="mia", visual_intent="Living room with Mia opening a box, no street."), dict(kind="polaroid", s=[1], set="home", visual_intent="Polaroid of the living room with the glowing box, no street.")])
    (d / "story.json").write_text(json.dumps(st), encoding="utf-8"); rc, out = handoff(d)
    check(rc == 1 and "NOT a shot kind" in out, "a V13.3-style story (polaroid kind, who on a wide) is rejected with the fix explained")

# ---------------------------------------------------------------- storyboard generator + pack sync
with tempfile.TemporaryDirectory() as t:
    for n in ("script.txt", "story.json"): (Path(t) / n).write_text((ROOT / "examples" / "v13-animal-rooster" / n).read_text(encoding="utf-8"), encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "make_storyboard.py"), t], capture_output=True, text=True)
    e, _ = WF.storyboard_lint((Path(t) / "storyboard.md").read_text(encoding="utf-8"), sentences((Path(t) / "script.txt").read_text(encoding="utf-8")))
    check(r.returncode == 0 and not e, "make_storyboard.py writes a storyboard that passes the render-gate lint")
guide = (ROOT / "chatgpt-pack" / "STORY_JSON_GUIDE.md").read_text(encoding="utf-8")
check(all(x in guide for k in ("sets", "icons", "poses", "emotions", "motions", "action_types") for x in V[k]), "the pack guide lists every set, prop, pose, emotion, motion and action in vocab.json")
check(all(k in guide for k in ("kicks", "bg_blur", "rack_at", "required_props", "polaroid", "ambient", "FRAME ZERO", "FIRST time")), "the pack guide carries the V12.3 camera, cue, hook and payoff rules")
with tempfile.TemporaryDirectory() as t:
    before = {f: (ROOT / "chatgpt-pack" / f).read_bytes() for f in os.listdir(ROOT / "chatgpt-pack") if (ROOT / "chatgpt-pack" / f).is_file()}
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_pack.py")], capture_output=True, check=True)
    after = {f: (ROOT / "chatgpt-pack" / f).read_bytes() for f in before}
    check(before == after, "chatgpt-pack/ is exactly what build_pack.py generates from vocab.json")
print(f"\nV13.4 preflight tests: {OK} PASS, {FAIL} FAIL"); sys.exit(1 if FAIL else 0)
