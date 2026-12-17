#!/usr/bin/env python3
"""V12.3 regression tests for the workflow gates: storyboard gate, payoff timing, sound plan, example storyboard.
Offline (no Skia). Each check states expected behaviour; nothing here proves a picture looks right."""
from __future__ import annotations
import os, re, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from engine import workflow as WF

FAILS = []
def check(ok, msg):
    print(("PASS: " if ok else "FAIL: ") + msg)
    if not ok: FAILS.append(msg)

BLOCK = """## Shot 0
- **Narration:** Hello there friend.
- **Location:** hall
- **Shot type:** wide
- **Character:** Bea
- **Pose:** idle
- **Action phases:** stands, runs, stops
- **Props:** none
- **Background:** sky
- **Lighting:** day
- **Camera:** push
- **Visual effects:** none
- **Environment movement:** clouds
- **SFX:** whoosh at running
- **Trigger word:** running
- **Must NOT:** text
- **Frame zero hook:** Bea at the line
## Shot 1
- **Narration:** Goodbye for now.
- **Location:** hall
- **Shot type:** closeup
- **Character:** Bea
- **Pose:** idle
- **Action phases:** turns
- **Props:** none
- **Background:** wall
- **Lighting:** day
- **Camera:** hold
- **Visual effects:** none
- **Environment movement:** none
- **SFX:** ding at goodbye
- **Trigger word:** goodbye
- **Must NOT:** text
- **Final payoff:** door closes on the last word
"""
SENT = ["Hello there friend.", "Goodbye for now."]

# storyboard gate
P = tempfile.mkdtemp()
e, w = WF.storyboard_gate(P, SENT)
check(e == [] and any("no storyboard.md" in x for x in w), "a missing storyboard is a warning, never a silent pass")
Path(P, "storyboard.md").write_text("| Sentence | Exact narration |\n|---|---|\n| 1 | Hello |\n", encoding="utf-8")
e, w = WF.storyboard_gate(P, SENT)
check(e == [] and any("table format" in x for x in w), "an older table-format storyboard is a warning, not a render stop")
Path(P, "storyboard.md").write_text(BLOCK, encoding="utf-8")
e, w = WF.storyboard_gate(P, SENT)
check(e == [] and w == [], "a complete storyboard passes the gate with no messages")
Path(P, "storyboard.md").write_text(BLOCK.replace("- **Props:** none", "- **Props:**", 1), encoding="utf-8")
e, _ = WF.storyboard_gate(P, SENT)
check(any("Props" in x and "empty" in x for x in e), "an empty required field is a gate error")
Path(P, "storyboard.md").write_text(BLOCK.replace("- **Final payoff:** door closes on the last word\n", ""), encoding="utf-8")
e, _ = WF.storyboard_gate(P, SENT)
check(any("Final payoff" in x for x in e), "a storyboard without a final payoff is a gate error")
Path(P, "storyboard.md").write_text(BLOCK.replace("- **Frame zero hook:** Bea at the line\n", ""), encoding="utf-8")
e, _ = WF.storyboard_gate(P, SENT)
check(any("Frame zero" in x for x in e), "a storyboard without a frame-zero hook is a gate error")

# payoff timing with a fake timeline (cue '+s' is seconds after the shot start)
class TL:
    def __init__(s, shots, S, spans): s.shots = shots; s.S = S; s.warn = []; s._spans = spans
    def cue(s, sh, at, default=0.0): return sh["t0"] + (float(at[1:]) if isinstance(at, str) and at.startswith("+") else 0.0)
    def out(s, v): return v
    def sent_span(s, i): return s._spans[i]
def tl_with(cue_at):
    S = {0: {"words": [{"t": 1.0}]}, 1: {"words": [{"t": 8.0}]}}; spans = {0: (0.0, 2.0), 1: (7.5, 8.5)}
    shots = [dict(k=0, spec={}, sents=[0], t0=0, t1=2, silent=False),
             dict(k=1, spec={"sfx": [{"name": "thud", "at": cue_at}]} if cue_at else {}, sents=[1], t0=4.0, t1=8.5, silent=False)]
    return TL(shots, S, spans)
check(WF.payoff_warnings(tl_with("+4.0"))[0] == [], "a payoff cued on the last word passes")
check(bool(WF.payoff_warnings(tl_with("+0.5"))[0]), "an early payoff is flagged")
check(bool(WF.payoff_warnings(tl_with("+6.0"))[0]), "a payoff after the narration ends is flagged")
pw_, _ = WF.payoff_warnings(tl_with("+0.5"))
check(pw_ and "warning" not in str(pw_).lower(), "payoff timing reports a message (its severity is decided by gate_report: warning only)")
check(bool(WF.payoff_warnings(tl_with(None))[0]), "a final shot with no cued payoff is flagged")

# sound plan
check(any("final shot" in x for x in WF.sfx_plan({0: [], 1: ["whoosh"]}, 1, [])[0]), "a twist shot with no sting or music stop is flagged")
check(not any("final shot" in x for x in WF.sfx_plan({0: [], 1: ["sting"]}, 1, [])[0]), "a sting on the final shot is accepted")
check(not any("final shot" in x for x in WF.sfx_plan({0: [], 1: []}, 1, [{"shot": 1, "at": "x"}])[0]), "a music stop counts as the twist treatment")

# audio policy must be the CLI default too (V12.3 fix: the command had -17/-9 hard-coded)
import re as _re
_main = (ROOT / "engine" / "__main__.py").read_text(encoding="utf-8")
from engine.mixlevels import MUSIC_DB, SFX_DB
check(MUSIC_DB == -6.0 and SFX_DB == -6.0, "policy constants are -6 dB for music and SFX")
check('float(arg("--music-db", MUSIC_DB))' in _main and 'float(arg("--sfx-db", SFX_DB))' in _main, "the audio command defaults to the policy constants, not -17/-9")
check(not _re.search(r'arg\("--music-db", -17\)|arg\("--sfx-db", -9\)', _main), "no old -17 / -9 defaults remain in the audio command")

# example storyboard shipped with v12.3 must lint clean
ex = ROOT / "storyboards" / "race-finish-line"
sents = re.split(r'(?<=[.!?])\s+(?=[A-Z"])', (ex / "script.txt").read_text(encoding="utf-8").strip())
e, w = WF.storyboard_lint((ex / "storyboard.md").read_text(encoding="utf-8"), sents)
check(e == [] and w == [], f"the Race example storyboard lints clean ({len(e)} errors, {len(w)} warnings)")
check(len(WF.storyboard_blocks((ex / "storyboard.md").read_text(encoding="utf-8"))) >= 12, "the Race example storyboard has at least 12 shots")

# cast similarity is part of the plan checks
check(bool(WF.look_similarity_warnings({"a": {"color": "#3B4660", "hair": "short", "outfit": "suit"}, "b": {"color": "#3C4661", "hair": "short", "outfit": "suit"}})),
      "near-identical characters are flagged by the plan check")

print(f"\nV12.3 gate tests: {'FAILED (' + str(len(FAILS)) + ')' if FAILS else 'all passed'}")
sys.exit(1 if FAILS else 0)
