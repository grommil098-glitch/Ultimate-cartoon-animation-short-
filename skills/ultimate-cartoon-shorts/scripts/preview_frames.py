#!/usr/bin/env python3
"""V13.7 preview helper: render chosen moments of a project at full size, cropped, into one PNG contact sheet.

    python3 scripts/preview_frames.py PROJECT OUT.png SHOT:SECONDS [SHOT:SECONDS ...] [--crop x0,y0,x1,y1] [--cols N]

SECONDS is measured from the start of that shot. Default crop is the middle band of the 1920x1080 landscape frame.
Needs skia-python. Writes only OUT.png; the project is not modified."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)


def main(argv):
    import skia
    from engine import render as R, shots as SH
    args = [a for a in argv if not a.startswith("--")]; opts = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    P, out, specs = args[0], args[1], args[2:]
    crop = [int(v) for v in opts.get("crop", "300,330,1700,1010").split(",")]; cols = int(opts.get("cols", 3))
    R.setup(P); tl = R._G["tl"]; tiles = []
    for sp in specs:
        i, sec = sp.split(":"); shot = SH.build(tl.shots[int(i)], tl, R._G["cast"], R._G["env"])
        f = shot.f0 + int(float(sec) * R.FPS); f = min(f, shot.f1 - 1); fr = R.Frame(); R.draw_frame(shot, fr, f, False, False)
        tiles.append((f"shot {i} @ {sec}s", fr.image()))
    cw, ch = crop[2] - crop[0], crop[3] - crop[1]; rows = (len(tiles) + cols - 1) // cols
    surf = skia.Surface(cols * cw, rows * (ch + 30)); c = surf.getCanvas(); c.clear(skia.Color(20, 20, 26))
    for j, (label, img) in enumerate(tiles):
        x, y = (j % cols) * cw, (j // cols) * (ch + 30)
        c.drawImageRect(img, skia.Rect(*crop), skia.Rect(x, y, x + cw, y + ch), skia.SamplingOptions(skia.FilterMode.kLinear))
        c.drawString(label, x + 8, y + ch + 22, skia.Font(R.KALAM, 20), skia.Paint(Color=skia.Color(255, 255, 255)))
    surf.makeImageSnapshot().save(out, skia.kPNG); print("wrote", out, len(tiles), "frames")


if __name__ == "__main__": main(sys.argv[1:])
