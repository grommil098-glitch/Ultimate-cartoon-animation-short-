# Animation Techniques — Adapted for the 2D Puppet Engine

This document collects animation principles from the cartoon-shorts-kit and adapts them for the Skia-based 2D puppet engine. The Kit uses Three.js with a 3D skeleton; the engine uses pure 2D drawing. The **principles** transfer directly; the implementation differs.

---

## 1. Movement Fundamentals

### Anticipation
Before any big movement, a small wind-up in the opposite direction.
- Engine: `articulation.anticipation(t, t_start, lead=0.18, release=0.15)`
- Rises over `lead` seconds before the movement, falls over `release` seconds after
- Creates the "gathering energy" feel before a strike or step

### Follow-Through
After a movement stops, a small damped overshoot before settling.
- Engine: `articulation.follow_through(t, t_end, dur=0.45)`
- Forward first, small rebound, then rest
- Makes movements feel natural, not mechanical

### Ease In / Ease Out
Never start or stop at full speed.
- Engine: `articulation.trapezoid(u, r=0.15)` — acceleration in first `r`, cruise, braking in last `r`
- Used for walk/run start/stop so character does not appear at full speed on first frame

### Gait Envelope
Walk/run cycle strength eases in and out.
- Engine: `articulation.gait_envelope(t, t_start, t_end, ramp=0.25)`
- 1 while cruising, 0→1 over `ramp` seconds at start, 1→0 at end
- Prevents legs from cycling at full speed when character is standing still

---

## 2. Character Life (Idle)

### Blinking
Natural, not metronomic.
- Engine: `articulation.blink_phase(t, period=2.5, phase=0.0)`
- Returns: 0=open, 1=half-closed, 2=closed
- Blink lasts ~0.12 seconds
- Every third blink is a double blink (0.26 seconds later)
- Different phase per character so they don't blink in unison

### Eye Drift (Saccade)
Held characters need subtle eye movement to feel alive.
- Engine: `articulation.saccade(t, phase=0.0, hold=1.4, amp=0.35)`
- Gaze holds small offset ~1.4 seconds, then flicks (0.08s) to next
- Deterministic (not random) — same time always gives same drift
- Returns (x, y) in -1..1 range

### Eye Direction
Characters look at things.
- Engine: `articulation.dir_vector(dx, dy, sx=260, sy=220)`
- From head-to-target offset, returns eye direction (-1..1)
- Named directions: center, left, right, up, down, up_left, etc.

---

## 3. Emotional Reactions

Short, readable reaction poses.

- Engine: `articulation.react(kind, u)` where u = progress 0..1
- Kinds:
  - **startle:** squash, nod back, lean, brow up, wide eyes
  - **nod:** sinusoidal head nod with decay
  - **shake:** sinusoidal head shake with tilt
  - **double_take:** quick look away, then snap back with wide eyes
  - **flinch:** lean back, squash, nod, eyes close
- All reactions have additive keys (face, nod, tilt, squash, lean, brow, eyes)
- Use for emotional beats triggered by narration words

---

## 4. Speech and Mouth

### Visemes (Word-Driven Mouth Shapes)
The V13.7 engine derives mouth shapes from word letters (no audio model needed).
- Engine: `articulation.visemes(word, span=0.4)`
- Vowels: a→open, e/i→wide, o/u→oo-shape
- Digraphs: oo/ou/ow→o, ee/ea→wide
- Lip consonants: m/b/p→flat, f/v→mid
- Each shape held at least 0.09 seconds
- Returns sequence of shapes for the word

### Combining Loudness + Viseme
- Engine: `articulation.mouth_shape(loud, viseme)`
- `loud` = voice loudness class (open/mid/closed from RMS analysis)
- `viseme` = word shape from visemes()
- Returns combined mouth shape, or None when voice is silent (resting mouth)

### Speech Emphasis
Brow lift and head movement on important words.
- Engine: `articulation.speech_emphasis(word, u)`
- Questions (?): brow lift
- Exclamations (!) and ALL-CAPS: brow lift + head dip
- Intensity follows sin²(πu) — peaks mid-word

---

## 5. Character Actions (Cue-Driven)

The engine uses exact narration words as timing cues.

### Movement Actions
- `run` — full-body running leg cycle + travel to destination
- `walk_to` — walking leg cycle + travel to destination
- `move_to` — general walking travel
- `step_back` — walking retreat

Each action:
- Needs exact `at` cue from shot's narration
- Positive `duration`
- Destination: `to_x` or `to: {x, y}`
- Eased interpolation (trapezoid velocity profile)
- Sequential movements chain naturally

### Expression Actions
- `sit` — ease into seated crouch
- `stand` — ease back to standing
- `turn` — smooth turn toward `to_face` (-1 left to +1 right)
- `jump` — vertical arc with configurable `height`
- `tremble` — visible jitter/tilt with `amount`, `rate`, `angle`

### Opacity Actions
- `fade` — reduce opacity (default to 0.15)
- `materialize` — restore opacity (supports `start_hidden`, `from_alpha`)
- `merge_into` — move toward target character and fade

### Timing
- Actions fire at the FIRST time the cue phrase is spoken in that shot
- ~2 frames early (cue lead-in) so reactions feel in sync
- Sequential actions chain: second action starts from where first ended

---

## 6. Character-to-Prop Attachment (Carry System)

Characters can pick up, hold, and place props.

### Timeline of One Hold
1. Arm reaches prop over `reach` duration (hand lands on it)
2. At `grab`: prop attaches to hand
3. Over `lift`: hand carries prop to carry position beside body
4. While held: prop follows hand exactly (walking, bobbing, sitting included)
5. Over `place_dur` before `release`: hand carries to `place` position
6. At `release`: prop stays at place, arm relaxes over `ret`

### Key Properties
- `by`: character id
- `hand`: "left" or "right"
- `grab`: contact moment (cue word, seconds, or fraction)
- `release`: optional; omitted = held to end of shot
- `place`: optional absolute position or offset from character's feet
- `rot`: angle while carried

### Pure Function
- Everything computed from (story, time, character body transform)
- No state integrated frame-to-frame — no drift
- Same frame always renders the same way
- Characters must be within ~250 px of prop to reach it

---

## 7. Chain Reactions

When something big happens, the world responds.

### Timing
- Neighbours react +2-3 frames after each other
- +3-6 frames after the character who triggers the event
- Sweat drop at +8 frames
- One character does not react (the joke)

### Physical Response
- World answers with physical cause at +3..+15 frames
- Something flies, alarm rings, hat goes up for 10-18 frames then rolls
- What breaks stays broken in following shots

---

## 8. Contact with the World

### Hands on Objects
- Hand ball rests ON TOP of object (bucket handle, cup, bat grip)
- Does not wrap the object
- Object is 3D-looking and attached to the ball
- Compute contact point from object's real shape (function in layout), never by eye
- 0 px gap between hand and object

### What Is Touched Moves
- Object moves within ≤2 frames of being touched
- Hit = 1-2 frame flash + mark within ≤6 frames + debris until end of shot
- Nothing floats or passes through

### Seated Characters
- Bottom on seat, back on backrest, feet on floor
- ≥0.3 m clearance from furniture
- Hip stays put when torso leans

---

## 9. The Big Exaggeration

One spectacular moment per video.

### Structure
1. Stillness: 6-15 frames (charge)
2. Ignition: 1-2 frames
3. Hold: 20-54 frames with no blink
4. Back: 1 frame with anticlimax
5. Total: 30-60 frames

### Rules
- Peak lands 0-3 frames before the cue word
- Ground reacts at 0-2 frames
- Sky responds at +8..+24 frames
- Character centred, low camera with push
- Never covers face or subtitle band
- ≥4 seconds between two big exaggerations

---

## 10. Camera Interaction

### Camera Never Shakes for Emotions
- At most a push (zoom)
- Impact shakes come from `cam.kicks`, not emotional reactions

### Camera and Character Scale
- Wide shots: figure fills 25-50% of frame height
- Head centre at 45% of height (40% in close-up)
- Head width ~21% of frame width

### Living Camera (V12+)
- Drift on long holds (6-10 px subtle)
- Kicks on impacts (amp 0-60, dur 0.05-2)
- Path for reveals (Catmull-Rom through points)
- Background blur for emotional close-ups
- Zoom for emphasis

---

## 11. Review Checklist

After rendering, inspect 8-12 consecutive frames of key gestures:
- [ ] No jumps or pops
- [ ] No linear/robotic moves
- [ ] Not whole body moving at once
- [ ] No sliding feet
- [ ] No hands passing through objects
- [ ] Planted feet stay planted
- [ ] Contact points are correct
- [ ] Timing matches cue words
