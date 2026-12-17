#!/usr/bin/env python3
"""Check and import a ChatGPT hand-off into a project.   python3 scripts/import_handoff.py <P> [--from FILE] [--check]

<P> must contain script.txt (the approved narration). The story.json comes from ChatGPT: either already saved as
<P>/story.json (or story_from_chatgpt.json) or pasted into any text file and passed with --from (fences/prose around the
JSON are fine). The check needs no Skia, no ffmpeg and no voice. It validates every name against handoff/vocab.json (built
from the real engine), sentence coverage against script.txt, cues, cast, objects, and then runs the V13 visual gate and
asset analysis. Errors are printed as a numbered FIX LIST to paste back to ChatGPT. story.json is written only when
there are no errors. Analytic only: it never claims anything has been rendered."""
import argparse, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
V = json.load(open(os.path.join(ROOT, "handoff", "vocab.json"), encoding="utf-8"))
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
NEED_SET = {"wide", "dialogue", "closeup", "walk"}
ALIAS = dict(rocketship="rocket", space_rocket="rocket", ufo="spaceship", saucer="spaceship", water="water_bottle", bottle="water_bottle",
             bag="backpack", schoolbus="school_bus", bed="hospital_bed", hospitalbed="hospital_bed", hen="chicken")


def extract_json(text):
    t = text.strip()
    try: return json.loads(t)
    except ValueError: pass
    for m in re.finditer(r"```(?:json)?\s*(.*?)```", t, re.S):
        try: return json.loads(m.group(1))
        except ValueError: pass
    start = t.find("{")
    while start != -1:
        depth = 0; instr = False; esc = False
        for i in range(start, len(t)):
            c = t[i]
            if instr:
                if esc: esc = False
                elif c == "\\": esc = True
                elif c == '"': instr = False
            elif c == '"': instr = True
            elif c == "{": depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    chunk = t[start:i + 1]
                    for cand in (chunk, chunk.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")):
                        try: return json.loads(cand)
                        except ValueError: pass
                    break
        start = t.find("{", start + 1)
    return None


def split_sentences(text):
    try:
        from engine.timing import sentences
        return sentences(text), True
    except Exception:
        out = [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text.replace("\r", "")) if s.strip() and not s.strip().startswith("#")]
        return out, False


def srange(sh):
    s = sh.get("s")
    if s is None: return None
    if isinstance(s, int) and not isinstance(s, bool): return (s, s)   # V13.4: the engine accepts "s": 3 as well as "s": [3]
    return (s[0], s[-1]) if isinstance(s, list) and s else None


GRAPHIC = {"map", "table", "icon", "chart", "counter", "list", "title", "versus"}


def composition(shots, story, E, W):
    """Visual-variety gate (V13.2). A story made only of maps and documents is valid JSON but a bad video."""
    sp = [(i, sh) for i, sh in enumerate(shots) if isinstance(sh, dict) and sh.get("s") is not None and sh.get("kind") in V["kinds"]]
    n = len(sp)
    if n < 6: return
    has_char = lambda sh: bool(sh.get("chars") or sh.get("who") or sh.get("left") or sh.get("right") or sh.get("kind") == "crowd")
    kinds = {}
    for _, sh in sp: kinds[sh["kind"]] = kinds.get(sh["kind"], 0) + 1
    chars = sum(1 for _, sh in sp if has_char(sh)); gfx = sum(v for k, v in kinds.items() if k in GRAPHIC)
    if not story.get("allow_few_characters") and chars * 2 < n:
        E.append(f"composition: only {chars} of {n} shots show a character; at least half must (use wide/dialogue/closeup shots with the cast; maps, documents and icon cards are accents). Do not drop the characters from the idea card")
    top, cnt = max(kinds.items(), key=lambda kv: kv[1])
    if cnt > 0.4 * n:   # V13.4: only a graphic kind is a blocking error. The V12.1 camera demo (12 wides of 15, every one with actors, cues and its own camera) rendered fine
        msg = f"composition: {cnt} of {n} shots are '{top}' (max 40% of one kind)"
        (E if top in GRAPHIC else W).append(msg + ("; vary the shot types" if top in GRAPHIC else "; alternate with closeups, dialogue and walk shots, and give each wide its own cued action and camera move"))
    if gfx > 0.6 * n: E.append(f"composition: {gfx} of {n} shots are graphic cards (map/table/icon/chart/counter/list/title/versus); keep them to about 40% and tell the story with characters in places")
    elif gfx > 0.4 * n: W.append(f"composition: {gfx} of {n} shots are graphic cards (map/table/icon/chart/counter/list/title/versus); fine for a data-heavy explainer, otherwise use more character shots")
    if n >= 12 and len(kinds) < 4: W.append(f"composition: only {len(kinds)} different shot kinds in {n} shots; use at least 4 (closeup reaction, dialogue, walk, a detail shot)")
    run = 0
    for i, sh in sp:
        run = 0 if has_char(sh) else run + 1
        if run == 3: E.append(f"composition: shots {i - 2}-{i} in a row show no character; put a character shot at least every third shot")
    prev, run = None, 0
    for i, sh in sp:
        run = run + 1 if sh["kind"] == prev else 1; prev = sh["kind"]
        if run == 3: (E if sh["kind"] in GRAPHIC else W).append(f"composition: shots {i - 2}-{i} are all '{sh['kind']}'; no more than two of the same kind in a row")
    sets_used = {sh.get("set") for _, sh in sp if sh.get("set")}
    if n >= 12 and len(sets_used) < 3: W.append(f"composition: only {len(sets_used)} different set(s) in {n} shots; more places make the story easier to follow")
    unused = [c for c in (story.get("cast") or {}) if not any(c in json.dumps(sh) for _, sh in sp)]
    if unused: E.append(f"composition: cast member(s) {', '.join(unused)} are defined but never appear in any shot")
    for i, sh in sp:
        if sh["kind"] == "map" and len(sh.get("places") or []) >= 2 and "vehicle" not in sh:
            E.append(f"shot {i}: a map with 2+ places draws a TRAIN by default; set \"vehicle\" to ship, plane, car, train or \"none\" to match the narration")


def check(story, sents):
    E, W = [], []
    e = lambda m: E.append(m); w = lambda m: W.append(m)
    if not isinstance(story, dict): return ["story.json is not a JSON object"], []
    for k in ("title", "cast", "shots"):
        if k not in story: e(f"missing top-level key '{k}'")
    if "captions" in story: e("'captions' was removed in V12.2 (no narration captions); delete it")
    title = story.get("title")
    if not isinstance(title, str) or not title.strip(): e("'title' must be a non-empty string")
    mood = story.get("mood", "mystery")
    if mood not in V["moods"] and mood not in V["mood_aliases"]: w(f"mood '{mood}' unknown; use one of {', '.join(V['moods'])}")
    cast = story.get("cast") if isinstance(story.get("cast"), dict) else {}
    shots = story.get("shots") if isinstance(story.get("shots"), list) else []
    if not cast: w("cast is empty (only icon/map/chart/counter/title shots can work without characters)")
    for cid, c in cast.items():
        if not isinstance(c, dict): e(f"cast '{cid}' must be an object"); continue
        sk = c.get("skin", "light")
        if sk not in V["skins"] and not HEX.match(str(sk)): e(f"cast '{cid}': skin '{sk}' invalid (use {', '.join(V['skins'])} or #RRGGBB)")
        if c.get("outfit", "suit") not in V["outfits"]: e(f"cast '{cid}': outfit '{c.get('outfit')}' invalid (use {', '.join(V['outfits'])})")
        if c.get("hair", "short") not in V["hairs"]: e(f"cast '{cid}': hair '{c.get('hair')}' invalid (use {', '.join(V['hairs'])})")
        if c.get("hat") is not None and c["hat"] not in V["hats"]: e(f"cast '{cid}': hat '{c['hat']}' invalid (use fedora or cap)")
        for k in ("color", "hair_col", "hat_col", "shirt"):
            if k in c and not HEX.match(str(c[k])): e(f"cast '{cid}': {k} must be #RRGGBB")
    allowed_icons = set(V["icons"]) | set(V["prop_aliases"])
    ids = set(cast)

    def cid(x, where):
        if x is not None and x not in ids: e(f"{where}: character '{x}' is not in cast")

    def emo_pose(d, where):
        if d.get("emotion") is not None and d["emotion"] not in V["emotions"]: e(f"{where}: emotion '{d['emotion']}' invalid (use {', '.join(V['emotions'])})")
        if d.get("pose") is not None and d["pose"] not in V["poses"]: e(f"{where}: pose '{d['pose']}' invalid (use {', '.join(V['poses'])})")

    def actions(lst, where, text):
        # V13.4: types, durations, cues and merge targets are checked by engine.actor_motion.validate_actor_actions (see engine/preflight.py)
        for a in lst or []:
            if isinstance(a, dict) and a.get("type") == "merge_into": cid(a.get("target"), where + " merge_into target")

    spans = []; prev_end = -1
    for i, sh in enumerate(shots):
        wh = f"shot {i}"
        if not isinstance(sh, dict): e(f"{wh}: must be an object"); continue
        kind = sh.get("kind")
        if kind not in V["kinds"]:
            hint = ("; 'polaroid' is NOT a shot kind: it is a key on an ordinary wide or closeup shot, e.g. \"kind\": \"closeup\", \"who\": \"mia\", \"polaroid\": {\"at\": \"last key word\", \"who\": \"mia\"} "
                    "(the engine stops at an unknown kind)") if kind == "polaroid" else ""
            e(f"{wh}: kind '{kind}' invalid (use {', '.join(V['kinds'])}){hint}"); continue
        r = srange(sh)
        text = ""
        if r is None:
            if kind != "title": w(f"{wh}: silent {kind} shot; silent shots are only meant for 'title' chapter cards")
        else:
            a, b = r
            if not all(isinstance(x, int) for x in (a, b)) or a > b: e(f"{wh}: 's' must be [first] or [first, last] integers"); continue
            if a != prev_end + 1: e(f"{wh}: starts at sentence {a} but the previous shot ended at {prev_end}; every sentence must be covered once, in order")
            prev_end = b; spans.append((a, b))
            if b >= len(sents): e(f"{wh}: sentence {b} does not exist (script.txt has {len(sents)} sentences, 0-{len(sents) - 1})")
            text = " ".join(sents[a:b + 1]) if sents else ""
            if len(str(sh.get("visual_intent", "")).strip()) < 25: e(f"{wh}: 'visual_intent' is required (location, action, key objects, and what must NOT appear)")
        if kind in NEED_SET:
            if sh.get("set") not in V["sets"]: e(f"{wh}: {kind} needs a valid 'set' (got {sh.get('set')!r}; use {', '.join(V['sets'])})")
        elif sh.get("set") is not None and sh["set"] not in V["sets"]: e(f"{wh}: set '{sh['set']}' invalid")
        if sh.get("time") not in (None, "night", "dusk", "day"): e(f"{wh}: time must be night, dusk or day")
        for k in ("caption", "captions"):
            if k in sh: e(f"{wh}: '{k}' was removed in V12.2; delete it")
        cid(sh.get("who"), wh); cid(sh.get("highlight"), wh + " highlight"); cid(sh.get("hand"), wh + " hand")
        if isinstance(sh.get("bubble"), dict): cid(sh["bubble"].get("who"), wh + " bubble")
        if isinstance(sh.get("polaroid"), dict): cid(sh["polaroid"].get("who"), wh + " polaroid")
        emo_pose(sh, wh)
        for b_ in sh.get("beats") or []: emo_pose(b_, wh + " beat"); cid(b_.get("who"), wh + " beat")
        actions(sh.get("actions"), wh, text)
        for c in sh.get("chars") or []:
            cid(c.get("id"), wh); emo_pose(c, wh + f" char {c.get('id')}")
            for b_ in c.get("beats") or []: emo_pose(b_, wh + f" char {c.get('id')} beat")
            actions(c.get("actions"), wh + f" char {c.get('id')}", text)
        for side in ("left", "right"):
            if isinstance(sh.get(side), dict): cid(sh[side].get("who"), wh + " " + side); emo_pose(sh[side], wh + " " + side)
        used = set()
        for p in sh.get("props") or []:
            n = p.get("icon")
            if n not in allowed_icons: e(f"{wh}: prop '{n}' does not exist in the engine (use {', '.join(V['icons'])}); do not invent props")
            used.add(ALIAS.get(n, n))
            if p.get("motion") is not None and p["motion"] not in V["motions"]: e(f"{wh}: prop motion '{p['motion']}' invalid (use {', '.join(V['motions'])})")
        for ic in sh.get("icons") or []:
            n = ic.get("name")
            if n not in allowed_icons: e(f"{wh}: icon '{n}' does not exist in the engine (use {', '.join(V['icons'])})")
            used.add(ALIAS.get(n, n))
        if kind == "map" and sh.get("vehicle") not in (None, "train", "plane", "ship", "car", "none"): e(f"{wh}: map vehicle must be train, plane, ship, car or none")
        for s_ in sh.get("sfx") or []:
            if s_.get("name") not in V["sfx"]: e(f"{wh}: sfx '{s_.get('name')}' invalid (use whoosh thud ding tick crash shimmer sting pop paper scribble boom shutter)")
        labs = sh.get("labels") or []
        if len(labs) > 3: e(f"{wh}: at most 3 labels")
        for l in labs:
            if len(str(l.get("text", "")).split()) > 4: e(f"{wh}: label '{l.get('text')}' is longer than 4 words")
        # cues must be words the narration of this shot really contains
        low = text.lower(); toks = re.findall(r"[\w']+", low)

        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "at" and isinstance(v, str) and not re.match(r"^\+?[\d.]+$", v.strip()):
                        cue = v.lower().strip()
                        if text and cue not in low and not any(t.startswith(cue) for t in toks): w(f"{wh}: cue \"{v}\" is not a word of this shot's narration (sentences {r[0]}-{r[1]})")
                    else: walk(v)
            elif isinstance(o, list):
                for x in o: walk(x)
        walk(sh)
        # high-value objects named in narration must be drawn (strict_object_match)
        if text and story.get("strict_object_match", True):
            ovr = {ALIAS.get(x, x) for x in (story.get("object_match_overrides") or [])}
            for canon, pats in V["high_value_objects"].items():
                if canon not in used and canon not in ovr and any(re.search(p, low) for p in pats):
                    w(f"{wh}: narration names '{canon.replace('_', ' ')}' but the shot draws no '{canon}' prop/icon - engine 'plan' stops here unless the set already draws it; add props icon='{canon}'")
    composition(shots, story, E, W)
    if shots and sents:
        if prev_end != len(sents) - 1: e(f"shots end at sentence {prev_end} but script.txt has {len(sents)} sentences (0-{len(sents) - 1}); every sentence needs a shot")
    if shots and "polaroid" not in shots[-1]: w("last shot has no 'polaroid' payoff cue (fine for factual videos; What-If videos need a visible final payoff)")
    return E, W


def _natural(p):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", os.path.basename(p))]


def merge_parts(paths):
    """V13.5 free-plan fallback: ChatGPT may send story.json in parts (story_part1.json, story_part2.json, ...).
    Part 1 = the whole header (title, mood, cast, ...) + its first shots; later parts = {"shots": [...]} (or a bare list), optionally a "cast" with extra characters.
    -> (story, note) or (None, error). Shots are joined in file order; the normal sentence-coverage check then proves nothing is missing or repeated."""
    story, sizes = None, []
    for k, pth in enumerate(paths):
        name = os.path.basename(pth); d = extract_json(open(pth, encoding="utf-8").read())
        if isinstance(d, list): d = {"shots": d}
        if not isinstance(d, dict) or not isinstance(d.get("shots"), list): return None, f"{name} is not valid JSON with a \"shots\" list. Ask ChatGPT to resend that part as one complete JSON block."
        if k == 0:
            if not isinstance(d.get("cast"), dict): return None, f"{name} must hold the whole header (title, cast, ...) plus the first shots."
            story = d
        else:
            story["shots"] += d["shots"]
            if isinstance(d.get("cast"), dict): story["cast"].update(d["cast"])
        sizes.append(len(d["shots"]))
    return story, f"joined {len(paths)} story parts ({' + '.join(str(n) for n in sizes)} shots) into {len(story['shots'])} shots"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--from", dest="src"); ap.add_argument("--check", action="store_true", help="validate only, write nothing")
    a = ap.parse_args(); P = os.path.abspath(a.project)
    sp = os.path.join(P, "script.txt")
    if not os.path.exists(sp): print(f"STOP: {sp} not found. Save the approved narration as script.txt first."); return 2
    sents, exact = split_sentences(open(sp, encoding="utf-8").read())
    import glob
    parts = sorted(glob.glob(os.path.join(P, "story_part*.json")), key=_natural); merged_note = None
    if parts and not a.src:      # V13.5: story.json sent in parts (free-plan fallback)
        story, merged_note = merge_parts(parts)
        if story is None: print(f"STOP: {merged_note}"); return 2
        src = os.path.join(P, "story_from_chatgpt.json")
        if not a.check: json.dump(story, open(src, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    else:
        src = a.src or next((os.path.join(P, n) for n in ("story_from_chatgpt.json", "story.json", "chatgpt_reply.txt") if os.path.exists(os.path.join(P, n))), None)
        if not src or not os.path.exists(src): print("STOP: no story JSON found. Save ChatGPT's reply to <P>/chatgpt_reply.txt or pass --from FILE."); return 2
        story = extract_json(open(src, encoding="utf-8").read())
    mp = os.path.join(P, "new_props.json")            # project-local props made by scripts/new_props.py
    if os.path.exists(mp):
        for p_ in json.load(open(mp, encoding="utf-8")).get("props", []):
            if p_["name"] not in V["icons"]: V["icons"].append(p_["name"])
            for al_ in p_.get("aliases", []): V["prop_aliases"].append(al_); ALIAS[al_] = p_["name"]; V.setdefault("custom_aliases", {})[al_] = p_["name"]
            if p_.get("patterns"): V["high_value_objects"][p_["name"]] = p_["patterns"]
    ms = os.path.join(P, "new_sets.json")             # V13.5: project-local backgrounds made by scripts/new_sets.py
    if os.path.exists(ms):
        for s_ in json.load(open(ms, encoding="utf-8")).get("sets", []):
            for nm_ in [s_["name"], *s_.get("aliases", [])]:
                if nm_ not in V["sets"]: V["sets"].append(nm_)
    if story is None: print(f"STOP: no valid JSON found in {src}. Ask ChatGPT to resend the story.json as one complete JSON block."); return 2
    E, W = check(story, sents)
    if merged_note: W.append(merged_note)
    sbp_ = os.path.join(P, "storyboard.md")
    if not E and not os.path.exists(sbp_) and isinstance(story, dict) and isinstance(story.get("cast"), dict) and isinstance(story.get("shots"), list):
        if a.check: W.append("storyboard.md was not supplied; a normal import derives it from story.json (scripts/make_storyboard.py)")
        else:    # V13.5 free-plan fallback: ChatGPT may skip storyboard.md; Claude derives it from story.json (records what story.json says, adds no new intent)
            try:
                import make_storyboard; open(sbp_, "w", encoding="utf-8").write(make_storyboard.build(story, sents) + "\n")
                W.append("storyboard.md was not supplied (free-plan mode): derived from story.json by scripts/make_storyboard.py. It records what story.json already says and adds no new intent")
            except Exception as ex: W.append(f"storyboard.md could not be derived ({type(ex).__name__}: {ex}); ask ChatGPT for it")
    if not E and isinstance(story, dict) and isinstance(story.get("cast"), dict) and isinstance(story.get("shots"), list):
        try:   # V13.4: every story-only check the engine makes in plan/render, before there is a voice (engine/preflight.py)
            from engine.preflight import run as preflight_run
            pe, pw = preflight_run(story, sents, V, open(sbp_, encoding="utf-8").read() if os.path.exists(sbp_) else None)
            E += [m for m in pe if m not in E]; W += [m for m in pw if m not in W]
        except Exception as ex: W.append(f"preflight not run ({type(ex).__name__}: {ex})")
    gate_note = ""
    if not E:
        try:
            from engine.visual import visual_gate
            sb = os.path.join(P, "storyboard.md"); g = visual_gate(story, sents, open(sb, encoding="utf-8").read() if os.path.exists(sb) else None)
            E += [f"visual gate: {m}" for m in g.get("errors", [])]; W += [f"visual gate: {m}" for m in g.get("warnings", [])]
        except Exception as ex: gate_note = f"(V13 visual gate not run: {type(ex).__name__})"
    assets = ""
    if not E:
        try:
            from engine.assets import analyze_story, check_requirements
            reqs = analyze_story(story); res = check_requirements(reqs)
            st = {}
            for r in (res if isinstance(res, list) else res.get("requirements", reqs)):
                k = r.get("status", r.get("verdict", "?")) if isinstance(r, dict) else "?"; st[k] = st.get(k, 0) + 1
            assets = "asset analysis (analytic, nothing rendered): " + ", ".join(f"{n} {k}" for k, n in sorted(st.items()))
        except Exception as ex: assets = f"(asset analysis not run: {type(ex).__name__})"
    if os.path.exists(os.path.join(P, "sets_custom.py")) and not os.path.exists(ms): W.append("sets_custom.py found but new_sets.json is missing; run  python3 scripts/new_sets.py <P>  first")
    if os.path.exists(os.path.join(P, "props_custom.py")) and not os.path.exists(mp): W.append("props_custom.py found but new_props.json is missing; run  python3 scripts/new_props.py <P>  first")
    if not os.path.exists(os.path.join(P, "storyboard.md")): W.append("storyboard.md is missing (ChatGPT should supply it; the render gate reads it)")
    if not os.path.exists(os.path.join(P, "sources.md")): W.append("sources.md is missing - fine for What-If fiction; for factual videos nothing may be labelled VERIFIED without it")
    if not exact: W.append("engine.timing could not be imported; used a simple sentence splitter - rerun after 'pip install numpy' for exact indices")
    lines = [f"HANDOFF CHECK: {len(E)} error(s), {len(W)} warning(s), {len(sents)} sentences, {len(story.get('shots', [])) if isinstance(story, dict) else 0} shots"]
    if E: lines += ["", "ERRORS - paste this to ChatGPT and ask for the corrected COMPLETE story.json:"] + [f"{n}. {m}" for n, m in enumerate(E, 1)]
    if E and any(("does not exist in the engine" in m) or ("'set'" in m) or ("set '" in m and "invalid" in m) for m in E):   # V13.5: invented prop/set names become a request for Claude
        try:
            import prop_scan
            miss, review = prop_scan.scan(P, story, sents); msets = prop_scan.scan_sets(P, story, sents)
            if miss or msets:
                what = ([f"{len(miss)} prop(s) ({', '.join(m['name'] for m in miss)})"] if miss else []) + ([f"{len(msets)} background(s) ({', '.join(m['name'] for m in msets)})"] if msets else [])
                lines += ["", f"PROP REQUEST: the story uses {' and '.join(what)} the engine cannot draw. If the story really needs them on screen, say PROP REQUEST and Claude draws them (props with new_props.py, backgrounds with new_sets.py); if not, paste the FIX LIST to ChatGPT so it uses an existing prop/set or a label."]
                if not a.check: lines.append(f"request drafted: {prop_scan.write_request(P, miss, review, msets)}")
        except Exception as ex: lines.append(f"(prop scan not run: {type(ex).__name__})")
    if W: lines += ["", "WARNINGS:"] + [f"- {m}" for m in W]
    if assets: lines += ["", assets]
    if gate_note: lines.append(gate_note)
    if not E:
        if not a.check:
            if os.path.abspath(src) != os.path.join(P, "story.json"):
                if os.path.exists(os.path.join(P, "story.json")): shutil.copy(os.path.join(P, "story.json"), os.path.join(P, "story.previous.json"))
            else: shutil.copy(src, os.path.join(P, "story_from_chatgpt.json"))
            json.dump(story, open(os.path.join(P, "story.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            lines += ["", "OK: story.json written. Next: put voice.mp3|wav|m4a in the project, then  python3 -m engine align <P>  ->  plan  ->  stills (look at the sheet)  ->  render."]
        else: lines += ["", "OK (check only, nothing written)."]
        lines.append("This is an analytic check. Nothing has been rendered or looked at yet.")
    rep = "\n".join(lines); print(rep)
    if not a.check: open(os.path.join(P, "handoff_report.md"), "w", encoding="utf-8").write(rep + "\n")
    return 1 if E else 0


if __name__ == "__main__":
    sys.exit(main())
