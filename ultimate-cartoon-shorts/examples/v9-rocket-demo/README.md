# V9 Rocket Demo

This example demonstrates the exact-rocket asset lock, space-station environment, cue-triggered launch motion, optional captions, and portrait-safe centered staging.

It intentionally does not include a voice recording or `timing.json`. Add `voice.mp3` or `voice.wav`, then run:

```bash
python3 -m engine align examples/v9-rocket-demo
python3 -m engine plan examples/v9-rocket-demo
python3 -m engine stills examples/v9-rocket-demo --fracs .25,.5,.75
python3 -m engine all examples/v9-rocket-demo --res 720 --format portrait
```

The exact spoken words must match `script.txt`. The V9 renderer requires `skia-python`, NumPy, SciPy, SoundFile and FFmpeg.
