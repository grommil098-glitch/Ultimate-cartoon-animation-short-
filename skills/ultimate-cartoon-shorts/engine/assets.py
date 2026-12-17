"""ULTIMATE CARTOON SHORTS ENGINE V13 — script-driven asset analysis and discovery.

Pure Python (no Skia, no ffmpeg): the analytic core of the V13 dynamic asset system.

  analyze_story(story, category_id=None, mode_id=None)
      -> [asset requirement dicts] required by the approved story, one per asset
  library_summary()   -> {"environments": [...], "props": [...], ...} (inventory of the
                           V12.3 engine, not a renderer import)
  check_requirements(requirements) -> [{"id", "status", "detail"}]
      -> "existing" (reuse the V12.3 asset), "needs-generation" (new asset, report honestly),
         "unsupported" (cannot be produced by the current library; do not substitute)
  validate_asset_list(story, requirements) -> [{"id", "error"}]

Design rules (Category 6, V13 Phase 4):
  - Generate only what the approved story needs; never a 22-prop dump.
  - Reuse existing library assets where they meet the visual requirements; never reuse on
    filename similarity alone.
  - An asset description alone does not prove renderability — the renderer must be told,
    and every requirement says whether it is verified as drawable (never true here).
"""
from __future__ import annotations

import copy
from typing import Iterable

ASSET_TYPES = ("character", "environment", "prop", "vehicle", "educational", "effect")

ASSET_STATUS = ("existing", "needs-modification", "needs-generation", "unsupported")

# ---------------------------------------------------------------------------
# Existing asset library inventory (from the V12.3 engine, verified by audit).
# The runtime library is engine/sets.py (SETS), engine/props.py (ICONS),
# engine/kit.py (POSES/EMOTIONS/SKINS/make_look) and engine/actor_motion.py
# (ACTION_TYPES). This inventory is intentionally static so analysis works
# without skia-python; scripts/selftest_v13.py cross-checks it against the
# documented sets.
# ---------------------------------------------------------------------------

EXISTING_ENVIRONMENTS = {
    # canonical sets (V12.3) + documented aliases (verified from engine/sets.py SETS)
    "office":        {"appearance": "office with desks, window, documents", "actions": []},
    "home":          {"appearance": "domestic interior, sofa, table", "actions": []},
    "bedroom":       {"appearance": "bedroom with bed and window", "actions": []},
    "bedroom_window": {"appearance": "bedroom window with school outside", "actions": []},
    "street":        {"appearance": "street with buildings and sky", "actions": []},
    "skyline":       {"appearance": "city skyline, ground level", "actions": []},
    "board":         {"appearance": "chalkboard / text board", "actions": []},
    "table":         {"appearance": "table with documents", "actions": []},
    "classroom":     {"appearance": "school classroom with desks and board", "actions": []},
    "school":        {"appearance": "school (alias of classroom)", "actions": []},
    "school_exterior": {"appearance": "school building, gate, bus", "actions": []},
    "space_station": {"appearance": "space station interior, planets outside", "actions": []},
    "space":         {"appearance": "space station interior, planets outside", "actions": []},
    "orbital_station": {"appearance": "space station interior, planets outside", "actions": []},
    "farm":          {"appearance": "farm, barn, chickens, fields", "actions": []},
    "barn":          {"appearance": "farm, barn, chickens, fields", "actions": []},
    "hospital":      {"appearance": "hospital interior with beds", "actions": []},
    "clinic":        {"appearance": "hospital interior with beds", "actions": []},
    "supermarket":   {"appearance": "supermarket with shelves and produce", "actions": []},
    "grocery_store":  {"appearance": "supermarket with shelves and produce", "actions": []},
    "shopping_mall":  {"appearance": "indoor shopping mall with skylit atrium, shop fronts, balcony, escalator and tiled floor", "actions": []},
    "mall":           {"appearance": "indoor shopping mall with skylit atrium, shop fronts, balcony, escalator and tiled floor", "actions": []},
    "restaurant":     {"appearance": "restaurant interior with set tables, chairs, open kitchen pass, menu board and pendant lamps", "actions": []},
    "void":          {"appearance": "black void for silent cards", "actions": []},
    "black":         {"appearance": "black screen for silent cards", "actions": []},
    "map":           {"appearance": "illustrated map for travel/location shots", "actions": []},
}

EXISTING_PROPS = {
    # core V9/V10/V11 icons + V12.3 additions (the drawing library)
    "bulb": "yellow bulb, spotlight", "brain": "brain with folds", "clock": "clock",
    "moneybag": "money bag", "coins": "coin stack", "house": "home icon", "trophy": "trophy",
    "heart": "heart", "lock": "lock", "hourglass": "hourglass", "warning": "warning triangle",
    "laptop": "laptop", "gift": "gift box", "book": "book", "phone": "phone",
    "chart_up": "chart up", "chart_down": "chart down", "calendar": "calendar",
    "target": "target", "car": "car", "money": "money stack", "marshmallow": "marshmallow",
    "shopping": "shopping cart", "rocket": "rocket", "spaceship": "spaceship",
    "chicken": "chicken", "water_bottle": "water bottle", "backpack": "backpack",
    "school_bus": "school bus", "hospital_bed": "hospital bed", "pig": "pink cartoon pig (V13.2)",
}

VEHICLE_PROPS = {"rocket", "spaceship", "car"}         # classified as vehicles (not plain props)

EXISTING_ACTIONS = (
    "run", "walk_to", "move_to", "step_back", "jump", "tremble",
    "fade", "materialize", "merge_into",
    "sit", "stand", "turn",   # V13.7
)

EXISTING_POSES = 25       # V13.7: 17 + reach, reach_left, reach_low, reach_up, clap, open_hands, fist_pump, cheer
EXISTING_EMOTIONS = 21    # V13.7: 16 + grin, determined, scared, skeptical, relieved

# Educational-diagram needs per storytelling mode (V13 — NOT in the V12.3 library)
EDU_NEED_FOR_MODE = {
    "how-it-works": ["machine cutaway", "process explainer"],
    "top-5-countdown": ["countdown graphics"],
    "timeline-story": ["timeline"],
    "versus-comparison": ["comparison graphic"],
    "myth-vs-fact": ["myth vs fact graphic"],
    "mystery-reveal": ["reveal diagram"],
    "what-if-scenario": ["rule diagram"],
}

# Props that require `motion` cues to act (existence check catches the mismatch)
PROP_MOTION = ("launch", "fly", "fall", "slide", "bounce", "shake", "pulse")


def library_summary():
    """-> the existing library as a readable summary dict (no skia import)."""
    return {
        "environments": sorted(EXISTING_ENVIRONMENTS),
        "props": sorted(EXISTING_PROPS),
        "actions": list(EXISTING_ACTIONS),
        "POSES": EXISTING_POSES,
        "EMOTIONS": EXISTING_EMOTIONS,
        "use_existing_card": "characters are cast + POSES + EMOTIONS; no separate character drawing library",
    }


def _requirement(asset_id, name, asset_type, purpose, appearance, actions, scenes, priority, reuse_existing, status=None):
    return {
        "id": asset_id,
        "name": name,
        "type": asset_type,
        "purpose": purpose,
        "appearance": appearance,
        "actions": list(actions or []),
        "scenes": sorted(set(s for s in scenes if s is not None)),
        "priority": priority,
        "reuse": reuse_existing,
        "status": status or ("existing" if reuse_existing else "needs-generation"),
        "renderverified": False,
    }


def _cast_requirements(story):
    cast = story.get("cast", {}) or {}
    shots = story.get("shots", []) or []
    req = {}
    for char_id in cast:
        shot_idx = [i for i, sh in enumerate(shots)
                    if any(d.get("id") == char_id for d in (sh.get("chars") or []))
                    or sh.get("who") == char_id]
        req[char_id] = _requirement(
            asset_id=f"character:{char_id}",
            name=f"character: {char_id}",
            asset_type="character",
            purpose=f"appears in {len(shot_idx)} shot(s)",
            appearance=str(cast[char_id].get("outfit", "?")).replace("_", " ") +
                       (f", {cast[char_id].get('color')}" if cast[char_id].get("color") else ""),
            actions=[],
            scenes=shot_idx,
            priority=0,
            reuse_existing="cast system",
        )
    # any character named by a shot but missing from cast (validation error, not silent)
    return req


def _environment_requirements(story):
    req = {}
    shots = story.get("shots", []) or []
    for i, sh in enumerate(shots):
        set_name = str(sh.get("set") or "").strip().lower().replace("-", "_").replace(" ", "_")
        if not set_name:
            continue
        existing = set_name in EXISTING_ENVIRONMENTS
        req.setdefault(set_name, _requirement(
            asset_id=f"environment:{set_name}",
            name=f"environment: {set_name}",
            asset_type="environment",
            purpose="background of shot(s)",
            appearance=(EXISTING_ENVIRONMENTS.get(set_name) or {}).get("appearance", "unknown — needs generation"),
            actions=list((EXISTING_ENVIRONMENTS.get(set_name) or {}).get("actions", [])),
            scenes=[],
            priority=0,
            reuse_existing=set_name if existing else None,
            status="existing" if existing else "needs-generation",
        ))
        req[set_name]["scenes"] = sorted(set(req[set_name]["scenes"] + [i]))
    return req


def _prop_requirements(story):
    req = {}
    shots = story.get("shots", []) or []
    for i, sh in enumerate(shots):
        props = []
        for p in sh.get("props", []) or []:
            icon = p.get("icon")
            if icon:
                props.append(("icon", icon, p))
        # V12.3 icon-kind shots: top-level "icon" (main icon) and "icons" list entries carry
        # the same V9 icon vocabulary (name=...). These are drawn, not environment-only, so
        # they count as prop requirements (priority 1) unless required_props makes them required.
        if sh.get("icon"):
            icon = str(sh["icon"]).strip()
            if icon:
                props.append(("drawn", icon, None))
        for it in sh.get("icons", []) or []:
            icon = it.get("name") if isinstance(it, dict) else None
            if icon:
                props.append(("drawn", str(icon).strip(), it))
        for rp in sh.get("required_props", []) or []:
            props.append(("required_prop", rp, None))
        for kind, icon, _ in props:
            name = icon.strip().lower().replace("-", "_").replace(" ", "_")
            vehicle = name in VEHICLE_PROPS
            if name in req and kind == "required_prop" and req[name]["priority"] != 0:
                req[name]["priority"] = 0  # required prop: never let drawn-prop priority hide it
            req.setdefault(name, _requirement(
                asset_id=f"{'vehicle' if vehicle else 'prop'}:{name}",
                name=f"{'vehicle' if vehicle else 'prop'}: {name}",
                asset_type="vehicle" if vehicle else "prop",
                purpose="required prop",
                appearance=EXISTING_PROPS.get(name, "unknown — needs generation"),
                actions=list(PROP_MOTION) if name in EXISTING_PROPS else [],
                scenes=[],
                priority=0 if kind == "required_prop" else 1,
                reuse_existing=name if name in EXISTING_PROPS else None,
                status="existing" if name in EXISTING_PROPS else "needs-generation",
            ))
            req[name]["scenes"] = sorted(set(req[name]["scenes"] + [i]))
    return req


def _action_requirements(story):
    req = {}
    shots = story.get("shots", []) or []
    for i, sh in enumerate(shots):
        actors = list(sh.get("chars", []) or [])
        if sh.get("who") and sh.get("actions"):
            actors.append({"id": sh.get("who"), "actions": sh.get("actions", [])})
        for actor in actors:
            for a in actor.get("actions", []) or []:
                atype = a.get("type")
                if not atype:
                    continue
                if atype not in EXISTING_ACTIONS:
                    req.setdefault(atype, _requirement(
                        asset_id=f"action:{atype}",
                        name=f"action: {atype}",
                        asset_type="effect",
                        purpose="unsupported action",
                        appearance="unknown",
                        actions=[atype],
                        scenes=[],
                        priority=0,
                        reuse_existing=None,
                        status="unsupported",
                    ))
                else:
                    req.setdefault(atype, _requirement(
                        asset_id=f"action:{atype}",
                        name=f"action: {atype}",
                        asset_type="effect",
                        purpose="timed character action",
                        appearance=f"character motion ({atype})",
                        actions=[atype],
                        scenes=[],
                        priority=1,
                        reuse_existing=atype,
                        status="existing",
                    ))
                req[atype]["scenes"] = sorted(set(req[atype]["scenes"] + [i]))
    return req


def _educational_requirements(story, mode_id):
    req = {}
    if mode_id not in EDU_NEED_FOR_MODE:
        return req
    shots = story.get("shots", []) or []
    needs = EDU_NEED_FOR_MODE[mode_id]
    for j, need in enumerate(needs):
        slug = need.replace(" ", "-")
        req[need] = _requirement(
            asset_id=f"educational:{slug}",
            name=f"educational: {need}",
            asset_type="educational",
            purpose=f"required by mode '{mode_id}'",
            appearance=f"a clear visual for '{need}' (not yet in the V12.3 library)",
            actions=[],
            scenes=list(range(len(shots))),
            priority=2,
            reuse_existing=None,
            status="needs-generation",
        )
    return req


def analyze_story(story, category_id=None, mode_id=None, scenes=None):
    """-> [asset requirement dicts] for the story (idempotent, no duplicates).

    Priority 0 = required (cast, sets, required props, unsupported actions).
    Priority 1 = important (props drawn in shots, supported actions).
    Priority 2 = nice-to-have (educational needs).
    """
    if not isinstance(story, dict):
        raise ValueError("story must be a dict")
    requirements = {}
    for d in _cast_requirements(story).values():
        requirements[d["id"]] = d
    for d in _environment_requirements(story).values():
        requirements[d["id"]] = d
    for d in _prop_requirements(story).values():
        requirements[d["id"]] = d
    for d in _action_requirements(story).values():
        requirements[d["id"]] = d
    for d in _educational_requirements(story, mode_id).values():
        requirements[d["id"]] = d

    if scenes is not None:
        keep = set(scenes)
        requirements = {k: v for k, v in requirements.items()
                        if any(s in keep for s in v["scenes"])}
    return sorted(requirements.values(), key=lambda d: (d["priority"], d["id"]))


def check_requirements(requirements):
    """-> [{"id", "status", "detail"}] — the asset lifecycle verdict per requirement."""
    out = []
    for r in requirements:
        status = r["status"]
        if status == "existing":
            out.append({"id": r["id"], "status": "existing", "detail": f"reuses '{r['reuse']}'"})
        elif status == "needs-modification":
            out.append({"id": r["id"], "status": "needs-modification", "detail": "library asset exists but does not meet the story's requirements"})
        elif status == "unsupported":
            out.append({"id": r["id"], "status": "unsupported", "detail": "cannot be produced by the current library; report it, do not substitute"})
        else:
            out.append({"id": r["id"], "status": "needs-generation", "detail": "not in the V12.3 library; needs generation"})
    return out


def validate_asset_list(story, requirements):
    """-> [{"id", "error"}] — catches missing/duplicate/inconsistent requirements."""
    errors = []
    seen = {}
    for r in requirements:
        if r["id"] in seen:
            errors.append({"id": r["id"], "error": "duplicate asset id"})
        seen[r["id"]] = r
        if r["type"] not in ASSET_TYPES:
            errors.append({"id": r["id"], "error": f"unknown asset type '{r['type']}'"})
        if not r.get("name") or not r.get("purpose") or not r.get("appearance"):
            errors.append({"id": r["id"], "error": "missing required metadata (name/purpose/appearance)"})
    cast = story.get("cast", {}) or {}
    valid_cast = set(cast)
    for r in requirements:
        if r["type"] == "character" and r["id"].split(":", 1)[1] not in valid_cast:
            errors.append({"id": r["id"], "error": "character is not in the story's cast"})
        if r["type"] == "environment" and not r["scenes"]:
            errors.append({"id": r["id"], "error": "environment requirement has no scenes"})
    return errors


def missing_assets(requirements):
    """-> [requirements] that are NOT reusable as-is (generation or unsupported)."""
    return [r for r in requirements if r["status"] in ("needs-generation", "needs-modification", "unsupported")]


def render_honesty_note():
    return ("Asset validity is analytic only — the renderer must still load and draw each asset. "
            "A requirement being 'existing' means reuse is possible, not that the picture has been inspected. "
            "V12.3 rendering is not run in this sandbox (no skia-python/ffmpeg).")
