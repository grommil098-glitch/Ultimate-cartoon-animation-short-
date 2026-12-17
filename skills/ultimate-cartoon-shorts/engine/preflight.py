"""V13.4 preflight: the story-only checks the engine makes in `plan` / `render`, run BEFORE there is a voice or a render.

Pure Python (needs only numpy through engine.camera): no Skia, no ffmpeg, no voice file. It reuses the engine's own
validators (workflow.py, camera.py, actor_motion.py) instead of re-implementing them, so a story that passes here does not
stop in `plan` for a reason this file could have caught. It adds the lessons of the V12.x real renders that were only
printed as late warnings or not checked until the render:

  * required_props must really be drawn (the engine raises SystemExit otherwise)
  * cue words: a cue that occurs more than once in a shot fires on the FIRST occurrence; stop-word cues are fragile
  * the final payoff must be cued on or just before the last spoken word, and the twist needs an audio treatment
    (a polaroid payoff always plays a sting, so it counts; the V12.3 gate did not know that)
  * portrait staging with the shot's own `portrait` override block applied (V13.3 warned about landscape x values that
    the override had already fixed)
  * storyboard.md must have a block for every shot, and its shot type and set must agree with story.json
  * pacing: shots that will be too short or too long for 150 words per minute narration; sound-effect density; shots with
    no cued motion at all

run(story, sentences, vocab, storyboard_text=None) -> (errors, warnings). Errors are things `plan`/`render` would stop on
(or, for the storyboard, the render gate would block). Warnings are craft problems. Nothing here renders or looks at pixels.
"""
from __future__ import annotations

import copy
import re

from . import workflow as WF
from .actor_motion import validate_actor_actions
from .camera import validate_camera

DESIGN_W, DESIGN_H = 1920, 1080
VIEW_W = DESIGN_H * 9 / 16            # 607.5 design px are visible through the 9:16 crop
VIEW_LEFT = (DESIGN_W - VIEW_W) / 2   # 656.25
WPS = 2.5                             # 150 words per minute
MIN_SHOT_S, MAX_SHOT_S = 1.6, 9.0     # below ~1.6 s a cut feels like a flash; above ~9 s the picture goes stale
CHAR_KINDS = ("wide", "dialogue", "closeup", "walk")
STOP = {"a", "an", "and", "as", "at", "but", "by", "for", "he", "her", "his", "i", "in", "is", "it", "its", "of", "on", "or",
        "she", "so", "that", "the", "their", "then", "they", "this", "to", "was", "we", "with", "you"}
TWIST_SOUNDS = {"sting", "ding", "boom", "crash", "shimmer", "shutter", "thud"}
SFX_ALIAS = dict(ting="ding", chime="ding", reveal="ding", click="tick", whoosh_big="whoosh", swoosh="whoosh", impact="thud", hit="thud",
                 collapse="crash", rumble="crash", transform="shimmer", transformation="shimmer", twist="sting", stinger="sting", sting_twist="sting")
BUILT_IN_PROPS = {"hospital": {"hospital_bed"}, "clinic": {"hospital_bed"}}
_PROP_ALIAS = dict(rocketship="rocket", space_rocket="rocket", ufo="spaceship", saucer="spaceship", water="water_bottle", bottle="water_bottle",
                   bag="backpack", schoolbus="school_bus", bed="hospital_bed", hospitalbed="hospital_bed", hen="chicken", hog="pig", piglet="pig")


def _toks(text) -> list[str]:
    return re.findall(r"[a-z0-9']+", str(text).lower().replace("\u2019", "'"))


def _range(sh):
    s = sh.get("s")
    if s is None: return None
    if isinstance(s, int): return (s, s)
    return (s[0], s[-1]) if isinstance(s, (list, tuple)) and s else None


def _shot_text(sh, sents) -> str:
    r = _range(sh)
    if r is None or r[1] >= len(sents) or r[0] < 0: return ""
    return " ".join(sents[r[0]:r[1] + 1])


def _canon(name, vocab) -> str:
    key = str(name).strip().lower().replace("-", "_").replace(" ", "_")
    return {**_PROP_ALIAS, **{a: t for a, t in (vocab.get("custom_aliases") or {}).items()}}.get(key, key)


def _cues(o, out=None):
    """Every string cue ('at': 'word') anywhere inside a shot spec, plus numeric fractions as floats."""
    out = [] if out is None else out
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "at" and isinstance(v, (str, int, float)) and not isinstance(v, bool): out.append(v)
            else: _cues(v, out)
    elif isinstance(o, list):
        for x in o: _cues(x, out)
    return out


def _is_word_cue(v) -> bool:
    return isinstance(v, str) and not re.fullmatch(r"\+?[\d.]+", v.strip())


def _find(tokens, cue_tokens) -> list[int]:
    n = len(cue_tokens)
    return [i for i in range(len(tokens) - n + 1) if tokens[i:i + n] == cue_tokens] if n else []


# ------------------------------------------------------------------ engine validators (reused, not copied)
def engine_validators(story, sents, vocab) -> list[str]:
    timing = {"sentences": [{"i": i, "text": t} for i, t in enumerate(sents)]}
    sfx_ok = set(vocab.get("sfx") or []) | set(SFX_ALIAS) | {"whoosh", "thud", "ding", "tick", "crash", "shimmer", "sting", "pop", "paper", "scribble", "boom", "shutter", "step"}
    known = lambda n: str(n or "").strip().lower().replace(" ", "_").replace("-", "_") in sfx_ok
    errs = WF.validate_removed_features(story) + WF.validate_ambient(story) + WF.validate_audio_cues(story, known)
    errs += validate_camera(story, timing) + validate_actor_actions(story, timing)
    from .carry import validate_carry
    errs += validate_carry(story, timing)   # V13.7: optional prop carry field
    return errs


def required_props(story, vocab) -> list[str]:
    errs = []
    for i, sh in enumerate(story.get("shots", [])):
        req = sh.get("required_props") or []
        if not req: continue
        drawn = {_canon(p.get("icon", ""), vocab) for p in sh.get("props") or []} | {_canon(x.get("name", ""), vocab) for x in sh.get("icons") or []}
        if isinstance(sh.get("compare"), dict) and sh["compare"].get("icon"): drawn.add(_canon(sh["compare"]["icon"], vocab))
        if sh.get("icon"): drawn.add(_canon(sh["icon"], vocab))
        drawn |= BUILT_IN_PROPS.get(sh.get("set"), set())
        for r in sorted({_canon(x, vocab) for x in req} - drawn):
            errs.append(f"shot {i}: required_props lists '{r}' but the shot does not draw it; add it to 'props' (or remove it from required_props). The engine stops here instead of substituting another object")
    return errs



# ------------------------------------------------------------------ what each shot kind really draws (read from engine/shots.py)
def kind_requirements(story) -> tuple[list[str], list[str]]:
    """wide/dialogue/walk draw ONLY the characters listed under "chars" ("who" is ignored there); closeup indexes spec["who"] directly
    (a missing "who" is a KeyError in render). The V13.3 examples used "who" on wide shots, so they would have rendered empty rooms."""
    errs, warns = [], []
    for i, sh in enumerate(story.get("shots", [])):
        if not isinstance(sh, dict): continue
        kind = sh.get("kind", "wide")
        if kind == "closeup" and not sh.get("who"):
            errs.append(f"shot {i}: a closeup needs \"who\": a cast id (the render raises KeyError without it); a close-up of an object belongs in an icon shot or a prop on a wide shot")
        if kind in ("wide", "dialogue", "walk"):
            if not sh.get("chars"):
                if sh.get("who") and kind != "walk" and not sh.get("actions"):
                    errs.append(f"shot {i}: '{kind}' shots draw only the characters listed under \"chars\"; \"who\" is ignored here, so the room would be empty. Use \"chars\": [{{\"id\": \"{sh['who']}\", \"x\": 960, \"emotion\": \"...\", \"pose\": \"...\"}}]")
                elif kind == "walk":
                    errs.append(f"shot {i}: a walk shot needs \"chars\": [{{\"id\": ...}}] (it walks them across the set)")
                elif not sh.get("props") and not (sh.get("icons") or sh.get("items")) and i > 0:
                    warns.append(f"shot {i}: a {kind} shot with no characters and no props draws an empty set; fine for a deliberate establishing shot, otherwise add chars or props")
    return errs, warns

# ------------------------------------------------------------------ cue quality
def cue_quality(story, sents) -> list[str]:
    warns = []
    for i, sh in enumerate(story.get("shots", [])):
        toks = _toks(_shot_text(sh, sents))
        if not toks: continue
        seen = set()
        for v in _cues(sh):
            if not _is_word_cue(v) or v in seen: continue
            seen.add(v); ct = _toks(v)
            if not ct: continue
            hits = _find(toks, ct)
            if len(hits) > 1:
                warns.append(f"shot {i}: cue \"{v}\" occurs {len(hits)} times in this shot's narration and the engine fires on the FIRST one; use a word or phrase that is spoken once (or a longer phrase)")
            elif len(ct) == 1 and ct[0] in STOP:
                warns.append(f"shot {i}: cue \"{v}\" is a filler word; cue a noun or verb the viewer should see happen")
    return warns


def final_shot_checks(story, sents) -> list[str]:
    """Payoff lands on the last word; the twist has an audio treatment. Mirrors workflow.payoff_warnings / sfx_plan without timing."""
    shots = story.get("shots", [])
    spoken = [(i, sh) for i, sh in enumerate(shots) if _range(sh)]
    if not spoken or not sents: return []
    k, sh = spoken[-1]; warns = []
    r = _range(sh); last_sentence = _toks(sents[min(r[1], len(sents) - 1)])
    cues = _cues(sh)
    if not cues:
        warns.append(f"shot {k} (the final shot) has no cued action, prop, sound or polaroid. The last visual event must be a visible payoff on or just before the last spoken word")
    else:
        pos = []
        for v in cues:
            if _is_word_cue(v):
                hit = _find(last_sentence, _toks(v))
                if hit: pos.append(hit[0] + len(_toks(v)) - 1)
            elif isinstance(v, (int, float)) and float(v) >= 0.85: pos.append(len(last_sentence) - 1)
        if pos and max(pos) < len(last_sentence) - 5:
            warns.append(f"shot {k}: the latest cue lands on word {max(pos) + 1} of {len(last_sentence)} in the last sentence. Move the payoff cue onto, or just before, the last spoken word")
    names = {SFX_ALIAS.get(str(e.get("name", "")).lower(), str(e.get("name", "")).lower()) for e in (sh.get("sfx") or []) if isinstance(e, dict)}
    if not (names & TWIST_SOUNDS) and not sh.get("polaroid") and not story.get("music_cues"):
        warns.append(f"shot {k}: the final shot has no intentional audio treatment. Add {{\"sfx\": [{{\"name\": \"sting\", \"at\": \"<last key word>\"}}]}}, a polaroid payoff (it always plays a sting) or a music_cues stop")
    return warns


def pacing(story, sents) -> list[str]:
    warns = []; spoken = [(i, sh) for i, sh in enumerate(story.get("shots", [])) if _range(sh)]
    for i, sh in spoken:
        n = len(_toks(_shot_text(sh, sents)))
        if not n: continue
        secs = n / WPS
        if secs < MIN_SHOT_S: warns.append(f"shot {i}: only {n} words, about {secs:.1f} s at 150 wpm; merge it with a neighbour (two sentences in one shot) unless it is a deliberate beat")
        elif secs > MAX_SHOT_S: warns.append(f"shot {i}: {n} words, about {secs:.0f} s on one picture; split it into two shots or add cued beats, a label or a camera move")
    n_sfx = sum(1 for _, sh in spoken if sh.get("sfx"))
    if len(spoken) >= 6 and n_sfx / len(spoken) > 0.75:
        warns.append(f"sound effects on {n_sfx} of {len(spoken)} shots; reserve them for visible events so the voice stays clear")
    return warns


def motion_audit(story, sents) -> list[str]:
    """V12.3 lesson: never rely on the 40% fallback and keep the camera alive. Shots with no cue and no camera key are still pictures."""
    char = [(i, sh) for i, sh in enumerate(story.get("shots", [])) if _range(sh) and sh.get("kind", "wide") in CHAR_KINDS]
    if len(char) < 4: return []
    still = [i for i, sh in char if not _cues(sh) and not sh.get("cam")]
    if len(still) * 2 >= len(char):
        return [f"motion: {len(still)} of {len(char)} character shots have no cued beat, action, prop motion or camera key (shots {still[:8]}); "
                "cue one visible change per shot (a pose/emotion beat, an action, a prop) and add a subtle \"cam\" move (drift on holds, kicks on impacts) once or twice per scene"]
    return []


# ------------------------------------------------------------------ portrait staging with the shot's own override applied
def portrait_view(story) -> list[str]:
    s2 = copy.deepcopy(story); warns = []
    for sh in s2.get("shots", []):
        ov = sh.pop("portrait", None)
        if isinstance(ov, dict): sh.update(ov)
    def crop(sh):
        base = (VIEW_LEFT, VIEW_LEFT + VIEW_W); cam = sh.get("cam") or {}
        try:
            fo = cam.get("focus") or [[960, 545], [960, 545]]; zo = cam.get("zoom") or [1.0, 1.0]
            fo = [fo, fo] if fo and not isinstance(fo[0], (list, tuple)) else fo
            zo = [zo, zo] if isinstance(zo, (int, float)) else zo
            lo = max(float(f[0]) - VIEW_W / (2 * float(z)) for f, z in zip(fo, zo)); hi = min(float(f[0]) + VIEW_W / (2 * float(z)) for f, z in zip(fo, zo))
            return (lo, hi) if hi > lo else base
        except (TypeError, ValueError, IndexError, KeyError, AttributeError): return base
    for i, sh in enumerate(s2.get("shots", [])):
        lo, hi = crop(sh)
        def check(where, x, half, what):
            if x + half < lo or x - half > hi: warns.append(f"{where}: {what} x={x:g} is outside the 9:16 crop (visible x {lo:.0f}-{hi:.0f}); use x {lo + half:.0f}-{hi - half:.0f}, omit x, or add a \"portrait\" override block for this shot")
            elif x - half < lo or x + half > hi: warns.append(f"{where}: {what} x={x:g} is partly cut off by the 9:16 crop (visible x {lo:.0f}-{hi:.0f}); use x {lo + half:.0f}-{hi - half:.0f}")
        for d in sh.get("chars") or []:
            if not isinstance(d, dict): continue
            half = 70 * float(d.get("s", 1.0)); where = f"shot {i} actor '{d.get('id', '?')}'"; moves_in = False
            for a in d.get("actions") or []:
                dest = a.get("to") if isinstance(a.get("to"), dict) else {}; ex = a.get("to_x", dest.get("x"))
                if ex is not None and a.get("type") in ("run", "walk_to", "move_to", "step_back") and lo <= float(ex) <= hi: moves_in = True
            if d.get("x") is not None:
                x0 = float(d["x"])
                if not (moves_in and (x0 + half < lo or x0 - half > hi)): check(where, x0, half, "position")
            for a in d.get("actions") or []:
                dest = a.get("to") if isinstance(a.get("to"), dict) else {}; ex = a.get("to_x", dest.get("x"))
                if ex is not None and a.get("type") in ("run", "walk_to", "move_to", "step_back"): check(where, float(ex), half, f"{a['type']} destination")
            w = d.get("walk")
            if isinstance(w, list) and w and (min(w) < lo or max(w) > hi):
                warns.append(f"{where}: walk range {w[0]:g}->{w[1]:g} extends outside the 9:16 crop (visible x {lo:.0f}-{hi:.0f}); keep it inside")
    return warns


# ------------------------------------------------------------------ storyboard.md against story.json
def storyboard_checks(story, sents, text) -> tuple[list[str], list[str]]:
    blocks = WF.storyboard_blocks(text); shots = story.get("shots", [])
    if not blocks:   # same rule as workflow.storyboard_gate: an older summary-table storyboard is allowed, but the production checks cannot run on it
        return [], ["no '## Shot N' production blocks (older table format), so the per-shot production-plan checks were skipped; "
                    "run  python3 scripts/make_storyboard.py <P>  or use references/storyboard-template.md to enable them"]
    errs, warns = WF.storyboard_lint(text, list(sents))
    if blocks and len(blocks) != len(shots):
        errs.append(f"storyboard.md has {len(blocks)} shot blocks but story.json has {len(shots)} shots; they must match one to one (same order)")
    for b, (i, sh) in zip(blocks, enumerate(shots)):
        f = b["fields"]; kind = sh.get("kind", "wide")
        st = (WF._field(f, "Shot type") or "").lower().replace("`", "").strip()
        if st and not st.startswith(kind): warns.append(f"storyboard Shot {b['index']}: shot type '{st}' differs from story.json kind '{kind}'")
        loc = (WF._field(f, "Location") or "").lower().replace("`", "")
        place = sh.get("set")
        if place and loc and place.lower() not in loc.replace(" ", "_") and place.lower().replace("_", " ") not in loc:
            warns.append(f"storyboard Shot {b['index']}: location '{loc[:40]}' does not mention the set '{place}' used in story.json")
    return errs, warns


# ------------------------------------------------------------------ entry point
def run(story, sents, vocab, storyboard_text=None) -> tuple[list[str], list[str]]:
    errs: list[str] = []; warns: list[str] = []
    errs += engine_validators(story, sents, vocab)
    errs += required_props(story, vocab)
    ke, kw = kind_requirements(story); errs += ke; warns += kw
    warns += WF.hook_warnings(story)
    warns += WF.cast_warnings(story, set(vocab.get("poses") or []), set(vocab.get("emotions") or []))
    warns += WF.look_similarity_warnings(story.get("cast", {}))
    warns += WF.narration_text_warnings(story, {"sentences": [{"i": i, "text": t} for i, t in enumerate(sents)]})
    warns += cue_quality(story, sents) + final_shot_checks(story, sents) + pacing(story, sents) + motion_audit(story, sents)
    warns += portrait_view(story)
    if storyboard_text is not None:
        e, w = storyboard_checks(story, sents, storyboard_text); errs += [f"storyboard.md: {m}" for m in e]; warns += [f"storyboard.md: {m}" for m in w]
    seen = set(); out_e = []; out_w = []
    for m in errs:
        if m not in seen: seen.add(m); out_e.append(m)
    for m in warns:
        if m not in seen: seen.add(m); out_w.append(m)
    return out_e, out_w
