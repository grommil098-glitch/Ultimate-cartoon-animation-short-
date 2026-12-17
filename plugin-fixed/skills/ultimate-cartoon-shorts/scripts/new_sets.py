#!/usr/bin/env python3
"""Project-local backgrounds ("set request", V13.5).
  python3 scripts/new_sets.py <P> --stub NAME --desc "what the place is" [--alias a,b]   # add a stub to <P>/sets_custom.py
  python3 scripts/new_sets.py <P>      # register + render <P>/set_preview.png + write <P>/new_sets.json and <P>/NEW_SETS.md
After the stub, edit the function body (flat colours, near-black outline, perspective floor like the other sets) and rerun the second form;
LOOK at set_preview.png (each set with a character standing in it) before saying it works."""
import argparse, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
HEADER = '"""Project-local sets. Loaded automatically by the engine when this file sits in the project folder."""\nfrom engine.sets import set_background, AMBIENT, sky, cloud, window, plant, frame_pic, rug, street_lamp\nfrom engine.kit import *   # rect oval circ poly line label fp ink W H LW INK ...\n\n'
STUB = '''
@set_background("{name}", desc="{desc}", aliases={aliases})
def set_{name}(c, o):
    # Draw the WHOLE background on the 1920x1080 design canvas, 900 px past every edge (the camera can zoom and pan).
    # Typical layout: back wall / sky to y~900, floor below, perspective seams from the vanishing point (960, 890).
    # o.get('time', 'day') is 'day' | 'dusk' | 'night'. Characters stand at y~1030 (floor), x 500-1450, so keep that band readable.
    # style: near-black outline (LW), flat colours, no gradients, the same simple shapes as the built-in sets. Only things the narration names.
    time = o.get('time', 'day')
    c.drawRect(skia.Rect(-900, -700, W + 900, 900), fp('#CFC8B8'))
    c.drawRect(skia.Rect(-900, 900, W + 900, H + 600), fp('#A39B86'))
    for x in range(-700, 2700, 240): c.drawLine(960, 900, x, H + 400, ink(2.5, '#857D69'))
    return dict(floor=1030, ambient=AMBIENT[time], lights=[('pool', 960, 520, 1200, .3)], bulbs=[], spots=[(500, 1030), (960, 1030), (1450, 1030)])
'''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--stub"); ap.add_argument("--desc", default=""); ap.add_argument("--alias", default="")
    a = ap.parse_args(); P = os.path.abspath(a.project); os.makedirs(P, exist_ok=True); f = os.path.join(P, "sets_custom.py")
    if a.stub:
        name = a.stub.strip().lower()
        if not re.fullmatch(r"[a-z][a-z0-9_]*", name): print("STOP: name must be lowercase snake_case"); return 2
        vocab = json.load(open(os.path.join(ROOT, "handoff", "vocab.json")))
        if name in vocab["sets"]: print(f"STOP: '{name}' already exists in the engine - reuse it."); return 2
        if os.path.exists(f) and f'@set_background("{name}"' in open(f, encoding="utf-8").read(): print(f"STOP: '{name}' is already in {f}"); return 2
        al = [x.strip() for x in a.alias.split(",") if x.strip()]
        bad = [x for x in al if x in vocab["sets"]]
        if bad: print(f"STOP: alias {bad} already an engine set"); return 2
        body = STUB.format(name=name, desc=a.desc.replace('"', "'") or name, aliases=repr(tuple(al)))
        is_new = not os.path.exists(f)
        open(f, "a", encoding="utf-8").write((HEADER if is_new else "") + body)
        print(f"stub added to {f}. Edit set_{name}, then run: python3 scripts/new_sets.py {P}"); return 0
    if not os.path.exists(f): print(f"STOP: {f} not found. Add a stub first (--stub NAME --desc ...)."); return 2
    from engine import sets
    sets.load_project_sets(P)
    names = sorted(sets.CUSTOM_SET_DESC)
    if not names: print("STOP: sets_custom.py registered no sets"); return 2
    import skia
    from engine.kit import fp, W, H
    cols = min(2, len(names)); rows = (len(names) + cols - 1) // cols; CW, CH = 960, 540
    surf = skia.Surface(cols * CW, rows * CH); c = surf.getCanvas(); c.clear(skia.Color(24, 24, 34))
    font = skia.Font(skia.Typeface(None), 30); paint = skia.Paint(Color=skia.Color(235, 235, 235), AntiAlias=True); errors = []
    for k, n in enumerate(names):
        c.save(); c.translate((k % cols) * CW, (k // cols) * CH); c.clipRect(skia.Rect(0, 0, CW, CH)); c.scale(CW / W, CH / H)
        try:
            info = sets.SETS[n](c, {"time": "day"}); fl = (info or {}).get("floor", 1030)
            if not isinstance(info, dict) or "floor" not in info: errors.append(f"{n}: must return a dict with 'floor' (and ambient, lights, bulbs, spots)")
            c.drawOval(skia.Rect(900, fl - 30, 1020, fl + 30), fp((0, 0, 0), 70)); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(900, fl - 330, 1020, fl), 40, 40), fp('#D94F3A'))   # scale reference: a character-sized figure
            c.drawCircle(960, fl - 390, 70, fp('#F0C890'))
        except Exception as ex: errors.append(f"{n}: {type(ex).__name__}: {ex}")
        c.restore(); c.drawString(n, 16 + (k % cols) * CW, (k // cols) * CH + CH - 18, font, paint)
    out = os.path.join(P, "set_preview.png"); surf.makeImageSnapshot().save(out, skia.kPNG)
    man = {"sets": [{"name": n, "description": sets.CUSTOM_SET_DESC[n], "aliases": sorted(x for x, y in sets.CUSTOM_SET_ALIASES.items() if y == n)} for n in names]}
    json.dump(man, open(os.path.join(P, "new_sets.json"), "w"), indent=1)
    lines = ["# NEW SETS (paste this into ChatGPT, then continue with the 4 files)", "", "These backgrounds now exist in the engine for THIS video. Add them to your valid set list and use them like any other set:", ""]
    for s_ in man["sets"]:
        lines.append(f"- **{s_['name']}** - {s_['description']}" + (f" (aliases: {', '.join(s_['aliases'])})" if s_["aliases"] else "") + f'. Use: "set": "{s_["name"]}"')
    lines += ["", "Rule: a shot that happens in one of these places must use its set, never void/black.", "Keep sets_custom.py in the project folder: the engine loads it automatically."]
    open(os.path.join(P, "NEW_SETS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"registered {len(names)} set(s): {', '.join(names)}\npreview: {out}  <- LOOK at it before saying the sets work\nwrote new_sets.json and NEW_SETS.md")
    for e in errors: print("DRAW ERROR:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
