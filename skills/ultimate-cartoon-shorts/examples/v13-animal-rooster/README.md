# V13 Example: "The Lazy Rooster" (Animals & Wildlife / Funny Explainer)

**Category:** Animals & Wildlife · **Mode:** Funny Explainer
**Fact status:** Fiction / parody — no vetted animal-sleep claims
**Duration:** ~60 s target · 8 sentences, 1 character, 8 shots

## Story
Meet Rufus, the rooster who lives well but does not look productive. The hens work the farm —
the rooster tends to his own. He is not at the bottom of the chicken list; he is at the top of
the sleep list.

## Honest status
**NOT RENDERED.** Skia (the renderer) was not available where this example was prepared, so no frame or MP4 exists and nobody has looked at its pictures. Prop positions are estimates.

## How it was verified (V13.4)
- `python3 scripts/import_handoff.py examples/v13-animal-rooster --check`: 0 errors (preflight: the engine's own validators, required keys per shot kind, cue quality, portrait view, storyboard cross-check)
- `storyboard.md` is derived from `story.json` by `scripts/make_storyboard.py`
- Still unchecked: how it looks, real word timing (needs a voice), and the publishing package (NOT READY)
- Fixed in V13.4: V13.0-V13.3 used `"kind": "polaroid"` (not a shot kind: the engine stops there) and `who` on wide shots (ignored: an empty room)

## Files
- `script.txt` — narration (8 sentences)
- `storyboard.md` — production plan (one block per shot, Frame zero + Final payoff)
- `story.json` — cast (rufus) + 8 shots (polaroid payoff on the last shot)
- `sources.md` — fiction/parody; nap percentage UNCERTAIN by design

> The joke is honest: Rufus is a comic character. The one factual-sounding claim
> ("chickens nap most of the day") is deliberately marked UNCERTAIN — not a vetted claim.
