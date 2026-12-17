#!/usr/bin/env python3
"""Tests for the project-local prop request tooling (V13.3). Needs skia-python. Runs everything in subprocesses so the engine's global prop table stays clean."""
import json, os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1; print("PASS:", name)
    else: fail += 1; print("FAIL:", name)
def run(*a): return subprocess.run([sys.executable, *a], cwd=ROOT, capture_output=True, text=True)
T = tempfile.mkdtemp()
try:
    r = run("scripts/new_props.py", T, "--stub", "pig", "--desc", "dup"); check("existing prop name is refused", r.returncode == 2 and "already exists" in r.stdout)
    r = run("scripts/new_props.py", T, "--stub", "Bad Name"); check("non snake_case name is refused", r.returncode == 2)
    r = run("scripts/new_props.py", T, "--stub", "lantern", "--desc", "a hand lantern", "--alias", "lamp"); f = os.path.join(T, "props_custom.py")
    src = open(f).read(); check("stub file has the import header and the decorator", r.returncode == 0 and "from engine.props import prop" in src and '@prop("lantern"' in src and "pattern=r\"\\blanterns?\\b\"" in src)
    r = run("scripts/new_props.py", T, "--stub", "lantern"); check("duplicate custom stub is refused", r.returncode == 2)
    r = run("scripts/new_props.py", T); check("registration + preview render succeed", r.returncode == 0 and os.path.getsize(os.path.join(T, "prop_preview.png")) > 2000)
    man = json.load(open(os.path.join(T, "new_props.json")))["props"][0]; check("manifest lists name, alias and pattern", man["name"] == "lantern" and man["aliases"] == ["lamp"] and man["patterns"])
    check("NEW_PROPS.md names the prop", "lantern" in open(os.path.join(T, "NEW_PROPS.md")).read())
    code = ("import sys; sys.path.insert(0,'.'); from engine import props; props.load_project_props(sys.argv[1]);"
            "print('ICON' if 'lantern' in props.ICONS else 'NOICON', props.canonical_prop('lamp'), 'PAT' if 'lantern' in props.CUSTOM_PATTERNS else 'NOPAT')")
    out = run("-c", code, T).stdout; check("engine loads the project props, alias and strict-match pattern", "ICON lantern PAT" in out)
    open(os.path.join(T, "script.txt"), "w").write("A hand lantern glowed in the barn.\n")
    st = {"title": "t", "cast": {}, "shots": [{"kind": "wide", "s": [0], "set": "barn", "visual_intent": "Barn interior at night with a glowing hand lantern on a hook. No people.", "props": [{"icon": "lantern", "x": 960, "y": 700, "at": "lantern"}]}]}
    json.dump(st, open(os.path.join(T, "story.json"), "w")); r = run("scripts/import_handoff.py", T, "--check"); check("import check accepts the custom prop", "0 error" in r.stdout)
    os.remove(os.path.join(T, "new_props.json")); r = run("scripts/import_handoff.py", T, "--check"); check("without the manifest the custom prop is rejected", "does not exist in the engine" in r.stdout)
    # V13.5 prop scan: unknown prop names become a drafted prop_request.md; known/custom names do not
    T2 = tempfile.mkdtemp()
    try:
        open(os.path.join(T2, "script.txt"), "w").write("A runner held a laurel wreath.\n")
        json.dump({"title": "t", "cast": {}, "shots": [{"kind": "wide", "s": [0], "set": "barn", "visual_intent": "x", "props": [{"icon": "laurel_wreath", "x": 900, "y": 700}], "required_props": ["laurel_wreath", "pig"]}]}, open(os.path.join(T2, "story.json"), "w"))
        r = run("scripts/prop_scan.py", T2, "--write"); rq = open(os.path.join(T2, "prop_request.md")).read() if os.path.exists(os.path.join(T2, "prop_request.md")) else ""
        check("prop scan finds the missing prop, not the existing one", r.returncode == 1 and "laurel_wreath" in rq and "## 1. laurel_wreath" in rq and "pig" not in rq.split("## 1.")[1].split("##")[0].replace("laurel", ""))
        check("prop scan names the sentence and the narration words", "sentence(s) 0" in rq and "laurel wreath" in rq and rq.count("shot(s) 0, 0") == 0)
        r = run("scripts/prop_scan.py", T2, "--write"); check("an existing prop_request.md is never overwritten", os.path.exists(os.path.join(T2, "prop_request_auto.md")))
        r = run("scripts/import_handoff.py", T2); check("import check drafts a prop request when a prop is invented", "PROP REQUEST:" in r.stdout and "laurel_wreath" in r.stdout)
        run("scripts/new_props.py", T2, "--stub", "laurel_wreath", "--desc", "a laurel wreath"); run("scripts/new_props.py", T2)
        r = run("scripts/prop_scan.py", T2); check("once the prop exists the scan is clean", r.returncode == 0)
    finally: shutil.rmtree(T2, ignore_errors=True)
finally: shutil.rmtree(T, ignore_errors=True)
print(f"\nV13.3 prop-request tests: {ok} PASS, {fail} FAIL"); sys.exit(1 if fail else 0)
