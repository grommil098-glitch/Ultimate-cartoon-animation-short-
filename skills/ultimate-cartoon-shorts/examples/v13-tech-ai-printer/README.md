# V13 Example: "The Printer That Changed the Page" (Technology & AI / Versus Comparison)

**Category:** Technology & AI · **Mode:** Versus Comparison (before vs after handwriting)
**Fact status:** Honest mechanism story — UNCERTAIN: no dates, no names, no companies
**Duration:** ~60 s target · 9 sentences, 1 character, 9 shots

## Story
Before the printer, every page was copied by hand. Then the printer let one page become hundreds —
fast, clean, repeatable. The handwriting left the page. The machines did not replace the writer —
they rewrote the day.

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-tech-ai-printer --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (9 sentences)
- `storyboard.md` — production plan (one block per shot, Frame zero + Final payoff)
- `story.json` — cast (maya) + 9 shots (office set, polaroid payoff)
- `sources.md` — explicitly UNCERTAIN — no sources verified in this session

> Honesty note: "before vs after" is a comparison of mechanism, not a dated history.
> No dates, names or companies are claimed.
