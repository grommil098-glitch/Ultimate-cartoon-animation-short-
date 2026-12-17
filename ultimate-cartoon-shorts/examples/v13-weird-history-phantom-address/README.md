# V13 Example: "The Phantom Address" (Weird History / Myth vs Fact)

**Category:** Weird History · **Mode:** Myth vs Fact
**Fact status:** LEGEND / FICTIONAL RECONSTRUCTION — **not a documented event**;
no claims about real addresses, real houses or real ghosts are made.
**Duration:** ~60 s target · 10 sentences, 1 character, 10 shots

## Story
An empty house on a street has an address and a key, but no owner. The legend of its
haunting thrives because the house's boring truth is uninteresting. Is the legend true?
No — it's a legend. The wall, the key and the mailbox are all there; the town chose not
to notice them.

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-weird-history-phantom-address --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (10 sentences)
- `storyboard.md` — production plan (one block per shot, Frame zero + Final payoff)
- `story.json` — cast (marta) + 10 shots (street set, polaroid payoff)
- `sources.md` — explicitly marked legend / fictional reconstruction, no URLs

> The myth is deliberately unproven: no document, no photo, no source. The honesty of
> this example is that it says so — and the V13 gates are designed to make sure it says so.
