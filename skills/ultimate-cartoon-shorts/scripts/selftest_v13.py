#!/usr/bin/env python3
"""V13 foundation tests: unified category and storytelling-mode catalogue.

Offline (pure Python). Does NOT prove a render works: everything that draws pixels is marked
NOT RUN here, per the V13 honesty rules.
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

FAILS = []
PASS_COUNT = 0


def check(ok, msg):
    global PASS_COUNT
    print(("PASS: " if ok else "FAIL: ") + msg)
    if ok:
        PASS_COUNT += 1
    else:
        FAILS.append(msg)


from engine import categories as CAT

# --- categories: presence, uniqueness, structure ---
cats = CAT.categories()
check(len(cats) == 21, f"exactly 21 categories (got {len(cats)})")
ids = [c["id"] for c in cats]
check(len(set(ids)) == 21, "category ids are unique")
names = [c["name"] for c in cats]
check(len(set(names)) == 21, "category names are unique")
for c in cats:
    check(c["structure"] is not None and len(c["structure"]) >= 3, f"{c['id']}: structure has >=3 phases")
    check(len(c["modes"]) >= 1, f"{c['id']}: at least one suitable mode")
    check(isinstance(c["factual"], bool), f"{c['id']}: factual flag is boolean")
    check(c["id"] in CAT._CAT, f"{c['id']}: resolvable by id")

# --- What-If preserved ---
what_if = CAT.get("what-if")
check(what_if is not None, "What-If category exists (preserved)")
check(what_if is not None and what_if["modes"] == ["what-if-scenario", "emotional-moral-story"],
      "What-If keeps its two original modes (What-If Scenario, Emotional Moral Story)")
check(what_if is not None and what_if["structure"] == ["Unusual Rule", "Consequences", "Escalation", "Twist", "Payoff"],
      "What-If keeps its original story structure (Unusual Rule -> Payoff)")
check(what_if is not None and what_if.get("moral_structure") == ["Flaw or Dilemma", "Choices", "Consequences", "Earned Lesson"],
      "What-If keeps the moral structure (Flaw -> Earned Lesson)")

# --- modes ---
modes = CAT.modes()
check(len(modes) == 12, f"exactly 12 storytelling modes (got {len(modes)})")
mode_ids = [m["id"] for m in modes]
check(len(set(mode_ids)) == 12, "mode ids are unique")
known_mode_ids = {m["id"] for m in modes}
for c in cats:
    for m in c["modes"]:
        check(m in known_mode_ids, f"{c['id']}: mode '{m}' exists")

# --- What-If preserved: no other category uses what-if modes ---
for c in cats:
    if c["id"] != "what-if":
        check("what-if-scenario" not in c["modes"] and "emotional-moral-story" not in c["modes"],
              f"{c['id']}: What-If modes do not leak into other categories")

# --- every mode used by at least one category ---
used = {m for c in cats for m in c["modes"]}
for m in mode_ids:
    check(m in used, f"mode '{m}' is used by at least one category")

# --- pair validation ---
for c in cats:
    for m in c["modes"]:
        check(CAT.validate_pair(c["id"], m) is None, f"{c['id']} x {m}: valid pair accepted")
    bad = [m for m in mode_ids if m not in c["modes"]]
    if bad:
        msg = CAT.validate_pair(c["id"], bad[0])
        check(msg is not None and "not suitable" in msg, f"{c['id']} x {bad[0]}: invalid pair rejected with message")
check(CAT.validate_pair("not-a-category", "mini-documentary") is not None, "unknown category rejected")
check(CAT.validate_pair("what-if", "not-a-mode") is not None, "unknown mode rejected")

# --- factual vs non-factual ---
for c in cats:
    if c["factual"]:
        check("emotional-moral-story" not in c["modes"], f"{c['id']}: factual category carries no moral mode")
for c in cats:
    if not c["factual"]:
        check(c["id"] == "what-if", f"non-factual category is only the What-If category (got {c['id']})")

# --- idea validation (the 10 required fields) ---
from engine.categories import IDEA_FIELDS, FACT_STATUS_VALUES
valid_idea = {
    "title": "The Torch That Travelled",
    "hook": "How does a village stay warm when winter comes early?",
    "subject": "The torch relay",
    "concept": "A relay of light that carries a warning from the coast.",
    "visuals": "A torch moving down a chain of villages, then a tiny flame in the next.",
    "reveal": "The torch was a warning system, not just a fire.",
    "duration": "60s",
    "category": "ancient-civilizations",
    "mode": "mini-documentary",
    "fact_status": "Fiction",
}
errs, warns = CAT.validate_idea(valid_idea)
check(errs == [], f"valid idea passes (errs: {errs})")
for f in IDEA_FIELDS:
    broken = dict(valid_idea)
    broken[f] = ""
    errs, _ = CAT.validate_idea(broken)
    check(any(f in e for e in errs), f"idea missing '{f}' is caught")

# --- What-If modes are the only ones available for the What-If category ---
what_if_modes = CAT.suitable_modes("what-if")
check(what_if_modes == ["what-if-scenario", "emotional-moral-story"], "suitable_modes(what-if) preserves the two original modes")

# --- categories sorted / named in docs ---
check(CAT.get("space-discoveries") is not None, "space-discoveries category present")
check(CAT.get("mysteries-archaeological") is not None, "mysteries-archaeological category present")
check(CAT.get("what-if") is not None, "what-if category present")


# -----------------------------------------------------------------------------------------
# Phase 3 — research and duration
# -----------------------------------------------------------------------------------------
from engine import research as R, duration as D

# sources: structure validation
good_src = R.make_source("src1", "Example Source", "https://example.com/report", "2026-12-13",
                         publisher="Example Publisher", published_at="2026-01-02",
                         supports=["claim1"], uncertainties=["claims about X are disputed"])
bad_src = R.make_source("src2", "", "not-a-url", "")
errs, known = R.validate_sources([good_src, bad_src])
check(any("src2" in e for e in errs), "bad source (empty title/date, bad url) is caught")
check(all("src1" not in e for e in errs), "good source is not reported as bad")
check(known == {"src1", "src2"}, "known source ids are tracked")
dup = [good_src, dict(good_src, id="src1")]
errs2, _ = R.validate_sources(dup)
check(any("duplicate source id" in e for e in errs2), "duplicate source ids are caught")

# claims: labels and source connection
good_claim = R.make_claim("c1", "The city was founded in the 900s.", "VERIFIED", ["src1"], "shot 0")
errs3 = R.validate_claims([good_claim], {"src1"})
check(errs3 == [], "good VERIFIED claim passes")
bad_label = R.make_claim("c2", "Something happened.", "PROVEN", ["src1"], "shot 1")
errs4 = R.validate_claims([bad_label])
check(any("unknown evidence label" in e for e in errs4), "unknown evidence label is caught")
unverified_no_source = R.make_claim("c3", "A fact with no source.", "VERIFIED", [], "shot 2")
errs5 = R.validate_claims([unverified_no_source])
check(any("VERIFIED" in e for e in errs5), "VERIFIED claim without a source is caught")
unknown_source_ref = R.make_claim("c4", "A fact.", "VERIFIED", ["srcZZ"], "shot 3")
errs6 = R.validate_claims([unknown_source_ref], {"src1"})
check(any("unknown source ids" in e for e in errs6), "unknown source id is caught")
reconstructed = R.make_claim("c5", "A reconstructed scene.", "FICTIONAL RECONSTRUCTION", [], "shot 4")
check(R.validate_claims([reconstructed]) == [], "FICTIONAL RECONSTRUCTION as a labeled reconstruction passes")
legend_claim = R.make_claim("c6", "A legend the hero believed.", "LEGEND", ["src1"], "shot 5")
check(R.validate_claims([legend_claim], {"src1"}) == [], "LEGEND claim passes (never presented as history)")
uncertain = R.make_claim("c7", "Something nobody has confirmed.", "UNCERTAIN", [], "shot 6")
check(R.validate_claims([uncertain]) == [], "UNCERTAIN claim passes (honest, unverified)")
disputed = R.make_claim("c8", "Two sources disagree.", "DISPUTED", ["src1"], "shot 7")
check(R.validate_claims([disputed], {"src1"}) == [], "DISPUTED claim passes")

# unverified report: honest about what is NOT verified
claims = [good_claim, unverified_no_source, uncertain, legend_claim, reconstructed, disputed]
report = R.unverified_report(claims)
check(len(report) == 5, "unverified report shows exactly the 5 unverified claims")
check(all(c["status"] != "VERIFIED" or not c["source_ids"] for c in report), "unverified report only lists unverified claims")

# scene connection and scene summary
scene_map = R.scene_map(claims)
check(scene_map.get("shot 0") is not None and scene_map.get("shot 2") is not None, "scene_map indexes claims by scene")
check("VERIFIED" in R.scene_claim_summary(claims, "shot 0"), "scene summary reports the verified claim")
assert_scene_map_ok = R.claims_for_scene(claims, "shot 6")
check(len(assert_scene_map_ok) == 1 and assert_scene_map_ok[0]["status"] == "UNCERTAIN", "claims_for_scene returns the uncertain claim for its scene")

text_lines = R.narrative_evidence_report(claims)
check(any("VERIFIED" in line for line in text_lines), "evidence report marks the verified claim")
check(any("needs a source" in line.lower() for line in text_lines), "evidence report flags unverified claims as needing sources")

# duration planning: four ranges, word estimates, actual-is-authority guidance
check(len(D.ranges()) == 4, "exactly 4 approved duration ranges")
check(D.ranges() == [(30, 60), (60, 90), (90, 120), (120, 150)], "ranges are the approved four")
check(D.estimate_words(60) == 150, "60 seconds estimates about 150 words")
check(D.estimate_words(90, 150) == 225, "90 seconds estimates 225 words")
check(D.check_seconds(45) == [], "45 s is inside an approved range")
check(len(D.check_seconds(15)) == 1, "15 s is flagged (outside every approved range)")
check(len(D.check_seconds(600)) == 1, "600 s is flagged")
check(len(D.check_seconds(150)) == 0 and len(D.check_seconds(120)) == 0, "120 and 150 s are valid boundaries")
est, fits = D.check_words(225)
check(fits is True, "225 words fits an approved range")
est2, fits2 = D.check_words(4000)
check(fits2 is False, "4000 words does not fit any approved range")
check(D.bucket_for(90)[0] == 2, "90 s maps to the 60-90 s bucket")
check(D.bucket_for(400)[0] is None, "400 s maps to no bucket")
check(D.range_labels() == ["1) 30–60 seconds", "2) 60–90 seconds", "3) 90–120 seconds", "4) 120–150 seconds"], "range labels are the four approved ranges")


# ---------------------------------------------------------------------------
# Phase 4 — script-driven asset analysis
# ---------------------------------------------------------------------------
from engine import assets as ASS

SAMPLE_STORY = {
    "cast": {
        "mira": {"skin": "tan", "outfit": "sweater", "color": "#416A8A", "hair": "bun"},
        "rex": {"skin": "brown", "outfit": "hoodie", "color": "#B8462A", "hair": "short"},
    },
    "shots": [
        {"kind": "wide", "set": "space_station", "s": [0],
         "visual_intent": "Mira on the station with a rocket outside",
         "required_props": ["rocket"],
         "chars": [{"id": "mira", "pose": "hold", "emotion": "happy"}],
         "props": [{"icon": "rocket", "at": "rocket"}],
         "who": "mira", "actions": [{"type": "run", "at": "go", "duration": 1.5}]},
        {"kind": "closeup", "set": "classroom", "s": [1],
         "visual_intent": "Rex explains the plan",
         "required_props": [],
         "chars": [{"id": "rex", "pose": "explain", "emotion": "happy"}],
         "props": [{"icon": "unknown_gadget"}]},
    ],
}

req = ASS.analyze_story(SAMPLE_STORY, category_id="space-discoveries", mode_id="how-it-works")
check(len(req) > 0, "asset analysis returns requirements")
check(len({r["id"] for r in req}) == len(req), "requirement ids are unique")
check(all(r["name"] and r["purpose"] and r["appearance"] for r in req), "every requirement carries metadata (name/purpose/appearance)")
check(all(r["renderverified"] is False for r in req), "no asset is marked render-verified analytically")
check(all(r["type"] in ASS.ASSET_TYPES for r in req), "every requirement has a valid type")
check(all(isinstance(r["scenes"], list) and r["priority"] in (0, 1, 2) for r in req), "every requirement has scenes and a valid priority")

ids = {r["id"] for r in req}
check("character:mira" in ids and "character:rex" in ids, "one character requirement per cast member")
check("environment:space_station" in ids and "environment:classroom" in ids, "environment requirements per distinct set")
check("vehicle:rocket" in ids, "rocket is classified as a vehicle")
check("educational:machine-cutaway" in ids and "educational:process-explainer" in ids, "how-it-works mode requests its educational visuals")
check("action:run" in ids, "timed actions become requirements")
check("prop:unknown_gadget" in ids or "prop:unknown_gadget" in {r["id"] for r in req}, "unknown props are required, not silently dropped")
check(len([r for r in req if r["type"] == "prop"]) == 1, "one prop requirement (rocket is typed vehicle; unknown_gadget remains)")

by_id = {r["id"]: r for r in req}
check(by_id["environment:space_station"]["status"] == "existing", "existing environment reuses the library")
check(by_id["environment:classroom"]["reuse"] == "classroom", "existing classroom reuses its asset")
check(by_id["prop:unknown_gadget"]["status"] == "needs-generation", "unknown prop is marked needs-generation")
check(by_id["vehicle:rocket"]["status"] == "existing", "existing rocket is reused")
check(by_id["character:mira"]["scenes"] == [0], "character scenes track the shots")
check(by_id["educational:machine-cutaway"]["status"] == "needs-generation", "educational visuals are not in the library (honestly flagged)")
check(by_id["educational:machine-cutaway"]["scenes"] == [0, 1], "educational visuals span the story")
check(by_id["action:run"]["status"] == "existing", "supported actions reuse the action library")
check(all(r["priority"] == 2 for r in req if r["type"] == "educational"), "educational needs are priority 2 (nice-to-have)")

# V12.3 icon-kind shots: top-level icon + icons list are analyzed as props (priority 1)
icon_story = {"cast": {"mira": {"outfit": "sweater"}}, "shots": [
    {"kind": "icon", "s": [0], "visual_intent": "brain with PSYCHOLOGY label", "icon": "brain", "icons": [{"name": "money", "label": "PAYCHECK"}]},
]}
icon_req = ASS.analyze_story(icon_story)
check({r["id"] for r in icon_req} >= {"prop:brain", "prop:money"}, "top-level icon and icons list are analyzed as props")
check(all(r["priority"] == 1 for r in icon_req if r["type"] == "prop"), "icon-card props are priority 1, not 0")

# empty scenes skip: story with shots but no set/actions — no requirements beyond characters
empty_story = {"cast": {"mira": {"outfit": "sweater"}}, "shots": [{"kind": "wide", "set": "", "s": [0]}]}
empty_req = ASS.analyze_story(empty_story)
check(len(empty_req) == 1 and empty_req[0]["id"] == "character:mira", "minimal story yields only the character requirement")

# scenes filter keeps requirements applicable to the chosen shots
filtered = ASS.analyze_story(SAMPLE_STORY, category_id="space-discoveries", mode_id=None, scenes=[0])
filtered_ids = {r["id"] for r in filtered}
check("environment:space_station" in filtered_ids and "vehicle:rocket" in filtered_ids, "scene-0 requirements kept in the scene filter")
check("character:rex" not in filtered_ids and "environment:classroom" not in filtered_ids, "scene-1-only requirements are dropped by the scenes filter")
check(len(filtered) < len(req), "scenes filter is selective, not a no-op")

# no unnecessary assets: story with no required props gets no prop requirements
no_prop_story = {"cast": {"mira": {"outfit": "sweater"}}, "shots": [{"kind": "wide", "set": "office", "s": [0]}]}
check(not any(r["type"] in ("prop", "vehicle") for r in ASS.analyze_story(no_prop_story)), "no props are generated for a prop-free story")

# duplicate prevention: analyzing twice gives identical ids (idempotent)
once = ASS.analyze_story(SAMPLE_STORY, category_id="space-discoveries", mode_id="how-it-works")
twice = ASS.analyze_story(SAMPLE_STORY, category_id="space-discoveries", mode_id="how-it-works")
check([r["id"] for r in once] == [r["id"] for r in twice], "analysis is idempotent")

# lifecycle verdicts
verdicts = {v["id"]: v["status"] for v in ASS.check_requirements(req)}
check(verdicts["environment:space_station"] == "existing", "existing environment: verdict existing")
check(verdicts["educational:machine-cutaway"] == "needs-generation", "educational visual: verdict needs-generation")
check(verdicts["prop:unknown_gadget"] == "needs-generation", "unknown prop: verdict needs-generation")

# unsupported action: reported, not silently dropped
bad_action_story = {"cast": {"mira": {"outfit": "sweater"}}, "shots": [{"kind": "wide", "set": "office", "s": [0], "who": "mira", "actions": [{"type": "fly_to_moon"}]}]}
bad_req = ASS.analyze_story(bad_action_story)
check(any(r["status"] == "unsupported" for r in bad_req), "unsupported action is reported as unsupported")

# validation: duplicates / unknown character / empty environment
dupe = req + [dict(req[0])]
errors = ASS.validate_asset_list(SAMPLE_STORY, dupe)
check(any(e["error"] == "duplicate asset id" for e in errors), "duplicate requirement ids are caught")
# a character requirement for a character the story does not cast is caught
other = dict(req[0]); other["id"] = "character:stranger"; other["type"] = "character"; other["name"] = "character: stranger"; other["status"] = "existing"
other["character"] = "stranger"
errors2 = ASS.validate_asset_list({"cast": {"mira": {"outfit": "sweater"}}, "shots": []}, [other])
check(any(e["error"] == "character is not in the story's cast" for e in errors2), "character not in the story's cast is caught")

# missing assets list: everything not reusable
missing = ASS.missing_assets(req)
check(all(r["status"] in ("needs-generation", "needs-modification", "unsupported") for r in missing), "missing list contains only non-reusable requirements")

# library summary: the existing V12.3 library is visible for the agent workflow
lib = ASS.library_summary()
check(len(lib["environments"]) >= 19 and "space_station" in lib["environments"], "library summary lists existing environments")
check(len(lib["props"]) >= 20 and "rocket" in lib["props"], "library summary lists existing props")
check("run" in lib["actions"], "library summary lists existing actions")


# ---------------------------------------------------------------------------
# Phase 4 cross-check: static inventory vs the actual V12.3 engine source
# ---------------------------------------------------------------------------
import re
sets_src = open("engine/sets.py", encoding="utf-8").read()
props_src = open("engine/props.py", encoding="utf-8").read()
kit_src = open("engine/kit.py", encoding="utf-8").read()
motion_src = open("engine/actor_motion.py", encoding="utf-8").read()

def _balanced(src, open_pos, open_c, close_c):
    depth = 0
    i = open_pos
    in_str = None
    while i < len(src):
        c = src[i]
        if in_str:
            if c == in_str and src[i - 1] != "\\":
                in_str = None
        elif c in ("\'", '"'):
            in_str = c
        elif c == open_c:
            depth += 1
        elif c == close_c:
            depth -= 1
            if depth == 0:
                return src[open_pos:i + 1]
        i += 1
    return ""

def _dict_body(src, name):
    m = re.search(name + r"\s*=\s*dict\(", src)
    if not m:
        return ""
    return _balanced(src, m.end() - 1, "(", ")")

def _brace_body(src, name):
    idx = src.index(name) + len(name)
    brace = src.index("{", idx)
    return _balanced(src, brace, "{", "}")

sets_body = _dict_body(sets_src, "SETS")
real_sets = set(re.findall(r"(\w+)\s*=", sets_body))
icons_body = _dict_body(props_src, "ICONS")
real_icons = set(re.findall(r"(\w+)\s*=", icons_body))
poses_body = _dict_body(kit_src, "POSES")
real_poses = set(re.findall(r"(\w+)\s*=", poses_body))
emotions_body = _brace_body(kit_src, "EMOTIONS")
real_emotions = set(re.findall(r"'(\w+)':\s*\(", emotions_body))
actions_body = _brace_body(motion_src, "ACTION_TYPES")
real_actions = set(re.findall(r'"(\w+)"', actions_body))

print("real inventory:", len(real_sets), "sets,", len(real_icons), "icons,", len(real_poses), "poses,", len(real_emotions), "emotions,", len(real_actions), "actions")
check(set(ASS.EXISTING_ENVIRONMENTS) == real_sets, "static environment inventory == engine/sets.py SETS keys")
check(set(ASS.EXISTING_PROPS) == real_icons, "static prop inventory == engine/props.py ICONS keys")
check(ASS.EXISTING_POSES == len(real_poses), "static pose count == engine/kit.py POSES")
check(ASS.EXISTING_EMOTIONS == len(real_emotions), "static emotion count == engine/kit.py EMOTIONS")
check(set(ASS.EXISTING_ACTIONS) == real_actions, "static action inventory == engine/actor_motion.py ACTION_TYPES")


# ---------------------------------------------------------------------------
# Phase 5 — V13 visual accuracy (analytic gates)
# ---------------------------------------------------------------------------
from engine import visual as VIS

VIS_STORY = {
    "cast": {
        "mira": {"outfit": "sweater", "color": "#416A8A", "hair": "bun"},
        "rex": {"outfit": "hoodie", "color": "#B8462A", "hair": "short"},
    },
    "shots": [
        {"kind": "wide", "set": "classroom", "s": [0], "who": "rex",
         "visual_intent": "A classroom interior with the student Rex entering by the door, green chalkboard behind him, student desks and no street outside."},
        {"kind": "closeup", "set": "classroom", "s": [1, 2], "who": "mira",
         "visual_intent": "Mira close-up at her desk with a notebook and the clock on the wall behind her.",
         "chars": [{"id": "mira", "pose": "think", "emotion": "happy"}]},
        {"kind": "polaroid", "set": "void", "who": "mira",
         "visual_intent": "A silent black title card (no narration); the viewer rests before the payoff."},
    ],
}
VIS_SCRIPT = [
    {"i": 0, "text": "Rex walked into the classroom and the teacher greeted him warmly."},
    {"i": 1, "text": "Mira sat at her desk and opened her notebook."},
    {"i": 2, "text": "She stayed seated with the clock on the wall behind her."},
]

# -- sentence coverage --
cov = VIS.sentence_coverage(VIS_STORY, VIS_SCRIPT)
check(cov["ok"], "clean story passes sentence coverage")
check(cov["covered"] == 3 and cov["expected"] == 3, "coverage counts 3 sentences covered")
check(cov["silent_shots"] == [2], "silent silent shot is reported and counted honestly")
check(len(cov["warnings"]) >= 1, "silent shot produces a warning, not a silent pass")

bad_order = dict(VIS_STORY, shots=[dict(VIS_STORY["shots"][1]), dict(VIS_STORY["shots"][0])])
cov_bad = VIS.sentence_coverage(bad_order, VIS_SCRIPT)
check(not cov_bad["ok"], "out-of-order coverage is an error")

gap_story = dict(VIS_STORY, shots=[dict(VIS_STORY["shots"][0])])
cov_gap = VIS.sentence_coverage(gap_story, VIS_SCRIPT)
check(not cov_gap["ok"], "a missing sentence range is an error")
check(cov_gap["covered"] == 1 and cov_gap["expected"] == 3, "gap report shows covered vs expected")

# -- visual_intent specificity --
intent = VIS.intent_specificity(VIS_STORY)
check(intent["errors"] == [], "specific intents pass intent specificity")
check(len(intent["shots"]) == 2, "two spoken shots recorded in the per-shot report")
thin = dict(VIS_STORY, shots=[dict(VIS_STORY["shots"][0], visual_intent="classroom")])
intent_thin = VIS.intent_specificity(thin)
check(any("too thin" in w for w in intent_thin["warnings"]), "thin intents are warned, not silently accepted")

no_intent = dict(VIS_STORY, shots=[dict(VIS_STORY["shots"][0], visual_intent="")])
intent_none = VIS.intent_specificity(no_intent)
check(any("missing visual_intent" in e for e in intent_none["errors"]), "missing visual_intent is an error")

# -- cast presence --
cast_rep = VIS.cast_presence(VIS_STORY)
check(cast_rep["warnings"] == [], "all cast members appear in at least one shot")
orphan = dict(VIS_STORY, cast={**VIS_STORY["cast"], "ghost": {"outfit": "sweater"}})
check(any("ghost" in w for w in VIS.cast_presence(orphan)["warnings"]), "cast member with no shot is warned")

# -- location consistency (school narrative) --
school_rep = VIS.location_consistency(VIS_STORY, VIS_SCRIPT)
check(school_rep["errors"] == [], "school intent + classroom set is consistent (no error)")
bad_school = dict(VIS_STORY, shots=[dict(VIS_STORY["shots"][0], set="office")])
bad_school_rep = VIS.location_consistency(bad_school, VIS_SCRIPT)
check(any("classroom" in e for e in bad_school_rep["errors"]), "school narration with a non-school set is an error")

# -- the gate --
report = VIS.visual_gate(VIS_STORY, VIS_SCRIPT)
check(report["ok"], "clean project passes the full visual gate")
check(report["sections"]["scene coverage"] == 0, "scene coverage error count is 0")
check(report["coverage"]["silent_shots"] == [2], "silent shots are carried in the report")
check("analytic" in report["honesty"], "the gate carries the honesty disclaimer")
check("not" in report["honesty"].lower() or "cannot" in report["honesty"].lower(), "honesty note states what it cannot do")

bad_gate = VIS.visual_gate(bad_order, VIS_SCRIPT)
check(not bad_gate["ok"] and bad_gate["errors"], "bad project does not pass the visual gate")

# -- read_project --
import tempfile, os, json as _json
with tempfile.TemporaryDirectory() as td:
    _json.dump(VIS_STORY, open(os.path.join(td, "story.json"), "w"))
    open(os.path.join(td, "script.txt"), "w").write(
        "Rex walked into the classroom and the teacher greeted him warmly. "
        "Mira sat at her desk and opened her notebook. She stayed seated with the clock on the wall behind her.")
    proj = VIS.read_project(td)
    check(proj["story"] == VIS_STORY, "read_project loads story.json")
    check(len(proj["sentence_texts"]) >= 3, "script.txt fallback yields sentences")
    check(proj["storyboard_text"] is None, "missing storyboard does not crash")
    with open(os.path.join(td, "timing.json"), "w") as fh:
        _json.dump({"sentences": VIS_SCRIPT}, fh)
    proj2 = VIS.read_project(td)
    check(proj2["sentence_texts"] == VIS_SCRIPT, "timing.json sentences take precedence (authoritative)")

print("V13 visual accuracy tests complete")


# ---------------------------------------------------------------------------
# Phase 6 — YouTube publishing package
# ---------------------------------------------------------------------------
from engine import publishing as PUB

WH_STORY_BASE = {
    "title": "The Man Who Sold a Lie",
    "cast": {"mira": {"outfit": "sweater"}},
    "shots": [{"kind": "wide", "s": [0, 1], "tag": "SETUP", "visual_intent": "Mira in the office by the window."},
              {"kind": "closeup", "s": [2], "tag": "PUNCHLINE", "visual_intent": "Mira close-up revealing the truth."}],
}
WH_TIMING = {
    "duration": 47.0,
    "sentences": [{"i": 0, "start": 0.0, "text": "Mira was told a lie."},
                  {"i": 1, "start": 12.5, "text": "She believed it."},
                  {"i": 2, "start": 34.0, "text": "Then she found out."}],
}

# -- title/slug --
check(PUB.package_slug("The Man Who Sold a Lie!") == "the-man-who-sold-a-lie", "package slug is kebab-case and normalized")
check(len(PUB.package_slug("x" * 80)) <= 40, "package slug is length-capped")
check(PUB.package_slug("") == "untitled-video", "empty title gets a safe fallback slug")

# -- title/description bounds --
short_pkg = PUB.build_package("ab", "a story about a short video.", category="what-if",
                             mode="what-if-scenario", rendered=True, qa_passed=True,
                             storyboard_present=True, timing=WH_TIMING)
check(short_pkg["title_status"] == "too-short", "too-short title is reported, not accepted")
longest = PUB.build_package("x" * 120, "a sufficiently long description", category="what-if",
                            mode="what-if-scenario")
check(longest["title_status"] == "too-long", "over-long title is reported")
short_desc = PUB.build_package("Valid Title Here", "too short", category="what-if", mode="what-if-scenario")
check(short_desc["description_status"] == "too-short", "too-short description is reported")

# -- tags: suggestion and validation --
sug = PUB.suggest_tags("weird-history", "mystery-reveal", "The Mystery Warehouse")
check("cartoon" in sug and "weird-history" in sug and "mystery-reveal" in sug, "suggested tags include cartoon, category and mode")
check(all(len(t) <= 30 for t in sug), "suggested tags respect the 30-char limit")
bad_tags = PUB.build_package("Valid Title Here", "A sufficiently long description for this story.",
                             tags=["this-tag-is-far-too-long-to-be-valid-here"],
                             category="what-if", mode="what-if-scenario",
                             rendered=True, qa_passed=True, storyboard_present=True, timing=WH_TIMING)
check(any("too-long" in w.lower() or "cannot" in w.lower() or "tag" in w.lower() for w in bad_tags["warnings"]) or bad_tags["tags_status"] == "invalid", "invalid tags are flagged honestly")
ok_tags = PUB.build_package("Valid Title Here", "A sufficiently long description for this story.",
                            tags=["history", "mystery"], category="what-if",
                            mode="what-if-scenario", rendered=True, qa_passed=True, storyboard_present=True,
                            timing=WH_TIMING)
check(ok_tags["tags_status"] == "ok", "valid tags pass tag validation")
check(ok_tags["ready"] is True and "READY" in ok_tags["ready_line"], "full evidence package is ready")

# -- chapters --
chapters = PUB.chapter_markers(WH_TIMING, WH_STORY_BASE, 47.0)
check(chapters["recommended"] is False, "short (<1 min) video does not get recommended chapters")
check(chapters["markers"] == [{"t": 0.0, "label": "SETUP"}, {"t": 34.0, "label": "PUNCHLINE"}], "chapters derive from the story's tagged shots")
three_shot = {"shots": [dict(WH_STORY_BASE["shots"][0], s=[0], tag="SETUP"),
                        dict(WH_STORY_BASE["shots"][1], s=[1], tag="BUILDUP"),
                        dict(WH_STORY_BASE["shots"][1], s=[2], tag="PAYOFF", visual_intent="Mira reveals the truth, close-up.")]}
three_timing = {"duration": 300.0,
                "sentences": [{"i": 0, "start": 0.0, "text": "Mira was told a lie."},
                              {"i": 1, "start": 12.5, "text": "She believed it."},
                              {"i": 2, "start": 34.0, "text": "Then she found out."}]}
long_markers = PUB.chapter_markers(three_timing, three_shot, 300.0)
check(long_markers["recommended"] is True, "long video recommends chapters when it has ≥3 clear sections")
locked = PUB.chapter_markers(three_timing, {"shots": [dict(three_shot["shots"][0], s=[0], tag="A"), dict(three_shot["shots"][0], s=[2], tag="B")]}, 300.0)
check(locked["recommended"] is False, "an overlapping/duplicate marker set is not recommended")

# -- thumbnail brief --
brief = PUB.thumbnail_brief("Valid Title Here", "weird-history", "mystery-reveal")
check(brief["renderverified"] is False, "thumbnail is never marked render-verified")
check("factual" in brief["note"].lower(), "factual thumbnail brief warns against fake statistics")

# -- sources (factual only) --
factual_pkg = PUB.build_package("Valid Title Here", "A factual story with sources.",
                                category="weird-history", mode="mystery-reveal",
                                research=[{"id": "s1", "title": "Source A", "url": "https://example.com",
                                           "status": "VERIFIED", "supports": ["c1"], "accessed_at": "2026-12-13"},
                                         {"id": "s2", "title": "Unverified B", "url": "https://example.com/bad",
                                          "status": "UNCERTAIN", "supports": [], "accessed_at": "2026-12-13"}],
                                rendered=True, qa_passed=True, storyboard_present=True, timing=WH_TIMING)
check(len(factual_pkg["sources"]) == 1 and factual_pkg["sources"][0]["id"] == "s1", "only VERIFIED sources are embedded")
check(factual_pkg["sources_status"] == "ok", "factual package with a verified source is ok")

# -- what-if is not treated as factual --
whatif_pkg = PUB.build_package("Valid Title Here", "A what-if story with a verified feel.",
                               category="what-if", mode="what-if-scenario",
                               rendered=True, qa_passed=True, storyboard_present=True, timing=WH_TIMING)
check(whatif_pkg["is_factual"] is False, "what-if category is not treated as factual")

# -- readiness --
check(ok_tags["ready"] is True, "full-evidence package is ready")
honest_partial = PUB.build_package("Valid Title Here", "A sufficiently long description for this story.",
                                   category="what-if", mode="what-if-scenario", timing=WH_TIMING)
check(honest_partial["ready"] is False, "no evidence package is NEVER ready")
check("QA" in honest_partial["ready_line"] or "render" in honest_partial["ready_line"].lower(), "the not-ready line names what is missing")

# -- pair validation, honesty note, write --
bad_pair = PUB.build_package("Valid Title Here", "A sufficiently long description for this story.",
                             category="what-if", mode="how-it-works")
check(bad_pair["pair_ok"] is False, "an unsuitable mode pair is flagged honestly")
check("not a publication" in PUB.render_honesty_note().lower(), "honesty note says the package is not a publication")
import tempfile, os as _os
with tempfile.TemporaryDirectory() as td:
    path = PUB.write_package(ok_tags, td)
    check(_os.path.basename(path) == "youtube.package.json" and _os.path.exists(path), "write_package writes youtube.package.json")
    import json as _json
    check(_json.load(open(path))["title"] == "Valid Title Here", "the written package carries the title")

print("V13 publishing package tests complete")

print("V13 asset analysis tests complete")

print(f"\nV13 foundation tests: {PASS_COUNT} PASS, {len(FAILS)} FAIL")
if FAILS:
    raise SystemExit(1)
print("V13 foundation tests: all passed")
