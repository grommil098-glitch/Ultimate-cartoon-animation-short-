#!/usr/bin/env python3
"""Regenerate handoff/vocab.json from the real engine source (the list of names the renderer accepts).
Run after any engine change:  python3 scripts/build_vocab.py   (needs skia-python installed to import the engine)."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from engine import kit, props, sets, shots, actor_motion, audio
src = open(os.path.join(ROOT, "engine", "kit.py"), encoding="utf-8").read()
v = dict(
    sets=sorted(sets.SETS), kinds=sorted(shots.KINDS), icons=sorted(props.ICONS), prop_aliases=sorted(props.ALIASES),
    emotions=sorted(kit.EMOTIONS), poses=sorted(kit.POSES), skins=sorted(kit.SKINS), action_types=sorted(actor_motion.ACTION_TYPES),
    sfx=sorted(set(audio.SFX_ALIASES) | set(audio.SFX_ALIASES.values()) | {"pop", "paper", "scribble", "boom", "shutter", "step"}),
    moods=sorted(audio.MOODS) if hasattr(audio, "MOODS") else ["bittersweet", "calm", "dramatic", "mystery", "playful", "tense", "upbeat", "uplifting"],
    mood_aliases=sorted(audio.MOOD_ALIASES),
    outfits=["suit", "hoodie", "tshirt", "sweater", "dress"], hairs=["short", "slick", "bun", "long", "curly", "bald", "none"], hats=["fedora", "cap"],
    motions=["launch", "fly", "fall", "slide", "bounce", "shake", "pulse", "sway", "float"],  # V13.4: sway and float exist since V12.2
    # whole-word patterns copied from engine/render.py (strict_object_match); regenerate if that table changes
    high_value_objects={"rocket": [r"\brocket(?:ship)?s?\b"], "spaceship": [r"\bspace ?ship(?:s)?\b", r"\bspacecraft\b", r"\bufo\b"],
                        "chicken": [r"\bchickens?\b", r"\bhens?\b"], "water_bottle": [r"\bwater bottles?\b"], "backpack": [r"\bbackpacks?\b"],
                        "school_bus": [r"\bschool buses\b", r"\bschool bus\b"], "hospital_bed": [r"\bhospital beds?\b"], "pig": [r"\bpigs?\b", r"\bpiglets?\b", r"\bhogs?\b"]},
)
v["sfx_extra"] = sorted(set(v["sfx"]) - {"whoosh", "thud", "ding", "tick", "crash", "shimmer", "sting", "pop", "paper", "scribble", "boom", "shutter"})  # V13.4: accepted aliases shown to ChatGPT
out = os.path.join(ROOT, "handoff", "vocab.json"); os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump(v, open(out, "w"), indent=1); print("wrote", out, {k: len(x) for k, x in v.items() if isinstance(x, list)})
