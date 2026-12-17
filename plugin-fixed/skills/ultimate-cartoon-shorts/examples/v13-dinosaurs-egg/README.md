# V13 Example: "The Empty Egg" (Dinosaurs and Prehistory / Mystery Reveal)

**Category:** Dinosaurs and Prehistory · **Mode:** Mystery Reveal
**Fact status:** Fiction (original mechanism story; no real discovery; no verified source)
**Duration:** ~60–90 s target · 10 sentences, 1 character(s), 10 shots

## Story
On a quiet dawn, a field researcher pauses on a fossil egg that looks empty — a shape with no answer. The excavation never touches it.

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-dinosaurs-egg --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (10 sentences)
- `storyboard.md` — production plan (one block per shot, Frame zero + Final payoff)
- `story.json` — cast (dana) + shots
- `sources.md` — Fiction (original; no sources cited)

> The egg and the researcher are invented; no real discovery is claimed; the answer is never given.
