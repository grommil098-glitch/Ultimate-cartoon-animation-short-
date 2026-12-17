"""V12.2 planning and workflow checks. Pure Python (no Skia, NumPy or ffmpeg), so they run in any sandbox and are
unit-tested offline. Every check returns plain lists of messages; engine/render.py and engine/__main__.py decide
whether a message is a hard stop (errors) or a printed WARNING.

  validate_removed_features   story.json keys removed in V12.2 (captions, polaroid caption ...) -> errors
  validate_ambient / validate_audio_cues   the V12.2 `ambient`, `sfx` and `music_cues` keys -> errors
  narration_text_warnings     on-screen text that merely repeats the narration (V12.2 has no captions)
  hook_warnings               frame zero must already be the hook
  cast_warnings               unknown poses/emotions, look-alike characters
  payoff_warnings             the final physical payoff must land on or just before the last spoken word
  sfx_plan                    sound-effect density and the intentional treatment of the final twist
  audit_rows                  the narration <-> shot table printed with every contact sheet
  storyboard_lint             checks storyboard.md has the V12.2 production plan for every sentence
"""
from __future__ import annotations
import re

AMBIENT_KINDS = ("clouds", "water", "dust", "smoke", "puff")
AMBIENT_NEEDS_XY = ("smoke", "puff")
STORYBOARD_FIELDS = [  # (key, label to look for in storyboard.md). Every shot block must fill each of these.
    ("narration", "Narration"), ("location", "Location"), ("shot", "Shot type"), ("character", "Character"),
    ("pose", "Pose"), ("phases", "Action phases"), ("props", "Props"), ("background", "Background"),
    ("lighting", "Lighting"), ("camera", "Camera"), ("vfx", "Visual effects"), ("environment", "Environment movement"),
    ("sfx", "SFX"), ("trigger", "Trigger word"), ("not", "Must NOT")]
_EMPTY = {"", "-", "—", "tbd", "todo", "?", "..."}


def _words(text): return re.findall(r"[a-z0-9']+", str(text).lower().replace("’", "'"))


# ------------------------------------------------------------------ removed features and new keys
def validate_removed_features(story):
    """V12.2 removed narration captions entirely. Fail loudly instead of silently rendering a video without what the story asked for."""
    errs = []
    for key in ("captions", "caption", "subtitles", "subtitle"):
        if key in story:
            errs.append(f"story.json has a '{key}' key. Narration captions and subtitles were removed in V12.2 and the final video never shows them. "
                        "Delete the key. Text that belongs inside the cartoon world (signs, letters, notes, phone messages, chalkboard writing) is still drawn with props, `table` documents and `labels`.")
    for i, sh in enumerate(story.get("shots", [])):
        pol = sh.get("polaroid")
        if isinstance(pol, dict) and "caption" in pol:
            errs.append(f"shot {i}: polaroid.caption was removed in V12.2 (it showed the narration as an on-screen payoff caption). Delete it; the payoff is the visual: a cued action or prop, then the polaroid freeze with the red ring.")
        if "caption" in sh:
            if sh.get("kind") == "counter": errs.append(f"shot {i}: the counter's 'caption' key was renamed 'sublabel' in V12.2 (a small graphic label under the number, not narration).")
            else: errs.append(f"shot {i}: 'caption' is not a shot key any more (V12.2 has no captions). Remove it.")
        for key in ("subtitle", "subtitles"):
            if key in sh: errs.append(f"shot {i}: '{key}' is not supported (V12.2 has no subtitles). Remove it.")
    return errs


def validate_ambient(story):
    errs = []; root = story.get("ambient")
    if root not in (None, "auto", "off", True, False): errs.append("story.json 'ambient' must be \"auto\" or \"off\" (omit it for no automatic environment motion).")
    for i, sh in enumerate(story.get("shots", [])):
        amb = sh.get("ambient")
        if amb in (None, False, "off", "auto"): continue
        if not isinstance(amb, list): errs.append(f"shot {i}: 'ambient' must be \"off\", \"auto\" or a list such as [\"clouds\", {{\"kind\": \"smoke\", \"x\": 900, \"y\": 700}}]."); continue
        for j, item in enumerate(amb):
            d = {"kind": item} if isinstance(item, str) else item
            if not isinstance(d, dict) or d.get("kind") not in AMBIENT_KINDS:
                errs.append(f"shot {i} ambient {j}: unknown kind {d.get('kind') if isinstance(d, dict) else item!r}. Kinds: {', '.join(AMBIENT_KINDS)}."); continue
            if d["kind"] in AMBIENT_NEEDS_XY and (d.get("x") is None or d.get("y") is None):
                errs.append(f"shot {i} ambient {j}: '{d['kind']}' needs x and y (design pixels) so it is drawn at the right object.")
            if d["kind"] == "puff" and d.get("at") is None: errs.append(f"shot {i} ambient {j}: 'puff' needs an exact 'at' cue word from the shot's narration.")
    return errs


def validate_audio_cues(story, known_sfx):
    """`sfx`: [{"name": ..., "at": ...}] must name a real sound; `music_cues` must point at real shots. `known_sfx(name)` -> bool."""
    errs = []; shots = story.get("shots", [])
    for i, sh in enumerate(shots):
        for j, e in enumerate(sh.get("sfx", []) or []):
            if not isinstance(e, dict) or not e.get("name"): errs.append(f"shot {i} sfx {j}: needs a name, e.g. {{\"name\": \"thud\", \"at\": \"word\"}}."); continue
            if not known_sfx(e["name"]): errs.append(f"shot {i} sfx {j}: unknown sound '{e['name']}'. Use a generator or alias from references/story-format.md (whoosh, thud, ding/ting, tick/click, crash/collapse, shimmer/transform, sting/twist, pop, paper, scribble, boom, shutter).")
            if e.get("at") is None: errs.append(f"shot {i} sfx {j}: '{e['name']}' needs an 'at' cue (exact word/phrase from the shot's narration) so it lands on the visual event.")
    mc = story.get("music_cues", [])
    if mc and not isinstance(mc, list): errs.append("story.json 'music_cues' must be a list."); mc = []
    for j, c in enumerate(mc or []):
        if not isinstance(c, dict) or not isinstance(c.get("shot"), int) or not 0 <= c["shot"] < len(shots): errs.append(f"music_cues {j}: 'shot' must be a valid shot number."); continue
        if c.get("at") is None: errs.append(f"music_cues {j}: needs 'at' (exact word/phrase from that shot's narration).")
        try:
            if float(c.get("fade", .5)) <= 0 or float(c.get("resume_fade", .6)) <= 0: raise ValueError
        except (TypeError, ValueError): errs.append(f"music_cues {j}: fade and resume_fade must be positive seconds.")
        rs = c.get("resume_shot")
        if rs is not None and (not isinstance(rs, int) or not c["shot"] < rs < len(shots)): errs.append(f"music_cues {j}: 'resume_shot' must be a later valid shot number (or omit it to keep the music off).")
    return errs


# ------------------------------------------------------------------ text that repeats the narration
def overlay_texts(sh):
    out = []
    for L in sh.get("labels", []) or []: out.append(("label", L.get("text", "")))
    st = sh.get("stamp")
    if isinstance(st, dict): out.append(("stamp", st.get("text", "")))
    if sh.get("tag"): out.append(("tag", sh["tag"]))
    lt = sh.get("lower_third")
    if isinstance(lt, dict): out += [("lower_third", lt.get("name", "")), ("lower_third", lt.get("sub", ""))]
    b = sh.get("bubble")
    if isinstance(b, dict) and b.get("text"): out.append(("bubble", b["text"]))
    if sh.get("kind") == "title" and sh.get("s") is not None: out.append(("title", sh.get("text", "")))
    return [(k, t) for k, t in out if t]


def narration_text_warnings(story, timing):
    """Warn when authored on-screen text just repeats a run of 4+ narrated words. V12.2 never captions the narration;
    story text on screen must add something the voice does not say (a sign, a date, a label, a number)."""
    by_id = {s.get("i"): s.get("text", "") for s in timing.get("sentences", [])}; warns = []
    for i, sh in enumerate(story.get("shots", [])):
        s = sh.get("s")
        if s is None: continue
        r = (s, s) if isinstance(s, int) else (s[0], s[-1])
        spoken = _words(" ".join(by_id.get(n, "") for n in range(r[0], r[1] + 1)))
        for kind, text in overlay_texts(sh):
            w = _words(text)
            if len(w) >= 4 and any(spoken[k:k + len(w)] == w for k in range(len(spoken) - len(w) + 1)):
                warns.append(f"shot {i}: the {kind} text \"{text}\" repeats the narration word for word. V12.2 has no captions: remove it or make it add something the voice does not say.")
    return warns


# ------------------------------------------------------------------ opening hook
def hook_warnings(story):
    shots = story.get("shots", []); warns = []
    if not shots: return warns
    f = shots[0]; kind = f.get("kind", "wide")
    if f.get("s") is None: warns.append("shot 0 is silent: a silent opening hold puts a pause before the voice and frame zero cannot be the hook. Start on a spoken shot.")
    if kind == "title": warns.append("shot 0 is a title card: it starts as a black frame and types text in. Frame zero must already show the premise; open on the hook image.")
    elif kind in ("wide", "dialogue", "walk", "closeup", "crowd", "icon", "table"):
        if not (f.get("chars") or f.get("who") or f.get("props") or f.get("icons") or f.get("items") or f.get("count")):
            warns.append("shot 0 shows an empty set. Frame zero needs the hook subject (a character, or the premise's key prop) already in frame.")
    return warns


# ------------------------------------------------------------------ cast
def cast_warnings(story, poses, emotions):
    warns = []; cast = story.get("cast", {})
    def check(where, d):
        if d.get("pose") and d["pose"] not in poses: warns.append(f"{where}: unknown pose '{d['pose']}' (it would draw as idle). Poses: {', '.join(sorted(poses))}.")
        if d.get("emotion") and d["emotion"] not in emotions: warns.append(f"{where}: unknown emotion '{d['emotion']}' (it would draw as neutral). Emotions: {', '.join(sorted(emotions))}.")
    for i, sh in enumerate(story.get("shots", [])):
        check(f"shot {i}", sh)
        for d in sh.get("chars", []) or []:
            check(f"shot {i} actor {d.get('id', '?')}", d)
            for b in d.get("beats", []) or []: check(f"shot {i} actor {d.get('id', '?')} beat", b)
        for b in sh.get("beats", []) or []: check(f"shot {i} beat", b)
    keys = ("skin", "outfit", "color", "hair", "hair_col", "hat", "glasses", "beard", "moustache")
    ids = list(cast)
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            A, B = cast[ids[a]], cast[ids[b]]
            if all(A.get(k) == B.get(k) for k in keys): warns.append(f"cast '{ids[a]}' and '{ids[b]}' look identical (same skin, outfit, colour, hair and accessories). Viewers will confuse them: change the outfit colour, hair or an accessory.")
    return warns


# ------------------------------------------------------------------ final payoff and sound plan
def cue_times(tl, sh):
    """[(label, t)] of every explicitly cued event in a timeline shot (actions, beats, props, sfx, labels, stamp, bubble, polaroid, kicks)."""
    spec = sh["spec"]; out = []; n0 = len(tl.warn)
    def add(label, at):
        if at is not None: out.append((label, tl.cue(sh, at, 0.0)))
    actors = list(spec.get("chars", []) or [])
    if spec.get("who"): actors.append({"id": spec["who"], "actions": spec.get("actions", []), "beats": []})
    for d in actors:
        for a in d.get("actions", []) or []: add(f"action {a.get('type')}", a.get("at"))
        for b in d.get("beats", []) or []: add("beat", b.get("at"))
    for b in spec.get("beats", []) or []: add("beat", b.get("at"))
    for p in spec.get("props", []) or []:
        add(f"prop {p.get('icon')}", p.get("at"))
        for ev in ([p["carry"]] if isinstance(p.get("carry"), dict) else (p.get("carry") or [])):   # V13.7: grab / release moments are cues too
            if isinstance(ev, dict): add(f"carry grab {p.get('icon')}", ev.get("grab")); add(f"carry release {p.get('icon')}", ev.get("release"))
    for e in spec.get("sfx", []) or []: add(f"sfx {e.get('name')}", e.get("at"))
    for L in spec.get("labels", []) or []: add("label", L.get("at"))
    if isinstance(spec.get("stamp"), dict): add("stamp", spec["stamp"].get("at"))
    if isinstance(spec.get("bubble"), dict): add("bubble", spec["bubble"].get("at"))
    if isinstance(spec.get("polaroid"), dict): add("polaroid", spec["polaroid"].get("at"))
    for k in (spec.get("cam") or {}).get("kicks", []) or []: add("camera kick", k.get("at"))
    del tl.warn[n0:]   # re-resolving cues must never duplicate the cue warnings plan already printed
    return out


def payoff_warnings(tl):
    """The last spoken shot must contain a cued physical payoff that lands on or just before the last spoken word."""
    spoken = [s for s in tl.shots if s["sents"]]
    if not spoken: return [], ""
    sh = spoken[-1]; si = sh["sents"][-1]; ws = tl.S[si].get("words", [])
    if not ws: return [], ""
    last_t = tl.out(ws[-1]["t"]); end_t = tl.sent_span(si)[1]; cues = cue_times(tl, sh); k = sh["k"]
    if not cues: return [f"shot {k} (the final shot) has no cued action, prop, sfx or polaroid. The last visual event must be a visible physical payoff on or just before the last spoken word."], ""
    label, t = max(cues, key=lambda c: c[1])
    info = f"final payoff cue: {label} at {t:.2f}s; last spoken word at {last_t:.2f}s (sentence ends {end_t:.2f}s)"
    if t < last_t - 1.2: return [f"shot {k}: the latest cued event ({label}) lands {last_t - t:.1f}s before the last spoken word. Move the payoff onto, or just before, the last word."], info
    if t > end_t + .35: return [f"shot {k}: the latest cued event ({label}) lands {t - end_t:.1f}s after the narration ends. Pull it onto the last word."], info
    return [], info


_TWIST_SOUNDS = {"sting", "ding", "boom", "crash", "shimmer", "shutter", "thud"}


def sfx_plan(per_shot_events, last_spoken_index, music_cues=()):
    """per_shot_events: {shot_index: [event names]} from the built shots. -> (warnings, one-line summary)."""
    total = len(per_shot_events); with_sfx = sum(1 for ev in per_shot_events.values() if ev)
    warns = []
    if total >= 6 and with_sfx / total > .75:
        warns.append(f"sound effects are planned on {with_sfx} of {total} shots. Reserve them for visible events (a whoosh for a big move, a thud for an impact, a ting for a reveal) so the voice stays clear.")
    last = per_shot_events.get(last_spoken_index, [])
    if not (set(last) & _TWIST_SOUNDS) and not music_cues:
        warns.append("the final shot has no intentional audio treatment (no sting/ting/thud/crash/shimmer cue and no music_cues stop). Give the twist one: {\"sfx\": [{\"name\": \"sting\", \"at\": \"exact word\"}]} or a music stop.")
    return warns, f"sound plan: effects on {with_sfx} of {total} shots; music cues: {len(music_cues)}"


# ------------------------------------------------------------------ contact-sheet audit table
def audit_rows(story, timing, tl_shots):
    """One dict per shot for the mandatory semantic audit: what the narration says vs what the shot must show."""
    by_id = {s.get("i"): s.get("text", "") for s in timing.get("sentences", [])}; rows = []
    for k, s in enumerate(tl_shots):
        sp = s["spec"]; sents = s["sents"]
        cues = []
        for d in list(sp.get("chars", []) or []):
            cues += [str(a.get("at")) for a in d.get("actions", []) or [] if a.get("at") is not None]
        cues += [str(p.get("at")) for p in sp.get("props", []) or [] if p.get("at") is not None]
        for p in sp.get("props", []) or []:   # V13.7: carry grab / release cues
            for ev in ([p["carry"]] if isinstance(p.get("carry"), dict) else (p.get("carry") or [])):
                if isinstance(ev, dict): cues += [str(ev[k]) for k in ("grab", "release") if ev.get(k) is not None]
        cues += [str(e.get("at")) for e in sp.get("sfx", []) or [] if e.get("at") is not None]
        rows.append(dict(shot=k, kind=sp.get("kind", "wide"), set=sp.get("set", ""), sentences=f"{sents[0]}-{sents[-1]}" if len(sents) > 1 else (str(sents[0]) if sents else "silent"),
                         narration=" ".join(by_id.get(n, "") for n in sents), visual_intent=sp.get("visual_intent", ""),
                         required_props=list(sp.get("required_props", []) or []), characters=[d.get("id") for d in sp.get("chars", []) or []] or ([sp["who"]] if sp.get("who") else []),
                         cue_words=cues, ambient=sp.get("ambient")))
    return rows


def format_audit(rows):
    lines = ["CONTACT-SHEET AUDIT TABLE (compare every tile to its row: location, character, props, action, lighting, hidden/cropped objects):"]
    for r in rows:
        lines.append(f"  #{r['shot']} [{r['kind']}/{r['set']}] S{r['sentences']}: \"{r['narration'][:110]}\"")
        lines.append(f"       must show: {r['visual_intent'][:150]}" + (f" | props: {', '.join(r['required_props'])}" if r['required_props'] else "") + (f" | cues: {', '.join(r['cue_words'][:4])}" if r['cue_words'] else ""))
    return "\n".join(lines)


# ------------------------------------------------------------------ storyboard.md lint
def storyboard_blocks(text):
    """Parse '## Shot N ...' sections with '- **Field:** value' lines -> [{'title':..., 'fields': {label_lower: value}}]."""
    blocks = []; cur = None
    for line in text.splitlines():
        m = re.match(r"^#{2,3}\s*Shot\s+(\d+)\b(.*)$", line.strip(), re.I)
        if m: cur = dict(index=int(m.group(1)), title=line.strip(), fields={}); blocks.append(cur); continue
        m = re.match(r"^\s*[-*]\s*\*\*(.+?):?\*\*:?\s*(.*)$", line)
        if m and cur is not None: cur["fields"][m.group(1).strip().rstrip(":").lower()] = m.group(2).strip()
    return blocks


def _field(fields, label):
    lab = label.lower()
    for k, v in fields.items():
        if k.startswith(lab) or lab in k: return v
    return None


def storyboard_lint(text, sentence_list):
    """-> (errors, warnings). errors: a shot block is missing a required field or leaves it empty. warnings: narration does not match the script."""
    blocks = storyboard_blocks(text); errs = []; warns = []
    if not blocks: return ["storyboard.md has no '## Shot N' blocks. Use references/storyboard-template.md (one block per spoken sentence)."], warns
    norm = lambda s: " ".join(_words(s))
    script = [norm(s) for s in sentence_list]; seen = []
    for b in blocks:
        f = b["fields"]; where = f"Shot {b['index']}"
        for key, label in STORYBOARD_FIELDS:
            v = _field(f, label)
            if v is None: errs.append(f"{where}: missing field '{label}'.")
            elif v.strip().strip("`\"“”").lower() in _EMPTY: errs.append(f"{where}: field '{label}' is empty.")
        narr = _field(f, "Narration")
        if narr:
            n = norm(narr)
            hits = [i for i, s in enumerate(script) if s and (s in n or n in s)]
            if not hits: warns.append(f"{where}: the narration text does not match any sentence of script.txt. Copy it exactly.")
            else: seen += hits
    for b in blocks[:1]:
        if _field(b["fields"], "Frame zero") in (None, "") : errs.append(f"Shot {b['index']} (the first shot): needs a 'Frame zero hook' field describing what the very first frame already shows.")
    last = blocks[-1]
    if _field(last["fields"], "Final payoff") in (None, ""): errs.append(f"Shot {last['index']} (the last shot): needs a 'Final payoff' field: the physical action that lands on or just before the last spoken word.")
    missing = [i for i in range(len(script)) if i not in set(seen)]
    if missing and len(blocks) >= 1: warns.append(f"sentences with no storyboard block: {missing[:12]}")
    return errs, warns


# ------------------------------------------------------------------ cast similarity (used by the character test sheet)
def _rgb(h):
    h = str(h or "").lstrip("#")
    if len(h) == 3: h = "".join(ch * 2 for ch in h)
    try: return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError: return None


def look_similarity_warnings(cast, min_distance=60):
    """Warn about characters a viewer could confuse: identical looks, or nearly the same outfit colour with the same hair style."""
    warns = []; ids = list(cast)
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            A, B = cast[ids[a]], cast[ids[b]]; ca, cb = _rgb(A.get("color")), _rgb(B.get("color"))
            if ca and cb:
                d = sum((x - y) ** 2 for x, y in zip(ca, cb)) ** .5
                if d < min_distance and A.get("hair", "short") == B.get("hair", "short") and A.get("outfit", "suit") == B.get("outfit", "suit"):
                    warns.append(f"'{ids[a]}' and '{ids[b]}' wear nearly the same outfit colour with the same hair style (colour distance {d:.0f}); give one a clearly different colour or hair.")
    return warns


# ------------------------------------------------------------------ V12.3 gates (run by `plan`, enforced by `render`/`all`)
def storyboard_gate(P, sentence_texts):
    """Read <P>/storyboard.md and lint it. -> (errors, warnings). A missing storyboard is a warning, not a silent pass."""
    import os
    path = os.path.join(P, "storyboard.md")
    if not os.path.exists(path):
        return [], [f"no storyboard.md in the project. Write one from references/storyboard-template.md so every shot's production plan is recorded before rendering."]
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if not storyboard_blocks(text):
        # Older projects (V9 to V12.1) keep a summary table instead of '## Shot N' blocks. That is allowed; the
        # production-plan checks just cannot run on it, so say so rather than blocking the render.
        return [], ["storyboard.md has no '## Shot N' production blocks (older table format). The production-plan checks were skipped; "
                    "use references/storyboard-template.md to enable them."]
    return storyboard_lint(text, list(sentence_texts))


def gate_report(P, story, tl, sentence_texts, stop):
    """Everything the V12.3 gates check before a render. Returns the list of blocking messages (empty = clear).
    Prints every message. Blocking items stop the render unless story.json sets its named allow flag."""
    blocking = []; lines = []
    sb_err, sb_warn = storyboard_gate(P, sentence_texts)
    for e in sb_err:
        lines.append(f"STORYBOARD: {e}")
        blocking.append(e)
    lines += [f"WARNING: {w}" for w in sb_warn]
    pw, pinfo = payoff_warnings(tl)
    if pinfo: lines.append(f"PAYOFF: {pinfo}")
    for w in pw:  # payoff timing is a heuristic: a warning, never a render stop
        lines.append(f"WARNING: {w}")
    per_shot = {s["k"]: [ev for ev in (s["spec"].get("sfx") or [])] for s in tl.shots}
    last_spoken = max((s["k"] for s in tl.shots if s["sents"]), default=-1)
    sfx_warns, sfx_info = sfx_plan({k: [e.get("name", "") for e in v] for k, v in per_shot.items()}, last_spoken,
                                   story.get("music_cues") or [])
    lines.append(f"SOUND: {sfx_info}")
    lines += [f"WARNING: {w}" for w in sfx_warns]
    for ln in lines: print(ln)
    if stop and blocking and not (story.get("allow_storyboard_gaps") or story.get("allow_payoff_gaps")):
        raise SystemExit("STOP: the storyboard or payoff check failed (see messages above). Fix storyboard.md or the last shot's cue, or set "
                         "\"allow_storyboard_gaps\": true in story.json if this is intentional.")
    return blocking
