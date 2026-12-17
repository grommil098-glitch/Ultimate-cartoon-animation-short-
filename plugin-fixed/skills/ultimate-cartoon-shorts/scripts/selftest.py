#!/usr/bin/env python3
"""Offline structural and character-action tests. Does not require Skia or render video."""
from __future__ import annotations
import ast
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def check(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FAIL: {message}")
    print(f"PASS: {message}")


def main() -> None:
    py_files = sorted((ROOT / "engine").glob("*.py"))
    for path in py_files:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    check(bool(py_files), "engine Python files parse successfully")

    from engine.timing import sentences
    from engine.actor_motion import evaluate_actions, validate_actor_actions

    demo = ROOT / "examples" / "v9-rocket-demo"
    rocket_story = json.loads((demo / "story.json").read_text(encoding="utf-8"))
    rocket_narration = sentences((demo / "script.txt").read_text(encoding="utf-8"))
    check(len(rocket_narration) == 5, "carried-forward rocket demo narration has five sentences")
    check(rocket_story.get("strict_object_match") is True, "rocket demo enables strict object matching")
    check("captions" not in rocket_story, "V12.2: the rocket demo has no narration captions setting")
    launch = next((shot for shot in rocket_story["shots"] if any(p.get("motion") == "launch" for p in shot.get("props", []))), None)
    rocket_prop = next((p for p in launch.get("props", []) if p.get("icon") == "rocket"), None) if launch else None
    check(bool(rocket_prop) and "rocket" in launch.get("required_props", []), "rocket demo draws and requires the exact rocket object")

    props_src = (ROOT / "engine" / "props.py").read_text(encoding="utf-8")
    sets_src = (ROOT / "engine" / "sets.py").read_text(encoding="utf-8")
    render_src = (ROOT / "engine" / "render.py").read_text(encoding="utf-8")
    kit_src = (ROOT / "engine" / "kit.py").read_text(encoding="utf-8")
    for prop in ("rocket", "spaceship", "chicken", "water_bottle", "backpack", "school_bus", "hospital_bed"):
        check(f"{prop}=ic_{prop}" in props_src or f"{prop}: ic_{prop}" in props_src, f"{prop} prop is registered")
    for place in ("space_station", "farm", "hospital", "supermarket", "bedroom_window"):
        check(f"{place}=set_{place}" in sets_src or f"{place}: set_{place}" in sets_src, f"{place} environment is registered")
    check("strict_object_match" in render_src and "required_props" in render_src, "renderer validates exact required objects")
    check("VIEW_W = H * 9 / 16" in kit_src, "portrait viewport uses the correct 9:16 design-space crop")

    clone_dir = ROOT / "examples" / "v10-clone-action-demo"
    clone_story = json.loads((clone_dir / "story.json").read_text(encoding="utf-8"))
    clone_sentences = sentences((clone_dir / "script.txt").read_text(encoding="utf-8"))
    check(len(clone_sentences) == 15, "clone demo has 15 narration sentences")
    check(len(clone_story["shots"]) == 15, "clone demo maps one shot to each narration sentence")
    covered = []
    for shot in clone_story["shots"]:
        span = shot.get("s")
        if isinstance(span, int): covered.append(span)
        elif isinstance(span, list) and span: covered.extend(range(span[0], span[-1] + 1))
        check(bool(shot.get("visual_intent")), f"clone demo shot {span} has a concrete visual intent")
    check(covered == list(range(15)), "clone demo covers every sentence exactly once and in order")
    clone_timing = {"sentences": [{"i": i, "text": sent} for i, sent in enumerate(clone_sentences)]}
    check(validate_actor_actions(clone_story, clone_timing) == [], "clone demo actor-action schema and exact narration cues validate")
    invalid_action_story = {"cast": {"noah": {}}, "shots": [{"s": [0], "chars": [{"id": "noah", "actions": [{"type": "run", "to_x": 500}]}]}]}
    check(bool(validate_actor_actions(invalid_action_story)), "invalid/missing action cues are rejected before rendering")

    cues_ok = True
    for shot in clone_story["shots"]:
        si = shot["s"][0]
        sentence = clone_sentences[si].lower()
        actor_specs = list(shot.get("chars", []))
        if shot.get("who") and shot.get("actions"):
            actor_specs.append({"id": shot["who"], "actions": shot["actions"]})
        for actor in actor_specs:
            for action in actor.get("actions", []):
                cue = str(action.get("at", "")).lower()
                if cue and cue not in sentence:
                    print(f"FAIL: action cue {cue!r} is not present in sentence {si}")
                    cues_ok = False
    check(cues_ok, "all demo actor-action cues occur in their assigned narration sentence")

    run = [{"type": "run", "_t": 0.0, "duration": 2.0, "to_x": 100.0}]
    mid_run = evaluate_actions(run, 1.0, 0.0, 0.0)
    end_run = evaluate_actions(run, 2.0, 0.0, 0.0)
    check(mid_run["running"] and abs(mid_run["x"] - 50.0) < 1e-6, "run action moves and activates running gait at mid-cue")
    check(not end_run["running"] and abs(end_run["x"] - 100.0) < 1e-6, "run action ends at its destination")

    fade = [{"type": "fade", "_t": 0.0, "duration": 1.0, "to_alpha": 0.2}]
    check(abs(evaluate_actions(fade, .5, 0, 0)["alpha"] - .6) < .02, "fade smoothly reduces character opacity")
    materialize = [{"type": "materialize", "_t": 0.0, "duration": 1.0, "from_alpha": .2, "to_alpha": 1.0}]
    check(abs(evaluate_actions(materialize, .5, 0, 0, alpha=.2)["alpha"] - .6) < .02, "materialize smoothly restores character opacity")
    tremble = [{"type": "tremble", "_t": 0.0, "duration": 1.0, "amount": 8, "rate": 20}]
    check(abs(evaluate_actions(tremble, .25, 0, 0)["tremble_x"]) > .1, "tremble creates visible character movement")
    merge = [{"type": "merge_into", "_t": 0.0, "duration": 1.0, "target": "noah"}]
    merged = evaluate_actions(merge, .5, 100, 0, target_position=lambda _cid: (0, 0))
    check(merged["x"] < 100 and 0 < merged["alpha"] < 1, "merge action moves toward target while fading")

    shots_src = (ROOT / "engine" / "shots.py").read_text(encoding="utf-8")
    check("evaluate_actions" in shots_src and "saveLayer(None, paint)" in shots_src, "renderer applies timed character movement and opacity layers")
    print("\nV10 offline self-test complete. It does not replace visual review or a real MP4 render.")
    import subprocess
    print("\nRunning V11 regression tests...")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "selftest_v11.py")])
    if r.returncode != 0: raise SystemExit("FAIL: V11 regression tests failed")
    print("\nRunning V12 regression tests...")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "selftest_v12.py")])
    if r.returncode != 0: raise SystemExit("FAIL: V12 regression tests failed")
    print("\nRunning V12.3 gate tests...")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "selftest_v12_3.py")])
    if r.returncode != 0: raise SystemExit("FAIL: V12.3 gate tests failed")
    print("\nRunning V12.2 regression tests...")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "selftest_v12_2.py")])
    if r.returncode != 0: raise SystemExit("FAIL: V12.2 regression tests failed")
    print("\nRunning V12.1 regression tests...")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "selftest_v12_1.py")])
    if r.returncode != 0: raise SystemExit("FAIL: V12.1 regression tests failed")
    print("\nRunning V13 foundation tests...")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "selftest_v13.py")])
    if r.returncode != 0: raise SystemExit("FAIL: V13 foundation tests failed")
    print("\nRunning V13.4 preflight tests...")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "selftest_v13_4.py")])
    if r.returncode != 0: raise SystemExit("FAIL: V13.4 preflight tests failed")
    print("\nRunning V13.5 portrait-fit tests...")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "selftest_v13_5.py")])
    if r.returncode != 0: raise SystemExit("FAIL: V13.5 portrait-fit tests failed")


if __name__ == "__main__":
    main()
