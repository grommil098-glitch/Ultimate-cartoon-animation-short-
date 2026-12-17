#!/usr/bin/env python3
"""Prop + set scan (V13.5): find props AND backgrounds (sets) the story uses that the engine cannot draw, and draft <P>/prop_request.md for Claude.
  python3 scripts/prop_scan.py <P>            # report only
  python3 scripts/prop_scan.py <P> --write    # also write <P>/prop_request.md (or prop_request_auto.md if one already exists)

It reads <P>/script.txt, <P>/story.json (props, icons, required_props) and <P>/asset_check.md (UNSUPPORTED rows).
Safety net for ChatGPT's PROP CHECK: if ChatGPT forgot to ask for a prop, import_handoff.py calls this and the user can
say PROP REQUEST with the drafted file. Needs no Skia, no ffmpeg, no voice. Exit 0 = nothing missing, 1 = props missing."""
import argparse, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
MAX_PER_REQUEST = 3


def known_names(P, vocab):
    """Every prop name/alias the engine (plus this project's props_custom.py / new_props.json) can draw."""
    names = set(vocab["icons"]) | set(vocab["prop_aliases"])
    mp = os.path.join(P, "new_props.json")
    if os.path.exists(mp):
        for p in json.load(open(mp, encoding="utf-8")).get("props", []):
            names.add(p["name"]); names.update(p.get("aliases", []))
    pc = os.path.join(P, "props_custom.py")
    if os.path.exists(pc): names.update(re.findall(r'@prop\(\s*["\']([a-z][a-z0-9_]*)["\']', open(pc, encoding="utf-8").read()))
    return names


def shot_text(sh, sents):
    from import_handoff import srange
    r = srange(sh)
    if not r: return ""
    return " ".join(sents[i] for i in range(r[0], r[1] + 1) if 0 <= i < len(sents))


def scan(P, story=None, sents=None):
    """Return (missing, review). missing = [{name, shots, sentences, text}], review = UNSUPPORTED lines from asset_check.md."""
    import import_handoff as H
    if story is None:
        sp = next((os.path.join(P, n) for n in ("story.json", "story_from_chatgpt.json", "chatgpt_reply.txt") if os.path.exists(os.path.join(P, n))), None)
        story = H.extract_json(open(sp, encoding="utf-8").read()) if sp else None
    if sents is None:
        sc = os.path.join(P, "script.txt"); sents = H.split_sentences(open(sc, encoding="utf-8").read())[0] if os.path.exists(sc) else []
    known = known_names(P, H.V); miss = {}
    for i, sh in enumerate((story or {}).get("shots", []) if isinstance(story, dict) else []):
        used = [p.get("icon") for p in sh.get("props") or [] if isinstance(p, dict)] + [x.get("name") for x in sh.get("icons") or [] if isinstance(x, dict)]
        used += [x if isinstance(x, str) else (x or {}).get("name") for x in sh.get("required_props") or []]
        for n in used:
            if not n or n in known: continue
            m = miss.setdefault(n, {"name": n, "shots": [], "sentences": [], "text": []})
            r = H.srange(sh)
            if i not in m["shots"]: m["shots"].append(i)
            if r: m["sentences"] += [k for k in range(r[0], r[1] + 1) if k not in m["sentences"]]
            t = shot_text(sh, sents)
            if t and t not in m["text"]: m["text"].append(t)
    review = []
    ac = os.path.join(P, "asset_check.md")
    if os.path.exists(ac):
        review = [re.sub(r"^[\s>*\-|#]+", "", l).strip() for l in open(ac, encoding="utf-8").read().splitlines() if "unsupported" in l.lower()]
    return list(miss.values()), review


def known_sets(P, vocab):
    names = set(vocab["sets"])
    mp = os.path.join(P, "new_sets.json")
    if os.path.exists(mp):
        for x in json.load(open(mp, encoding="utf-8")).get("sets", []): names.add(x["name"]); names.update(x.get("aliases", []))
    pc = os.path.join(P, "sets_custom.py")
    if os.path.exists(pc): names.update(re.findall(r'@set_background\(\s*["\']([a-z][a-z0-9_]*)["\']', open(pc, encoding="utf-8").read()))
    return names


def scan_sets(P, story=None, sents=None):
    """-> [{name, shots, sentences, text}] for every `set` named in story.json that the engine (plus sets_custom.py / new_sets.json) cannot draw."""
    import import_handoff as H
    if story is None:
        sp = next((os.path.join(P, n) for n in ("story.json", "story_from_chatgpt.json", "chatgpt_reply.txt") if os.path.exists(os.path.join(P, n))), None)
        story = H.extract_json(open(sp, encoding="utf-8").read()) if sp else None
    if sents is None:
        sc = os.path.join(P, "script.txt"); sents = H.split_sentences(open(sc, encoding="utf-8").read())[0] if os.path.exists(sc) else []
    known = known_sets(P, H.V); miss = {}
    for i, sh in enumerate((story or {}).get("shots", []) if isinstance(story, dict) else []):
        n = sh.get("set")
        if not isinstance(n, str) or not n or n in known: continue
        m = miss.setdefault(n, {"name": n, "shots": [], "sentences": [], "text": []}); r = H.srange(sh)
        if i not in m["shots"]: m["shots"].append(i)
        if r: m["sentences"] += [k for k in range(r[0], r[1] + 1) if k not in m["sentences"]]
        t = shot_text(sh, sents)
        if t and t not in m["text"]: m["text"].append(t)
    return list(miss.values())


def render(P, missing, review, title, msets=()):
    L = [f"# PROP REQUEST - {title}", "", "Drafted automatically by scripts/prop_scan.py: the story.json uses these names, which the engine cannot draw yet.",
         "Claude: apply Step P. Refuse any prop that an existing prop, a label or a document can show. Fill in any 'Looks like' line that says TO DECIDE.", ""]
    for k, m in enumerate(missing[:MAX_PER_REQUEST], 1):
        nm = re.sub(r"[^a-z0-9]+", "_", m["name"].lower()).strip("_") or "new_prop"
        L += [f"## {k}. {nm}", f"- Needed in: shot(s) {', '.join(str(s) for s in m['shots'])}, sentence(s) {', '.join(str(s) for s in m['sentences']) or '?'}: \"{' / '.join(m['text'])[:300]}\"",
              f"- Looks like: TO DECIDE - a simple round-form '{m['name'].replace('_', ' ')}' in the dark inked style (flat colours, near-black outline, about 300 px wide next to a character)",
              "- Why no existing prop works: the name is not in the engine's prop list and nothing existing matches it", f"- Suggested aliases: {m['name']}" if m["name"] != nm else "- Suggested aliases: (none)", ""]
    if len(missing) > MAX_PER_REQUEST:
        L += ["## Later (more than 3 are missing; do these in a second PROP REQUEST)"] + [f"- {m['name']} (shots {', '.join(str(s) for s in m['shots'])})" for m in missing[MAX_PER_REQUEST:]] + [""]
    if msets:
        L += ["# BACKGROUNDS (sets) the engine cannot draw", "Claude: apply Step P for sets (scripts/new_sets.py). Prefer an existing set (see vocab) when the place is close enough; otherwise draw it.", ""]
        for k, m in enumerate(msets[:MAX_PER_REQUEST], 1):
            nm = re.sub(r"[^a-z0-9]+", "_", m["name"].lower()).strip("_") or "new_set"
            L += [f"## SET {k}. {nm}", f"- Needed in: shot(s) {', '.join(str(x) for x in m['shots'])}, sentence(s) {', '.join(str(x) for x in m['sentences']) or '?'}: \"{' / '.join(m['text'])[:300]}\"",
                  "- Looks like: TO DECIDE - the real place the narration describes, drawn like the other sets (flat colours, near-black outline, perspective floor, furniture/props the narration names)",
                  "- Must contain: TO DECIDE - only what the narration or visual_intent names (no random items)", ""]
    if review:
        L += ["## Review only (asset_check.md rows marked UNSUPPORTED; request a prop only if the narration names it and a label/document cannot show it)"] + [f"- {r}" for r in review[:12]] + [""]
    return "\n".join(L)


def write_request(P, missing, review, msets=()):
    path = os.path.join(P, "prop_request.md")
    if os.path.exists(path): path = os.path.join(P, "prop_request_auto.md")   # never overwrite a request ChatGPT wrote
    title = os.path.basename(P.rstrip("/")) or "video"; open(path, "w", encoding="utf-8").write(render(P, missing, review, title, msets) + "\n")
    return path


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--write", action="store_true"); a = ap.parse_args(); P = os.path.abspath(a.project)
    missing, review = scan(P); msets = scan_sets(P)
    if msets: print(f"SET SCAN: {len(msets)} background name(s) used but not drawable: " + ", ".join(m["name"] for m in msets))
    if not missing and not msets:
        print("PROP SCAN: every prop and set in story.json exists in the engine or in this project's props_custom.py / sets_custom.py.")
        if review: print("asset_check.md still lists UNSUPPORTED rows (review only):"); [print(" -", r) for r in review[:12]]
        return 0
    if missing: print(f"PROP SCAN: {len(missing)} prop name(s) used but not drawable: " + ", ".join(m["name"] for m in missing))
    if a.write:
        path = write_request(P, missing, review, msets)
        print(f"drafted {path}. Next: say PROP REQUEST (Claude draws the props), or paste the FIX LIST to ChatGPT if you would rather use a label or an existing prop.")
    else: print("Run again with --write to draft prop_request.md.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
