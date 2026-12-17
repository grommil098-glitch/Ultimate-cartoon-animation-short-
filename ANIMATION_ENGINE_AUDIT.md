# ANIMATION_ENGINE_AUDIT.md — Deep Technical Audit of Animation Systems

## Engine Architecture Comparison

### V13.7 / What-If v12.3 Engine (Skia-Python 2D)

**Core rendering pipeline:**
```
story.json + script.txt + voice.mp3
    ↓
engine align    → timing.json (sentence + word timing)
    ↓
engine plan     → validation, warnings, shot analysis
    ↓
engine stills   → contact sheet (multi-frame preview)
    ↓
engine render   → per-shot MP4 segments (parallel, resumable)
    ↓
engine audio    → voice + music + SFX mix
    ↓
engine final    → concat segments, encode final MP4
    ↓
engine qa       → quality assurance checks on finished MP4
```

**Rendering technology:** skia-python (Python bindings for Skia 2D graphics library)
- Draws every frame programmatically using Skia's canvas API
- 1920×1080 design canvas, output scaled to requested resolution
- 30 FPS, H.264 encoding via ffmpeg
- Deterministic: same input always produces same frames
- Cache system: segments stored in work/segs_v12_2*, keyed on cast/timing/ambient/voice

**Character system (engine/kit.py + engine/shots.py):**
- Round-head puppets with near-black ink outlines (LW = 6.0)
- Flat colours with hard shadows
- Head: circle with face features (eyes, mouth, brows)
- Body: simple torso with clothing layers
- Arms: two-bone IK system (shoulder → elbow → hand)
- Legs: bundled walk/run cycle (not full skeletal rig)
- Poses: 17 named poses (idle, arms_crossed, celebrate, explain, etc.)
- Emotions: 16 named emotions (angry, calm, confident, embarrassed, etc.)
- Mouth shapes: open, mid, closed (driven by voice loudness, not phonemes)

**V13.7 articulation additions (engine/articulation.py):**
- `trapezoid()` — smooth acceleration/deceleration for movement
- `gait_envelope()` — walk/run cycle strength (ease in/out)
- `anticipation()` — wind-up bump before movement
- `follow_through()` — damped overshoot after movement stops
- `blink_phase()` — natural blink cycle (every third = double blink)
- `saccade()` — idle eye drift (deterministic, not random)
- `dir_vector()` — eye direction from head-to-target offset
- `react()` — emotional reactions (startle, nod, shake, double_take, flinch)
- `visemes()` — word-driven mouth shapes from letters (no audio model needed)
- `mouth_shape()` — combine voice loudness with word shape
- `speech_emphasis()` — brow lift / head dip on questions, exclamations

**V13.7 carry system (engine/carry.py):**
- Character-to-prop attachment (pick up, hold, place)
- Pure function of (story, time, character body transform)
- Arm IK reaches to prop, attaches at `grab`, carries to hold position
- Prop follows hand exactly during walk/bob/lean/sit
- Release at `release`, arm relaxes over `ret` duration
- Multiple holds supported (prop can be passed between characters)
- No state integration — deterministic, no drift

**V13.7 actor motion (engine/actor_motion.py):**
- 12 action types: run, walk_to, move_to, step_back, jump, tremble, fade, materialize, merge_into, sit, stand, turn
- `evaluate_actions()` — evaluate all actions at time t, returning position, alpha, scale, walking/running state, tremble, jump, sit amount, face direction
- Sequential movement chaining (no manual from_x needed)
- Eased interpolation for all transitions

**Camera system (engine/camera.py):**
- Living camera with multiple key types:
  - `zoom` — start/end zoom levels
  - `focus` — start/end focus points
  - `path` — curved Catmull-Rom focus move through via-points
  - `drift` — slow sway on long holds (0-40 px)
  - `kicks` — decaying impact shake (amp, dur, optional roll)
  - `bg_blur` — soft-focus background (0-16 sigma)
  - `bg_focus` — blur mix at start/end
  - `rack_at` / `rack_dur` — focus pull timing
- Cue lead-in: phrase cues land 2 frames before spoken word
- Portrait mode: centered 9:16 crop of 16:9 design canvas

**Set system (engine/sets.py, 703 lines):**
- 25+ hand-drawn 2D backgrounds: barn, bedroom, bedroom_window, black, board, classroom, clinic, farm, grocery_store, home, hospital, mall, map, office, orbital_station, restaurant, school, school_exterior, shopping_mall, skyline, space, space_station, street, supermarket, table, void
- Each set: 1920×1080 design canvas drawn 900px past every edge
- Back wall/sky to y~900, perspective floor below
- Characters stand at y~1030, x 500-1450
- Flat colours, near-black outline, only what narration names
- Set options: stores (shopping_mall), sign (restaurant), aisle (supermarket)

**Prop system (engine/props.py, 405 lines):**
- 30+ hand-drawn props: backpack, book, brain, bulb, calendar, car, chart_down, chart_up, chicken, clock, coins, gift, heart, hospital_bed, hourglass, house, laptop, lock, marshmallow, money, moneybag, phone, pig, rocket, school_bus, shopping, spaceship, target, trophy, warning, water_bottle
- ~300px wide at scale 1, centred on (0,0)
- Round simple forms, near-black outline, flat colours, hard shadows
- Prop motion types: launch, fly, fall, slide, bounce, shake, pulse, sway, float
- Custom prop system: props_custom.py for new props

**Shot system (engine/shots.py, 840 lines):**
- Shot kinds: chart, closeup, counter, crowd, dialogue, icon, list, map, skyline, table, title, versus, walk, wide
- Each shot: kind, sentence range (s), visual_intent, set, chars/who, props, labels, time, camera, SFX
- Actor class: manages character position, pose, emotion, beats, actions, talk state
- Composition rules: at least half shots show character, no kind > 40%, no 3 non-character shots in row
- Frame zero hook: shot 0 must show character in place
- Final payoff: polaroid picture effect on last shot

**Audio system (engine/audio.py + engine/mixlevels.py):**
- Voice never modified (gain 1.0, samples copied)
- Music at -6 dB of voice gated RMS (50%)
- SFX at -6 dB or lower, peak capped at 70% of voice peak
- No speech-driven ducking; only intentional music_cues change music
- Final mix: linear gain to ~-14 LUFS + peak limiter
- Measured levels reported

**Ambient system (engine/ambient.py + engine/fx.py):**
- Clouds, harbour shimmer, dust motes, smoke, landing dust, jump squash
- Deterministic, bounded, off unless story opts in
- `"ambient": "auto" | "off" | [...]`

**Visual gate (engine/visual.py + engine/preflight.py):**
- Pre-render analytic checks (no Skia needed):
  - Sentence coverage: every spoken sentence covered exactly once
  - Intent specificity: every shot has visual_intent
  - Cast presence: characters in at least half of shots
  - Location consistency: sets match narration places
  - Variety gate: kind distribution, character density
  - Action validation: cue words in narration, valid types
  - Camera validation: drift bounds, kick amps
  - Storyboard lint: all fields filled

**QA system (engine/qa.py):**
- Post-render checks on finished MP4 (needs ffprobe):
  - Video and audio streams present
  - 30 FPS, even frame size
  - Audio/video length sync (WARN > 0.1s, FAIL > 0.25s)
  - Integrated loudness (target -14 LUFS)
  - True peak (WARN > -1 dBFS)
  - Black frame detection
  - Frozen span detection
  - QA sheet: contact sheet of entire video

### Cartoon Shorts Kit (Three.js/Remotion)

**Core rendering pipeline:**
```
TypeScript source (cast.ts, acting.ts, layout.ts, etc.)
    ↓
npx remotion studio    → interactive preview in browser
    ↓
npx remotion render    → frame-by-frame in headless Chrome
    ↓
ffmpeg concat          → final MP4
```

**Rendering technology:** Three.js + React Three Fiber + Remotion
- 3D world with flat 2D character cards
- Headless Chrome renders each frame (GPU or software)
- HDRI sky environments from Poly Haven
- Painted textures (rough linen, painted wood)
- Physically-based lighting (key light, fill light, ambient)
- Shadow mapping (soft contact shadows, not true silhouettes)

**Character system (kit/character/):**
- 3D skeleton with two-bone IK and planted feet
- Flat "card" mesh (always faces camera for face)
- Clothes painted on invisible cylinder
- Face shade follows site light direction
- Staged face changes (faceChange())
- Mouth from word timings (talk())
- Hats and accessories
- Debug skeleton overlay

**Animation system:**
- Pure functions of frame number (same frame in = same pose out)
- `stance()` — weight on one leg
- `stepWalk()` — planted feet, 10.6 frames per step
- `blinkAt()` — natural blinks
- `faceChange()` — staged expression transitions
- `ramp()`/`mix3()` — gesture blending
- Chain reactions: body → head → arm → object
- Anticipation, strike, settle pattern
- Breathing and blink idles

**Camera system:**
- Pure function of frame
- Moving in almost every frame
- Slow pushes towards faces
- Fisheye only on purpose (vertical FOV ≤ 112°)
- Roll ≤ 18°

**Checkers:**
- camera_check.ts: cuts, still frames, roll, field, pace
- contacts.ts: hand-to-object distance, planted feet, body-to-prop gaps
- flaw_scan.py: flicker and pop detection on rendered video
- hit_scan.py: collision detection from camera's viewpoint

---

## Animation Capabilities Comparison

| Capability | V13.7 Engine | Kit (Three.js) | Notes |
|-----------|-------------|----------------|-------|
| Walking | Leg cycle (basic) | Full IK with planted feet | Kit much more sophisticated |
| Running | Faster full-body leg cycle | Full IK, faster cycle | Kit has better body mechanics |
| Jumping | Vertical arc with height | 3D arc | V13.7: simple, Kit: 3D |
| Sitting/standing | V13.7: sit/stand actions | Via skeleton | V13.7 new in 13.7 |
| Turning | V13.7: turn action with to_face | Body rotation | V13.7 new |
| Facial expressions | 16 emotions + beats | Staged faceChange() | V13.7 adds articulation |
| Eye animation | V13.7: saccade, dir_vector, blink | Built into face | V13.7 new |
| Mouth/lip sync | Loudness-based + V13.7 visemes | Word-by-word from timing | V13.7 significantly improved |
| Arm movement | Two-bone IK, 17 poses | Two-bone IK + gestures | Similar approach |
| Character interactions | merge_into, carry (V13.7) | N/A in kit example | V13.7 new |
| Prop pickup/release | V13.7 carry system | N/A (no prop system) | V13.7 new |
| Object movement | Prop motion (launch, fly, etc.) | Via Three.js transforms | V13.7 has named motions |
| Environmental animation | Ambient (clouds, dust, smoke) | Sea, cloth, ropes | Different approaches |
| Camera tracking | Path, drift, kicks, zoom | Pure function of frame | Both sophisticated |
| Camera pans | Focus point interpolation | Position + target interpolation | Similar |
| Camera zooms | Zoom key [start, end] | FOV changes | Similar |
| Scene transitions | Shot-based cuts | Shot-based cuts | Both cut at sentence boundaries |
| Narration sync | Cue-driven (exact word matching) | Frame-number driven | V13.7 more precise |
| Background blur | V12.2: bg_blur with focus pull | Depth of field (3D) | Different implementation |
| Contact shadows | Blob shadows (blob under body) | Soft contact shadows (3D mapped) | Kit more realistic |
| Lighting | Flat colours, hard shadows | PBR with HDRI | Kit much richer |

---

## What V13.7 Cannot Do (and Kit Can)

1. **True 3D lighting and shadows** — V13.7 uses flat colours; Kit uses PBR with HDRI
2. **Planted feet IK** — V13.7's walk cycle is simpler; Kit has proper two-bone IK
3. **Complex cloth/rope simulation** — Kit has dedicated cloth.ts and rope.ts
4. **Detailed environment textures** — Kit uses Poly Haven textures; V13.7 draws everything programmatically
5. **Depth of field** — Kit uses 3D camera DOF; V13.7 simulates with bg_blur
6. **3D camera movements** — Kit has full 3D camera; V13.7 is 2D with virtual camera

## What V13.7 Can Do (and Kit Cannot)

1. **Multi-category production** — 21 categories, 12 modes, automated idea generation
2. **Audio pipeline** — Voice alignment, music mixing, SFX, level management
3. **Automated validation** — Preflight, visual gate, QA with specific error messages
4. **Session continuity** — Checkpoint/resume system for free-plan limits
5. **Prop/set extension system** — Draw new props in engine style, preview, approve
6. **Sentence-to-scene mapping** — Every narration sentence gets a matching shot
7. **Asset audit** — Automated check of what exists, what's missing, what needs creation
8. **Research workflow** — Factual research with source verification
9. **Voice-over-driven animation** — Animation follows the uploaded voice
10. **Low-resource rendering** — Python + Skia, no browser needed (if libEGL available)
11. **Character action system** — 12 action types with cue-driven timing
12. **Carry/attachment system** — Characters can pick up, hold, and place props
13. **Facial articulation** — Visemes, reactions, saccades, speech emphasis

---

## Rendering Feasibility on Android

### V13.7 Skia-Python Engine

**Requirements:**
- Python 3.10+
- skia-python (needs libEGL.so.1)
- numpy, scipy, soundfile
- ffmpeg + ffprobe

**Android reality (Infinix Smart 9, Android 14, 3GB RAM):**
- ❌ Python 3.10+ — available via Termux (but 3GB RAM is tight)
- ❌ skia-python — needs libEGL, which is NOT available in Termux by default. The skia-python wheel links system graphics libraries (libEGL, libGL). On Android/Termux, these are not in the standard library paths.
- ❌ ffmpeg — available via Termux `pkg install ffmpeg`
- ⚠️ 3GB RAM — extremely tight for rendering (V13.7 used ~3GB on desktop)

**Verdict:** Direct rendering on Android is NOT feasible without significant workarounds. The libEGL dependency is the hard blocker.

### Kit (Three.js/Remotion) Engine

**Requirements:**
- Node.js 18+
- 8GB+ RAM
- Graphics card (GPU)
- Headless Chrome (for Remotion)

**Android reality:**
- ❌ Node.js — available via Termux but 8GB RAM requirement impossible
- ❌ Headless Chrome — not available on Android
- ❌ Graphics card — mobile GPU not accessible to Node.js
- ❌ 1GB+ disk space for dependencies

**Verdict:** Completely impossible on the target phone.

### Possible Android Workarounds

1. **Cloud rendering:** Use a free/cheap cloud service (Google Colab, Kaggle) to run the Python engine. User uploads project files, engine renders MP4 in cloud, user downloads.
2. **Termux + libEGL patching:** Attempt to install libEGL in Termux via `pkg install libegl`. If Android's EGL is at a non-standard path, symlink it. HIGHLY uncertain.
3. **Alternative renderer:** Replace skia-python with a pure-Python or PIL-based renderer that doesn't need libEGL. Would lose performance but gain compatibility.
4. **Server-side rendering:** Self-host a rendering server (if user has access to any computer or server).

**Recommended approach:** Cloud rendering via Google Colab (free tier has GPUs, Python, ffmpeg). The engine is pure Python — it would run on Colab with minimal changes.
