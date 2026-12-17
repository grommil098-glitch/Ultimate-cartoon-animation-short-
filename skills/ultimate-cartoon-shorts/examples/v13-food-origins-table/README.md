# V13 Example: "The Salt Dish" (Food Origins / How It Works)

**Category:** Food Origins · **Mode:** How It Works
**Fact status:** Fiction (original mechanism story; no verified source)
**Duration:** ~60–90 s target · 10 sentences, 1 character(s), 10 shots

## Story
Here is how a pinch of salt becomes a dish: a pinch, rice, a knife, and a question — where did the pinch come from?

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-food-origins-table --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (10 sentences)
- `storyboard.md` — production plan (one block per shot, Frame zero + Final payoff)
- `story.json` — cast (lenora) + shots
- `sources.md` — Fiction (original; no sources cited)

> The salt and the dish are invented; no real ingredient history is claimed.
