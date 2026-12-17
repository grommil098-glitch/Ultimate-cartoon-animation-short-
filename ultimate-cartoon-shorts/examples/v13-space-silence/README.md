# V13 Example: "The Silence in the Station" (Space Discoveries / Mystery Reveal)

**Category:** Space Discoveries · **Mode:** Mystery Reveal
**Fact status:** Fiction (original; no real station, no real crew, no real event)
**Duration:** ~60–90 s target · 10 sentences, 1 character, 10 shots

## Story
An orbital station crew falls silent for six hours. Everyone assumes the reactor — but the
reactor is fine. A "ghost signature" appears in the external science, Earth radios go unanswered,
and Mira walks the observation deck and sees nothing at all. The cause is never found.

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-space-silence --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (10 sentences)
- `storyboard.md` — production plan (one block per shot, Frame zero + Final payoff)
- `story.json` — cast (mira) + 10 shots (space_station set, polaroid payoff)
- `sources.md` — fiction; no claims to verify

> Honesty note: the reveal is "no answer" — the story must not pretend the cause is known.
> That is the honest ending of a mystery-reveal mode.
