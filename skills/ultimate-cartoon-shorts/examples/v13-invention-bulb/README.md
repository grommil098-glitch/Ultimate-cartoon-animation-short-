# V13 Example: "The Bulb That Changed Everything" (Inventions / How It Works)

**Category:** Inventions that Changed the World · **Mode:** How It Works
**Fact status:** Honest mechanism story — UNCERTAIN: dates/inventor are not verified
**Duration:** ~60 s target · 10 sentences, 1 character, 10 shots

## Story
The light bulb as the mechanism that rewrote the day — the thin filament, the glow, the
day lit on demand. No dates, no inventor names: the mechanism is the story.

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-invention-bulb --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (10 sentences)
- `storyboard.md` — production plan (one block per shot, Frame zero + Final payoff)
- `story.json` — cast (nora) + 10 shots (street set, polaroid payoff)
- `sources.md` — explicitly UNCERTAIN — no sources verified in this session

> The exact dates and inventor are NOT claimed. A factual example is only as honest as
> its sources — this one claims none.
