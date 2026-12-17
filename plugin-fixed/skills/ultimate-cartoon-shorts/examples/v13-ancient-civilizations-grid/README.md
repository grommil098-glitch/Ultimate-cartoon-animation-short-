# V13 Example: "The Grid That Never Faded" (Ancient Civilizations / Mini Documentary)

**Category:** Ancient Civilizations · **Mode:** Mini Documentary
**Fact status:** Fiction (original; no real civilisation, no real map-maker)
**Duration:** ~60–90 s target · 10 sentences, 1 character(s), 10 shots

## Story
In a city long forgotten, a map-maker named Aia begins to trace the old streets — a survey grid that she cannot finish. The city kept its feeling; the grid could not hold it.

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-ancient-civilizations-grid --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (10 sentences)
- `storyboard.md` — production plan (one block per shot, Frame zero + Final payoff)
- `story.json` — cast (eira) + shots
- `sources.md` — Fiction (original; no sources cited)

> The story is a persona-true fiction: Aia is invented, the city is invented, and no real civilisation is claimed.
