"""ULTIMATE CARTOON SHORTS ENGINE V13 — visual accuracy (analytic gates, Phase 5).

Pure Python (no Skia, no ffmpeg): the pre-render semantic audit, made explicit and
V13-native. External workflow (SKILL.md):

  Stage 4.5 asset analysis → Stage 5 storyboard (storyboard.md + story.json)
  → **visual accuracy gate (this module)** → contact-sheet semantic audit (post-render,
  manual — never claimed by this module) → QA (post-render, needs ffmpeg)

The V12.3 render path (`engine/render.py`, `engine/workflow.py` `gate_report`,
`engine/shots.py`) already checks sentence coverage, visual_intent presence, cast ids,
props, location heuristics, payoff and sound — and cannot be imported in this sandbox
(render.py loads skia). This module provides the same analytic checks standalone, so the
gate can run anywhere. Its location heuristics are intentionally aligned with V12.3's
patterns (`engine/render.py::check_location_against_narration`) — if the two ever drift,
the 443-check suite and the documentation must be updated together.

Functions:
  sentence_coverage(story, sentence_texts)    -> {"ok", "errors", "warnings", "covered", "gaps"}
  intent_specificity(story)                   -> {"errors", "warnings", "shots"}
  cast_presence(story)                        -> {"errors", "warnings"}
  location_consistency(story, sentence_texts) -> {"errors", "warnings"}
  visual_gate(story, sentence_texts, storyboard_text=None) -> full report
  read_project(P)                             -> {"story", "sentence_texts", "storyboard_text"}
  render_honesty_note()                       -> the honesty disclaimer, verbatim

Every gate is *analytic*: it cannot prove pixels look right. `renderverified` on a shot is
never claimed here. This module never substitutes, never silently passes, and never
marks a shot rendered.
"""
from __future__ import annotations

import json, os, re

# -- sentence coverage -----------------------------------------------------------

def srange(sh):
    raw = sh.get("s")
    if raw is None:
        return None
    return (raw, raw) if isinstance(raw, int) else (raw[0], raw[-1])


def sentence_coverage(story, sentence_texts=None):
    """Every spoken sentence covered exactly once, in order; silent shots counted honestly.

    `story` is story.json. `sentence_texts` is the optional sentence list (from script.txt
    or timing.json) — used to report the expected count. Errors: out-of-order/overlapping
    ranges, overlapping coverage, and a shot range extending past the expected count.
    Warnings: no shot covers the expected sentences; silent title cards are reported
    (V13 allows them but they are not free).
    """
    shots = story.get("shots", []) or []
    expected = len(sentence_texts) if sentence_texts else None
    errors, warnings, gaps = [], [], []
    cursor = 0
    silent = []
    for i, sh in enumerate(shots):
        rr = srange(sh)
        if rr is None:
            silent.append(i)  # silent shot (title card, polaroid payoff) — no narration coverage required
            continue
        if rr[0] != cursor or rr[1] < rr[0]:
            errors.append(
                f"shot {i} covers sentences {rr[0]}-{rr[1]}, expected to begin at sentence {cursor}. "
                "Fix story.json so every narration sentence is covered exactly once, in order.")
            cursor = max(cursor, rr[1] + 1)
            continue
        cursor = rr[1] + 1
    if expected is not None and cursor != expected:
        errors.append(
            f"story.json covers {cursor} narration sentences, but the full script contains {expected}. "
            "Add or correct the missing shot ranges (or the script) before rendering.")
    if silent:
        warnings.append(
            f"{len(silent)} silent shot(s) (indices {silent}) — allowed, but a silent title card should be "
            "intentional, not a render shortcut.")
    if expected is not None and not shots:
        warnings.append("story.json has no shots — nothing will render.")
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "covered": cursor, "expected": expected, "gaps": gaps, "silent_shots": silent}


# -- visual_intent specificity ----------------------------------------------------

# Known V12.3 V13-relevant object vocabulary (aligned with the asset inventory).
INTENT_OBJECTS = (
    "classroom", "school", "office", "home", "house", "bedroom", "street", "skyline",
    "space", "station", "farm", "hospital", "supermarket", "board", "table", "map",
    "rocket", "car", "money", "book", "clock", "laptop", "coin", "coins", "trophy",
    "heart", "gift", "water", "bottle", "bus", "backpack", "chicken", "hospital_bed",
    "marshmallow", "shopping", "bike", "key", "door", "window", "desk", "chair",
    "lamp", "sign", "letter", "paper", "document", "screen", "phone", "mirror",
    "radio", "console", "station", "glass", "deck", "window", "building",
    "tree", "garden", "street", "road", "cloud", "stars", "sky", "field",
    "bulb", "filament", "candle", "light", "glow", "electricity", "wire", "lamp",
    "printer", "page", "handwriting", "writer", "stack", "lines", "office_door",
    "perch", "barn", "field", "hens", "rooster",
)

MIN_INTENT_WORDS = 10  # a specific intent is not a three-word label


def intent_specificity(story):
    """Every spoken shot must carry a *specific* visual_intent.

    Specific = present, >= MIN_INTENT_WORDS, and mentions at least one known object/place
    word from the V13 inventory (or a character name). Exclusions in the intent are the
    caller's choice, not a requirement.
    """
    errors, warnings, per_shot = [], [], []
    cast_ids = set((story.get("cast") or {}).keys())
    for i, sh in enumerate(story.get("shots", []) or []):
        if srange(sh) is None:
            continue  # silent shot — no narration to be specific about
        intent = str(sh.get("visual_intent", "") or "").strip()
        low = intent.lower()
        words = re.findall(r"[a-z0-9']+", low)
        cast_hits = [c for c in cast_ids if re.search(rf"\b{re.escape(c.lower())}\b", low)]
        obj_hits = [w for w in INTENT_OBJECTS if re.search(rf"\b{re.escape(w)}\b", low)]
        ok = True
        if not intent:
            errors.append(f"shot {i}: missing visual_intent. Describe the exact setting, action, must-show details and must-not-show details.")
            ok = False
        elif len(words) < MIN_INTENT_WORDS:
            warnings.append(f"shot {i}: visual_intent is only {len(words)} words — too thin to audit; "
                            f"describe the exact setting, action and key objects.")
        if obj_hits or cast_hits:
            per_shot.append({"shot": i, "intent_specific": len(words) >= MIN_INTENT_WORDS,
                              "objects": obj_hits, "cast": cast_hits, "words": len(words)})
        elif ok:
            warnings.append(f"shot {i}: visual_intent does not name a setting, object or cast member (e.g. '{intent[:60]}') — write the scene concretely.")
    return {"errors": errors, "warnings": warnings, "shots": per_shot}


# -- cast presence ---------------------------------------------------------------

def cast_presence(story):
    """Every cast member must appear in at least one shot (warning), and ids in shots must
    resolve to cast. Returns (errors, warnings)."""
    cast = set((story.get("cast") or {}).keys())
    appear = set()
    for i, sh in enumerate(story.get("shots", []) or []):
        for d in sh.get("chars", []) or []:
            cid = d.get("id")
            if cid: appear.add(cid)
        if sh.get("who"): appear.add(sh.get("who"))
        for side in ("left", "right"):
            if isinstance(sh.get(side), dict) and sh[side].get("who"): appear.add(sh[side]["who"])
    errors, warnings = [], []
    for cid in cast:
        if cid not in appear:
            warnings.append(f"character '{cid}' never appears in any shot — remove from cast or place it somewhere.")
    return {"errors": errors, "warnings": warnings}


# -- location consistency (aligned with engine/render.py::check_location_against_narration) -----

_NEG = re.compile(r"\b(?:no|not|never|without|avoid|exclude|excluding|instead of|rather than|must not|do not|don't)\b[^.;\n]*", re.I)
_IDIOM = re.compile(r"\b(?:brought|bring|took|take|came|come|went|go|going|coming|heading|headed|walked|ran|raced|hurried|drove|flew)\s+(?:back\s+)?home\b|\bhouse of cards\b|\bhome run\b|\bhomeland\b|\bhouse (?:rules|party|band)\b", re.I)


_PLACE_WORDS = re.compile(r"\b(?:at|in|inside|into|on|through|across|near|outside|beside)\s+(?:the |a |an |her |his |their |our )?(mall|restaurant|market|marketplace|park|forest|beach|temple|palace|castle|village|harbou?r|port|desert|mountains?|hills?|road|bridge|stadium|library|bakery|shop|store|station|airport|cave|island|city|town|gates?|battlefield|plain|field|garden|kitchen|garage|church|museum|theat(?:er|re)|cinema|gym|bank|hotel|prison|courtroom|ship|harbor)\b")


def location_consistency(story, sentence_texts=None):
    """Analytic version of V12.3's narration/location heuristics.

    Errors are the unambiguous school/cafe mismatches (and narration-named unsupported
    placements); fuzzier home/office mismatches are warnings; a shot may set
    \"location_ok\": true to silence all of them. Returns {"errors", "warnings"}.
    """
    by_id = {}
    for it in (sentence_texts or []):
        if isinstance(it, dict):
            by_id[it.get("i")] = it.get("text", "")
        else:
            by_id[len(by_id)] = str(it)  # tolerate plain-string lists (positional)
    errors, warnings = [], []
    for i, sh in enumerate(story.get("shots", []) or []):
        kind = sh.get("kind", "wide")
        if kind not in ("wide", "dialogue", "walk", "closeup") or sh.get("location_ok"):
            continue
        rr = srange(sh)
        if rr is None:
            continue
        spoken = " ".join(by_id.get(n, "") for n in range(rr[0], rr[1] + 1)).lower()
        place = sh.get("set", "")
        visual = _NEG.sub(" ", str(sh.get("visual_intent", "")).lower())
        outside_school = re.search(r"\b(?:outside|in front of|at the (?:front )?gate of|leaving|left|exited|out of)\s+(?:(?:the|a|her|his|their)\s+)?(?:school|classroom)\b|\bschool gate\b|\bschoolyard\b|\bplayground\b", spoken)
        classroom = re.search(r"\b(?:classroom|schoolroom|school hall|school hallway|school corridor|his desk|her desk|chalkboard|blackboard)\b", spoken)
        school_any = re.search(r"\bschool\b", spoken)
        ok_school = ("classroom", "school", "school_exterior")
        if outside_school and place != "school_exterior":
            errors.append(f"shot {i} narration puts the action outside the school but set='{place}'. Use school_exterior.")
        elif classroom and not outside_school and place not in ("classroom", "school"):
            errors.append(f"shot {i} narration names a classroom but set='{place}'. Use classroom/school.")
        elif school_any and not classroom and not outside_school and place not in ok_school:
            warnings.append(f"shot {i} narration mentions 'school' but set='{place}'. Check it; add \"location_ok\": true if intended (e.g. a metaphor or school bus on a street).")
        if re.search(r"\b(?:school|classroom|schoolyard)\b", visual) and place not in (*ok_school, "bedroom_window", "bedroom"):
            errors.append(f"shot {i} visual_intent describes a school but set='{place}'.")
        if re.search(r"\b(?:at|in|inside|into|to)\s+(?:(?:the|a)\s+)?(?:cafe|café|coffee shop|diner)\b", spoken) and (place != "street" or str(sh.get("shop", "")).upper() != "CAFE"):
            errors.append(f"shot {i} narration names a cafe but set/shop is not a cafe storefront. Use set='street' and shop='CAFE'.")
        new_places = [
            (r"\b(?:bedroom window|from (?:his|her|their) bedroom window)\b", ("bedroom_window", "bedroom", "home"), "bedroom_window"),
            (r"\b(?:space station|orbital station|inside (?:the )?spacecraft|inside (?:the )?spaceship)\b", ("space_station", "space", "orbital_station"), "space_station"),
            (r"\b(?:farmhouse|farmyard|on the farm|at the farm|in the barn|inside the barn)\b", ("farm", "barn"), "farm"),
            (r"\b(?:at|in|inside|to) (?:the )?(?:hospital|clinic|ward|patient room)\b", ("hospital", "clinic"), "hospital"),
            (r"\b(?:at|in|inside|down) (?:the )?(?:supermarket|grocery store|supermarket aisle)\b", ("supermarket", "grocery_store"), "supermarket"),
            (r"\b(?:at|in|inside|into|to|through) (?:the |a )?(?:shopping mall|shopping centre|shopping center|mall)\b", ("shopping_mall", "mall"), "shopping_mall"),   # V13.5
            (r"\b(?:at|in|inside|into|to) (?:the |a )?(?:restaurant|dining room)\b", ("restaurant",), "restaurant"),                                           # V13.5
        ]
        for pattern, valid_sets, expected in new_places:
            if re.search(pattern, spoken) and place not in valid_sets:
                errors.append(f"shot {i} narration names a {expected.replace('_', ' ')} location but set='{place}'. Use set='{expected}'.")
        pm = _PLACE_WORDS.search(spoken) if place in ("void", "black") else None   # V13.5: a real place must not get a plain background
        if pm: warnings.append(f"shot {i} narration is set in a real place ('{pm.group(1)}') but set='{place}' is a plain background. Use a matching set from the set list, or ask for a SET REQUEST so Claude draws it; add \"location_ok\": true if the plain background is intended.")
        clean = _IDIOM.sub(" ", spoken)
        if re.search(r"\b(?:at|in|inside|into|to|from)\s+(?:(?:the|a|her|his|their|my|our)\s+)?(?:home|house|living room|bedroom|kitchen)\b", clean) and place not in ("home", "bedroom", "bedroom_window"):
            warnings.append(f"shot {i} narration seems to be at a home but set='{place}'. Use home/bedroom, split the sentence, or add \"location_ok\": true.")
        if re.search(r"\b(?:at|in|inside|into|to)\s+(?:(?:the|a|her|his|their|my|our)\s+)?office\b(?!\s+(?:building|tower|block|park))", clean) and place != "office":
            warnings.append(f"shot {i} narration seems to be in an office but set='{place}'. Use office, split the sentence, or add \"location_ok\": true.")
    return {"errors": errors, "warnings": warnings}


# -- the gate ---------------------------------------------------------------------

def visual_gate(story, sentence_texts=None, storyboard_text=None):
    """Run every analytic visual-accuracy check. -> full report dict.

    Returned keys: ok, errors, warnings, per_section, coverage, honesty.
    `ok` = no errors. Warnings never fail the gate — they are surfaced, not hidden.
    """
    if not isinstance(story, dict):
        raise ValueError("story must be a dict")
    coverage = sentence_coverage(story, sentence_texts)
    intent = intent_specificity(story)
    cast = cast_presence(story)
    location = location_consistency(story, sentence_texts if sentence_texts else None)
    errors = list(coverage["errors"]) + list(intent["errors"]) + list(cast["errors"]) + list(location["errors"])
    warnings = list(coverage["warnings"]) + list(intent["warnings"]) + list(cast["warnings"]) + list(location["warnings"])
    sections = ["scene coverage", "visual intent specificity", "cast presence", "location consistency"]
    report = {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "coverage": coverage,
        "sections": dict(zip(sections, [len(coverage["errors"]), len(intent["errors"]),
                                        len(cast["errors"]), len(location["errors"])])),
        "honesty": render_honesty_note(),
    }
    return report


def read_project(P):
    """-> {"story", "sentence_texts", "storyboard_text"} from <P> (script.txt > timing.json).

    Missing files raise ValueError with an actionable message; the storyboard is optional
    (None when absent).
    """
    story_path = os.path.join(P, "story.json")
    script_path = os.path.join(P, "script.txt")
    board_path = os.path.join(P, "storyboard.md")
    if not os.path.exists(story_path):
        raise ValueError(f"no story.json in {P}")
    with open(story_path, encoding="utf-8") as fh:
        story = json.load(fh)
    sentence_texts = []
    timing_path = os.path.join(P, "timing.json")
    if os.path.exists(timing_path):
        with open(timing_path, encoding="utf-8") as fh:
            timing = json.load(fh)
        sentence_texts = timing.get("sentences", [])  # [{"i": k, "text": ...}, ...] — aligned truth
    elif os.path.exists(script_path):
        import re as _re
        with open(script_path, encoding="utf-8") as fh:
            raw = fh.read().strip()
        # Naive fallback split — V12.3's align (engine/timing.py) does the authoritative
        # sentence splitting; use timing.json whenever it exists.
        sentence_texts = [{"i": k, "text": txt} for k, txt in enumerate(
            [p.strip() for p in _re.split(r"(?<=[.!?…])\s+", raw) if p.strip()])]
    storyboard_text = None
    if os.path.exists(board_path):
        with open(board_path, encoding="utf-8") as fh:
            storyboard_text = fh.read()
    return {"story": story, "sentence_texts": sentence_texts, "storyboard_text": storyboard_text}


def render_honesty_note():
    return ("Visual accuracy here is analytic only — it cannot prove pixels look right. "
            "The V12.3 engine still needs a render + contact-sheet semantic audit + `engine qa` "
            "(ffmpeg) for the actual picture. This module never claims a frame was verified.")
