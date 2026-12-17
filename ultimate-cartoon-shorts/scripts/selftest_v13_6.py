#!/usr/bin/env python3
"""V13.6 tests: low-request workflow (one approval, S3-S6 automatic, prop_request only when needed, resume)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ok = fail = 0
def check(name, cond):
    global ok, fail
    if cond: ok += 1; print("PASS:", name)
    else: fail += 1; print("FAIL:", name)
rd = lambda *p: open(os.path.join(ROOT, *p), encoding="utf-8").read()
ins, c1, st, sk = rd("chatgpt-pack", "CHATGPT_INSTRUCTIONS.md"), rd("chatgpt-pack", "FREE_PASTE_1_START.md"), rd("chatgpt-pack", "00_START_HERE.md"), rd("SKILL.md")
check("one approval gate; APPROVE authorizes the whole S3-S6 workflow", "ONE approval gate" in ins and "authorizes the complete S3-S6 workflow" in ins and "TWO approval gates" not in ins)
check("no per-stage, script or storyboard approval is requested", "Never ask for another approval for a stage" in ins and "Reply APPROVE, or tell me what to change" not in ins)
check("S3, S4, S5, S6 are defined in order", all(x in ins for x in ("S3 story development", "S4 storyboard development", "S5 asset and prop audit", "S6 final production files")))
check("length is settled inside the single approval (APPROVE 1/2/3/4)", "APPROVE 1/2/3/4" in ins and "30-60 s (75-150 words)" in ins and "120-150 s (300-375)" in ins)
check("communication rules: no progress reports, combine findings, message only when needed", all(x in ins for x in ("do not send progress reports", "combine related findings in one message", "Send a message only for")))
check("prop request lists only missing props, does not change narration/storyboard, then waits", "List ONLY what is missing" in ins and "do not change the narration or storyboard just to avoid a missing prop" in ins and "Do not write story.json while a requested prop or set is outstanding" in ins)
check("after the user's props: continue straight to S6, never restart S3-S5", "continue straight with step 7 (S6)" in ins and "Do not restart S3, S4 or S5 unless a real error requires it" in ins)
check("interruption: progress note has last completed stage, next unfinished operation, missing assets", all(x in ins for x in ("last completed stage", "next unfinished operation", "missing assets or unresolved issues", "Never repeat a finished stage")))
check("final delivery verifies all five files and reports warnings honestly", "Verify that all five files exist" in ins and "warnings stated honestly" in ins)
check("original rules survive (analysis, valid names, quality control, parts, prop/set check)", all(x in ins for x in ("SCRIPT ANALYSIS", "FINAL QUALITY CONTROL", "story_part1.json", "PROP CHECK", "SET CHECK", "STORY_JSON_GUIDE")))
check("paste card 1 carries the same workflow and stays pasteable", "ONE approval gate" in c1 and "Ready. Paste the idea card you chose." in c1 and len(c1) < 22000)
check("START HERE describes one approval and the single expected interruption", "ONE approval" in st and "The only expected interruption" in st)
check("Claude side: low-request rules, checkpoint resume, no per-stage approvals", "Low-request rules (V13.6" in sk and "Never repeat a finished stage" in sk and "checkpoint.py <P> --show" in sk)
print(f"\n{ok} passed, {fail} failed"); sys.exit(1 if fail else 0)
