# Look and Style Guide — Dark 2D Inked Cartoon

This document defines the fixed visual style for all videos produced by the Ultimate Cartoon Shorts engine. The style is consistent across all 21 categories unless a specific approved project requires a variation.

## Core Style

**Dark 2D inked cartoon:** round-head puppets, near-black outlines, flat colours, hard shadows. No 3D rendering, no gradients beyond simple shading, no photorealism.

## Character Design

### Proportions
- **D** = width of the head (white disc without ink)
- Standing height: 3.3-3.6 heads tall
- Head vs torso: head is 1.2-1.5× wider than torso
- Body shape: narrow capsule/bean, widens slightly toward bottom, round bottom
- Torso height (chin to hem): 1.08 D
- Torso width: 0.65-0.85 D (typical ~0.7 D)

### Head
- Near-round white ball, height/width ratio 0.85-0.98
- **No neck** — head sits directly on torso, ink ring closed
- Head tilts with torso (leans ~20° in gestures)
- **Never turns** — always seen from front with both eyes visible
- No nose, ears, or wrinkles

### Ink (Outlines)
- **Colour:** aubergine-black #321D26 (never pure #000)
- Head outline: 0.060 D (0.04-0.075 range), 1.5× thicker at chin
- Legs: 0.055-0.063 D
- Arms: 0.05-0.07 D, constant thickness along stick
- All outlines slightly irregular for hand-drawn feel

### Face
- **Eyes:** black half-moons, 0.18-0.21 × 0.10-0.15 D, no white, no highlight
  - Distance between centres: 0.27-0.29 D
  - Variants: "O O" circles, ^ ^, > <, dots
- **Brows:** 0.16-0.21 × 0.05-0.08 D; angle carries emotion
- **Mouth:** at 0.63-0.70 of head height
  - Closed: 0.08-0.16 D
  - Open: interior #5C2027, tongue #E69A9C, skin-coloured teeth
  - 9 mouth shapes for speech (one per syllable, changes in 1 frame)
- **Feature position:** centre sits within 0.01-0.02 D of head centre
- **Face changes:** 1 frame on the word (±1 frame), no blending
- **Blink:** ~1 every 15 seconds of face time, 2-4 frames long

### Arms and Legs
- **Legs:** length 1.05-1.4 D, **never straight or parallel** — soft curves, slightly apart
  - Start at bottom of bean, close together, 0.1-0.2 D from centre
  - Knees bend realistically; back leg rises with knee at hip height when walking
- **Arms:** start at upper side of bean, no marked shoulder; curved sticks
  - Elbow reads as tighter curve, never sharp point
  - Length to hand: 1.1-1.5 D
- **Feet:** leg stroke ends in short forward-bent hook, ~0.15-0.25 D
- **Hands:** dark ball at end of stick, no fingers (0.13-0.20 D)
  - Colour: #2E1415 (same dark ink)
  - Grip: ball rests on top of handle, does not wrap object
  - **Hands always busy** — at rest ≤30% of time

### Clothes and Accessories
- **2-4 big saturated shapes per character** (readable by hat/hair + 1-2 garments)
- Stripes: ~0.18-0.22 D tall, horizontal and curved (like rings on cylinder)
- Ornaments: few, medium-sized (star, badge, buckle, polka dots ~0.04 D)
- **Painting:** flat base colour + soft side-to-side gradient
  - Highlight band on edge facing light
  - Shadow on opposite edge
  - Few folds (2-3 strokes each)
- **Body outline always faces camera** — clothes wrapped on invisible cylinder
  - Stripes, buttons, tie slide to one side and compress near edge
- Hats and hair: geometry with volume, 2-3 tones, highlight streak

### Colour
- **Skin:** almost pure white; shadow is cool lilac (#EDE2EE), never grey
  - Light of place tints whole skin (sunset: #C48B8D)
- **Clothes vs background:**
  - Clothes: saturation 0.58-0.94, value 0.5-0.97
  - Backgrounds: saturation 0.16-0.62, value 0.60-0.91
  - **Clothes are more saturated than backgrounds** — clean primaries (red, blue, turquoise)
- **Saturation range:** +10-40 levels from base to highlight

### Shading
- **Face:** continuous gradient of 3-8 levels, no cel bands
  - Shadow opposite light, lilac tint
  - Daylight: #FEF9F6 → #EDE2EE (only ~4% lightness change)
  - No rim light on face
- **Body:** side gradient on clothes + highlight band
- **Contact shadow:** soft blob under body, pushed away from light
  - Tighter blob under each planted foot
  - Shadow/ground brightness ratio ≤ 0.75

## Lighting

### Principles
- **Every light comes from something visible** (sun, window, lamp, bonfire, screen, sign)
- Fixed exposure per place
- Warm against cool: lights − shadows b* +10..+15 indoors and at night
- **Coloured shadows, never grey:**
  - Night: #2c2d3e
  - Day: #4a293b
  - Warm: #3f221b

### Time of Day
| Setting | Characteristics |
|---------|----------------|
| Day | Bright, warm sun, cool blue fill, visible sun direction |
| Interior | Softer, window light dominant, warm practicals |
| Night | Slate blue (never purple or black), ≥2 sources in frame |
| Sunset | Warm orange/pink, long shadows, skin tinted #C48B8D |
| Dawn | Cool blue transitioning to warm, soft light |

### Night Lighting
- ≥2 light sources in frame (one cool, one warm)
- Cool moon + warm practical light at character height
- Lamps at fixed intensity; only flames flicker (±4%)
- Face L* 86-92, tinted toward nearest source

## Set Design

### Materials and Detail
- Clean base colour + simple texture (grain, joints, carpet pattern)
- Little relief; rounded edges
- No dirt or fine noise; nothing photoreal
- ~4-6 small dense corners per video, each its own module
- Dress what camera sees, not whole place

### Composition
- **One hero object per place**, 2-4× character size in its shot
- 4-5 depth layers
- Foreground cut by frame edge in ≥7 of every 10 shots
- Floors never plain: pebbles, marks, joints, or reflections
- 4-8 readable signs per video (1-4 words, bold lettering, emissive)
- Living world: ≥2 moving things per shot (≥3 outdoors)

### Depth and Atmosphere
- Background haze: lightens and cools what is far
- Light shafts with motes: 1-3 shots, only where window/opening exists
- Closed set: no cut wall and no sky inside interior along camera path

## Camera

### Lens
- Vertical field of view: base 87.7°
- Fisheye: 100-113° (only on purpose)
- Tight: 74°
- Never < 70°
- Camera height: 0.6-0.75× character height

### Sharpness
- **No depth of field** (everything sharp)
- **No motion blur**
- **No grain**
- Bloom: short, only on emissive things; faces never bloom
- Vignette: very soft (corner/centre ≈ 0.95)

### Movement
- Moving in almost every frame, but slowly
- Slow pushes towards faces
- Pure function of frame (same frame in = same camera out)
- Travel instead of cutting inside one place

## Animation Principles

### Timing
- **Pose transition:** in over 2-6 frames, hold 7-14 frames, back over 5-12 frames
- **No bounce, no overshoot, no squash or stretch, no filler breathing**
- Tool hit: wind-up 3-6f → hold at top 7-10f → down in 2f → effect on contact ±1f → ≥12f still
- Normal hit: 5-7f stillness, 2-3f action; object moves before body

### Gesture Rules
- Torso pivots 45-70°; head turns 40-50% of torso turn
- Never two big gestures at once on one character (≥6f between them)
- Whoever is not acting moves < 1 px/frame
- Head tilt of 3-6° on stressed word
- Every gesture illustrates or reacts to a word of the voice
- **0 filler gestures**

### Facial Animation
- Face changes in 1 frame on the word (±1 frame)
- Lead character: new face every 12-25 frames
- Secondary characters: same face for 60-110 frames
- Passing face: 2 frames of closed eyes before big change (half the time)
- Looking around: features slide ≤0.2 D, head tilts 10-20°
- Mouth moves only on quoted lines (0-5 per video)

### Emotions and Reactions
- 4-7 emotion hits per video (one every 8-12 seconds)
- 80% with only face + pose + neighbours, no effect
- **Chain reaction:** neighbours react +2-3f after each other, +3-6f after shouter
- Anger in 3 steps: contempt 40f → ring eyes 18f → red mark + V brows + head pop +8% in 3-4f
- **Camera never shakes for emotions** (push at most)
- Back to normal in ≤9 frames, or hidden by cut

### The Big Exaggeration (one per video)
- Comes from a word of the script; peak lands 0-3 frames before that word
- Shape: stillness 6-15f → ignition 1-2f → hold 20-54f with no blink → back in 1f with anticlimax
- Total: 30-60 frames
- Ground reacts at 0-2f; sky at +8..+24f
- Character centred, low camera with push
- ≥4 seconds between two big exaggerations

### Movement
- Characters **rarely walk**: 2-4 walks per video, ≤36 frames each
- Toward camera or diagonal; 8-10 frame cycle when hurried
- Feet planted (0 px sliding)
- Fall: whole card rotates 17-30° per frame

## Integration with Engine

The V13.7 engine implements this style through:
- `engine/kit.py`: core drawing primitives, colour functions, puppet character rendering
- `engine/shots.py`: shot composition, actor system, pose/emotion management
- `engine/sets.py`: hand-drawn 2D backgrounds in this style
- `engine/props.py`: hand-drawn props matching this style
- `engine/articulation.py`: V13.7 articulation (walk/run easing, blink, saccade, visemes, reactions)

All drawing uses the dark inked style defined here. The engine produces deterministic 2D vector/puppet animation, not generative 3D.

## What This Style Is NOT

- ❌ Not 3D or volumetric
- ❌ Not photorealistic
- ❌ Not anime or manga
- ❌ Not Disney/Pixar smooth
- ❌ Not minimalist or flat-design
- ❌ Not sepia-toned or vintage

## What This Style IS

- ✅ Hand-drawn feel (irregular ink lines)
- ✅ Flat colours with simple shading
- ✅ Round, friendly character shapes
- ✅ Dark outlines (aubergine-black)
- ✅ Saturated characters against muted backgrounds
- ✅ Expressive faces with clear emotions
- ✅ Deterministic and reproducible
