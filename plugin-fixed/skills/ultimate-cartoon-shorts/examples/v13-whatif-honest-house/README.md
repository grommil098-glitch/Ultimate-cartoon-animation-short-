# V13 Example: "The Honest House" (What-If)

**Category:** What-If and Moral Stories (#21) · **Mode:** What-If Scenario
**Fact status:** Fiction (original; no real events, no real people)
**Duration:** ~60–90 s target · 12 sentences, 2 characters, 12 shots

## Story
In town, no house could ever tell the truth — until Lena's grandmother's home learned to
listen. Lena lies; the house answers. Elias, the liar of the town, moves in; the house
bristles. Elias learns to talk honestly, and the house blooms.

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-whatif-honest-house --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (12 sentences)
- `storyboard.md` — production plan (12 blocks, all fields filled, Frame zero + Final payoff)
- `story.json` — cast (lena, elias) + 12 shots (home set, polaroid payoff)
- `sources.md` — explicitly fiction; no claims to verify

> Storyboard rules: one sentence = one shot; one continuous location per sentence;
> the clock is a required prop; silent cards are not used (12 spoken shots).
