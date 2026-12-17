# V13 Example: "The Wall That Holds" (Architecture and Engineering / How It Works)

**Category:** Architecture and Engineering · **Mode:** How It Works
**Fact status:** Fiction (original mechanism story; no verified structure; no source)
**Duration:** ~60–90 s target · 10 sentences, 1 character(s), 10 shots

## Story
Anna watches the wall — and the wall holds the sky. The wall works with a keystone, not mortar.

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-architecture-bridge-arch --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (10 sentences)
- `storyboard.md` — production plan (one block per shot, Frame zero + Final payoff)
- `story.json` — cast (anna) + shots
- `sources.md` — Fiction (original; no sources cited)

> The wall and the keystone are invented; no verified structure is claimed.
