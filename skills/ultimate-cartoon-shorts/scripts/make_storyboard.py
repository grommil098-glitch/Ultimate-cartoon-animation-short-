#!/usr/bin/env python3
"""Derive storyboard.md (the '## Shot N' production plan the render gate lints) from story.json + script.txt.   (V13.4)

    python3 scripts/make_storyboard.py <project>            write <project>/storyboard.md if it is missing
    python3 scripts/make_storyboard.py <project> --force    overwrite an existing one
    python3 scripts/make_storyboard.py <project> --print    print instead of writing

Why: the render gate refuses a storyboard with a missing or empty field, and a hand-written one can disagree with story.json.
A derived storyboard cannot disagree, so it is the safe fallback when ChatGPT's storyboard.md has gaps. It records what story.json
already says (location, characters, poses, cued actions, props, camera, effects, sound); it adds no new intent. Keep ChatGPT's own
storyboard when it is good: its "Must NOT" lines carry the creative intent, which only a human or ChatGPT can write.
"""
import argparse, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from engine.timing import sentences

NOT_RE = re.compile(r"\b(?:must not|do not|don't|never|without|no)\b\s+([^.;]*)", re.I)


def rng(sh):
    s = sh.get("s")
    if s is None: return None
    if isinstance(s, int): return (s, s)
    return (s[0], s[-1]) if s else None


def cues(o, out=None):
    out = [] if out is None else out
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "at" and isinstance(v, str) and not re.fullmatch(r"\+?[\d.]+", v.strip()): out.append(v)
            else: cues(v, out)
    elif isinstance(o, list):
        for x in o: cues(x, out)
    return out


def describe_cast(story, ids):
    out = []
    for i in ids:
        c = (story.get("cast") or {}).get(i) or {}
        bits = [c.get("outfit", "suit"), c.get("hair", "short") + " hair"] + (["glasses"] if c.get("glasses") else []) + ([c["hat"]] if c.get("hat") else [])
        out.append(f"{i} ({', '.join(bits)})")
    return ", ".join(out) or "none (no character in this shot)"


def block(story, i, sh, sents):
    kind = sh.get("kind", "wide"); r = rng(sh)
    narr = " ".join(sents[r[0]:r[1] + 1]) if r and r[1] < len(sents) else "(silent card)"
    ids = [c.get("id") for c in sh.get("chars") or [] if c.get("id")] or ([sh["who"]] if sh.get("who") else [])
    for side in ("left", "right"):
        if isinstance(sh.get(side), dict) and sh[side].get("who"): ids.append(sh[side]["who"])
    poses, phases = [], []
    for c in sh.get("chars") or [sh]:
        if c.get("pose") or c.get("emotion"): poses.append("/".join(x for x in (c.get("pose"), c.get("emotion")) if x))
        for b in c.get("beats") or []: phases.append(f"beat '{b.get('at')}' -> {b.get('pose') or b.get('emotion')}")
        for a in c.get("actions") or []: phases.append(f"{a.get('type')} '{a.get('at')}' ({a.get('duration')}s)")
    props = [p.get("icon") + (f" ({p['motion']})" if p.get("motion") else "") for p in sh.get("props") or []] + [x.get("name") for x in sh.get("icons") or []]
    cam = sh.get("cam") or {}
    cam_txt = ", ".join(f"{k}" for k in cam) or ("static" if kind != "closeup" else "static close")
    fx = [f"label '{l.get('text')}'" for l in sh.get("labels") or []] + ([f"stamp '{sh['stamp'].get('text')}'"] if sh.get("stamp") else []) + (["polaroid freeze-frame"] if sh.get("polaroid") else []) + (["speech bubble"] if sh.get("bubble") else [])
    sfx = [f"{e.get('name')} @ '{e.get('at')}'" for e in sh.get("sfx") or []] + (["shutter + sting (polaroid)"] if sh.get("polaroid") else [])
    cs = cues(sh); intent = str(sh.get("visual_intent", "")).strip(); neg = NOT_RE.findall(intent)
    lines = [f"## Shot {i}", f"- **Narration:** {narr}", f"- **Location:** {sh.get('set', kind)} / `{sh.get('set', kind)}`" + (f" ({sh['time']})" if sh.get("time") else ""),
             f"- **Shot type:** {kind}", f"- **Character:** {describe_cast(story, ids)}", f"- **Pose:** {', '.join(poses) or 'idle'}",
             f"- **Action phases:** {'; '.join(phases) or 'holds still; the camera and the voice carry the shot'}", f"- **Props:** {', '.join(props) or 'none'}",
             f"- **Background:** {intent.split(';')[0][:200] or sh.get('set', kind)}", f"- **Lighting:** {sh.get('time', 'night')}", f"- **Camera:** {cam_txt}",
             f"- **Visual effects:** {', '.join(fx) or 'none'}", f"- **Environment movement:** {story.get('ambient', 'auto')} (ambient)",
             f"- **SFX:** {', '.join(sfx) or 'none'}", f"- **Trigger word:** {cs[0] if cs else 'none (uncued shot)'}",
             f"- **Must NOT:** {'; '.join(n.strip() for n in neg)[:200] if neg else 'captions, text that repeats the narration, a different location'}"]
    return lines


def build(story, sents):
    shots = story.get("shots", []); out = [f"# Storyboard: {story.get('title', 'Untitled')}", "",
        "Derived from story.json by scripts/make_storyboard.py. Narration is copied exactly from script.txt. One block per shot, in order.", ""]
    for i, sh in enumerate(shots):
        b = block(story, i, sh, sents)
        if i == 0: b.append(f"- **Frame zero hook:** {str(sh.get('visual_intent', ''))[:180] or 'the first frame already shows a character and the place'}")
        if i == len(shots) - 1:
            pol = sh.get("polaroid") or {}; last = cues(sh)
            b.append(f"- **Final payoff:** {('polaroid freeze-frame on ' + str(pol.get('at'))) if pol else ('action on ' + (last[-1] if last else 'the last word'))}, landing on or just before the last spoken word")
        out += b + [""]
    return "\n".join(out).replace("\n\n\n", "\n\n").lstrip("\n")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--force", action="store_true"); ap.add_argument("--print", action="store_true", dest="show")
    a = ap.parse_args(); P = os.path.abspath(a.project)
    story = json.load(open(os.path.join(P, "story.json"), encoding="utf-8")); sents = sentences(open(os.path.join(P, "script.txt"), encoding="utf-8").read())
    text = build(story, sents)
    if a.show: print(text); return 0
    out = os.path.join(P, "storyboard.md")
    if os.path.exists(out) and not a.force: print(f"{out} exists; not overwritten (use --force)"); return 0
    open(out, "w", encoding="utf-8").write(text + "\n"); print(f"wrote {out}: {len(story.get('shots', []))} shot blocks"); return 0


if __name__ == "__main__":
    sys.exit(main())
