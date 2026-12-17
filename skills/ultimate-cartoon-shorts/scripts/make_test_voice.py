#!/usr/bin/env python3
"""Make a synthetic stand-in voice (a humming tone, NOT speech) for testing the pipeline without a recording.

    python3 scripts/make_test_voice.py <script.txt> <out.wav> [words_per_second=2.6]

Each sentence is a steady voiced tone as long as its word count needs, with a 0.9 s pause between sentences, so the
pause-based fallback aligner finds clean sentence boundaries. For tests only: final videos need the user's real voice."""
import sys, os
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from engine.timing import sentences


def main():
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    wps = float(sys.argv[3]) if len(sys.argv) > 3 else 2.6; sr = 22050
    ss = sentences(open(sys.argv[1], encoding="utf-8").read()); out = [np.zeros(int(.5 * sr))]
    for s in ss:
        dur = max(1.2, len(s.split()) / wps); t = np.arange(int(dur * sr)) / sr
        ph = 2 * np.pi * np.cumsum(120 + 18 * np.sin(2 * np.pi * .6 * t)) / sr
        car = sum(np.sin(k * ph) / k for k in range(1, 8)); env = (.65 + .35 * np.sin(2 * np.pi * 2.2 * t)) * np.minimum(1, np.minimum(t, dur - t) * 25)
        out += [(.22 * car * env / 3), np.zeros(int(.9 * sr))]
    sf.write(sys.argv[2], np.concatenate(out).astype("float32"), sr); print(f"wrote {sys.argv[2]} for {len(ss)} sentences")


if __name__ == "__main__": main()
