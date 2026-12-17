# V13 Example: "The Tomb That Did Not Add Up" (Mysteries and Archaeological Discoveries / Mystery Reveal)

**Category:** Mysteries and Archaeological Discoveries · **Mode:** Mystery Reveal
**Fact status:** Legend / fiction (original mystery; no documented tomb; no source)
**Duration:** ~60–90 s target · 10 sentences, 1 character(s), 10 shots

## Story
Leya traces the site map — a tomb that did not add up. The shape was wrong; the inscription was the map; the tomb was never found.

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-mysteries-tomb-inscription --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (10 sentences)
- `storyboard.md` — production plan (one block per shot, Frame zero + Final payoff)
- `story.json` — cast (leya) + shots
- `sources.md` — Legend / fiction (original; no sources cited)

> The tomb, the map and leya are invented; no real archaeological claim is made.
