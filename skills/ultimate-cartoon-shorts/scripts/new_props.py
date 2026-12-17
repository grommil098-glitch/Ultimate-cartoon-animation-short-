#!/usr/bin/env python3
"""Project-local props ("prop request").
  python3 scripts/new_props.py <P> --stub NAME --desc "what it is" [--alias a,b] [--pattern REGEX]   # add a stub to <P>/props_custom.py
  python3 scripts/new_props.py <P>                      # register + render <P>/prop_preview.png + write <P>/new_props.json and <P>/NEW_PROPS.md
After the stub, edit the function body (dark inked style) and rerun the second form; LOOK at prop_preview.png before saying it works."""
import argparse, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
HEADER = '"""Project-local props. Loaded automatically by the engine when this file sits in the project folder."""\nfrom engine.props import prop\nfrom engine.kit import *   # oval circ rect poly line LW INK ...\n\n'
STUB = '''
@prop("{name}", desc="{desc}", aliases={aliases}, pattern=r"{pattern}")
def ic_{name}(c, t, o):
    # ~300 px wide at scale 1, centred on (0, 0); the ground shadow is drawn for you. t = seconds (use only for a gentle bob).
    # helpers: oval(c,x0,y0,x1,y1,fill,lw) circ(c,x,y,r,fill,lw) rect(c,x0,y0,x1,y1,fill,lw) poly(c,[(x,y),..],fill,lw) line(c,x0,y0,x1,y1,w,color)
    # style: near-black outline (LW), flat colours, hard shapes, no gradients; round simple forms like the other props.
    oval(c, -120, -60, 120, 100, '#B0B0B0', LW)
'''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--stub"); ap.add_argument("--desc", default=""); ap.add_argument("--alias", default=""); ap.add_argument("--pattern", default="")
    a = ap.parse_args(); P = os.path.abspath(a.project); os.makedirs(P, exist_ok=True); f = os.path.join(P, "props_custom.py")
    if a.stub:
        name = a.stub.strip().lower()
        if not re.fullmatch(r"[a-z][a-z0-9_]*", name): print("STOP: name must be lowercase snake_case"); return 2
        vocab = json.load(open(os.path.join(ROOT, "handoff", "vocab.json")))
        if name in vocab["icons"] or name in vocab["prop_aliases"]: print(f"STOP: '{name}' already exists in the engine - reuse it."); return 2
        if os.path.exists(f) and f'@prop("{name}"' in open(f, encoding="utf-8").read(): print(f"STOP: '{name}' is already in {f}"); return 2
        al = [x.strip() for x in a.alias.split(",") if x.strip()]; pat = a.pattern or ("\\b" + name.replace("_", " ?") + "s?\\b")
        body = STUB.format(name=name, desc=a.desc.replace('"', "'") or name, aliases=repr(tuple(al)), pattern=pat)
        is_new = not os.path.exists(f)   # check BEFORE open(): opening in append mode creates the file
        open(f, "a", encoding="utf-8").write((HEADER if is_new else "") + body)
        print(f"stub added to {f}. Edit ic_{name}, then run: python3 scripts/new_props.py {P}"); return 0
    if not os.path.exists(f): print(f"STOP: {f} not found. Add a stub first (--stub NAME --desc ...)."); return 2
    from engine import props
    props.load_project_props(P)
    names = sorted(props.CUSTOM_DESC)
    if not names: print("STOP: props_custom.py registered no props"); return 2
    import skia
    from engine.kit import fp
    cols = min(3, len(names)); rows = (len(names) + cols - 1) // cols; CW, CH = 480, 520
    surf = skia.Surface(cols * CW, rows * CH); c = surf.getCanvas(); c.clear(skia.Color(24, 24, 34))
    font = skia.Font(skia.Typeface(None), 26); paint = skia.Paint(Color=skia.Color(235, 235, 235), AntiAlias=True)
    errors = []
    for k, n in enumerate(names):
        c.save(); c.translate((k % cols) * CW, (k // cols) * CH); c.clipRect(skia.Rect(0, 0, CW, CH))
        try: props.draw_prop(c, n, 240, 250, 0.95, 0.6)
        except Exception as ex: errors.append(f"{n}: {type(ex).__name__}: {ex}")
        c.drawString(n, 16, CH - 18, font, paint); c.restore()
    img = surf.makeImageSnapshot(); out = os.path.join(P, "prop_preview.png"); img.save(out, skia.kPNG)
    man = {"props": [{"name": n, "description": props.CUSTOM_DESC[n], "aliases": sorted(x for x, y in props.CUSTOM_ALIASES.items() if y == n),
                      "patterns": list(props.CUSTOM_PATTERNS.get(n, ()))} for n in names]}
    json.dump(man, open(os.path.join(P, "new_props.json"), "w"), indent=1)
    lines = ["# NEW PROPS (paste this into ChatGPT, then continue with the 4 files)", "",
             "These props now exist in the engine for THIS video. Add them to your valid prop list and use them like any other prop:", ""]
    for p in man["props"]:
        lines.append(f"- **{p['name']}** - {p['description']}" + (f" (aliases: {', '.join(p['aliases'])})" if p["aliases"] else "") + f'. Use: "props": [{{"icon": "{p["name"]}", "x": 960, "y": 760, "scale": 0.8, "at": "<spoken word>"}}]')
    lines += ["", "Rule: if the narration names one of these objects, that shot must draw it with props, or the render stops.", "Keep props_custom.py in the project folder: the engine loads it automatically."]
    open(os.path.join(P, "NEW_PROPS.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"registered {len(names)} prop(s): {', '.join(names)}\npreview: {out}  <- LOOK at it before saying the props work\nwrote new_props.json and NEW_PROPS.md")
    for e in errors: print("DRAW ERROR:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
