# V10 Demo — My Clone Aced Everything

This is the supplied 121-word story mapped to 15 separate shots. The example is designed to demonstrate visible character actions: clone materialization, walking through the gate, fading, running, trembling, regaining opacity, and merging back into Noah.

## Run

Place the narration audio in this folder as `voice.mp3`, `voice.wav` or `voice.m4a`, then run from the engine root:

```bash
python3 -m engine align examples/v10-clone-action-demo
python3 -m engine plan examples/v10-clone-action-demo
python3 -m engine stills examples/v10-clone-action-demo --fracs .2,.5,.8
```

Inspect `work/sheet_*.jpg`. In particular, check shots 1, 2, 6, 7, 8, 10, 11 and 12 to confirm the cue-driven actions are visible and properly timed.

Render a vertical draft only after the contact-sheet review:

```bash
python3 -m engine render examples/v10-clone-action-demo --res 720 --format portrait
python3 -m engine audio examples/v10-clone-action-demo
python3 -m engine final examples/v10-clone-action-demo
```

Or run the complete pipeline after review:

```bash
python3 -m engine all examples/v10-clone-action-demo --res 720 --format portrait
```

The `all` command renders the project. Use the separate commands first so timing and visuals can be inspected before a long render.

V11 note: this demo is staged inside the portrait-safe area (x about 730-1190) so it works in both formats. Shot 4 (`bedroom_window`) carries a `"portrait"` override that pans the camera to the window; landscape ignores it.
