# CHANGELOG — Ultimate Cartoon Shorts

## V14.0.0 (2026-12-17) — Unified Plugin

### Major Changes
- **Unified workflow:** Combined all four source projects into one plugin
- **Single-AI pipeline:** Claude handles everything (no ChatGPT handoff required)
- **9-stage pipeline:** Category → Ideas → Research → Narration → Storyboard → Asset Audit → Production → Animation → QA
- **Category-aware storytelling:** Each of 21 categories has its own story structure and approach
- **Google Colab integration:** Pre-configured notebook for phone rendering
- **Unified SKILL.md:** One skill document covering the complete workflow

### Preserved from V13.7
- Complete engine (28 Python modules, 7302 lines)
- 21 categories with 12 storytelling modes
- Dark 2D inked cartoon style
- 25+ built-in sets, 30+ built-in props
- V13.7 articulation system (walk/run easing, blink, saccade, visemes, reactions)
- V13.7 carry system (character-to-prop attachment)
- V13.7 facial expression system
- Living camera (drift, kicks, path, bg_blur, zoom)
- Cue-driven character actions (12 action types)
- Import validation pipeline
- Prop/set request workflow
- Checkpoint/resume system

### Preserved from What-If v12.3
- Reference documents (engine-reference.md, production-guide.md, etc.)
- Single-AI workflow model
- Stage-based production detail
- Creative mission (adapted for all categories)

### Preserved from ChatGPT Pack
- Story.json schema and valid name catalogue
- 10-point QC checklist
- PROGRESS NOTE system
- Research rules

### Adapted from Cartoon Shorts Kit
- Animation principles (anticipation, follow-through, chain reactions)
- Character design rules (proportions, colours, shading)
- Camera language (movement, cuts, transitions)
- Sound and audio techniques
- Known errors troubleshooting
- **NOT preserved:** Three.js, WebGL, Remotion, React (3D technologies excluded)

### New in V14
- Unified SKILL.md (single-AI workflow)
- Google Colab notebook for phone rendering
- COLAB_GUIDE.md (step-by-step phone instructions)
- QUICK_START.md (30-minute first video)
- ANDROID_INSTALLATION_GUIDE.md (complete phone setup)
- TEST_REPORT.md (what works, what needs cloud)
- Merged reference documents
- Category-specific storytelling table in SKILL.md

---

## V13.7 (2026-12-13) — Articulation, Carry, Facial

### New Features
- **Articulation system** (engine/articulation.py): trapezoid movement, gait envelope, anticipation, follow-through, blink phase, saccade, dir_vector, react, visemes, mouth_shape, speech_emphasis
- **Carry system** (engine/carry.py): character-to-prop attachment, arm IK, grab/hold/release timeline, pure function (no drift)
- **Sit/stand/turn actions:** new action types in actor_motion.py
- **Facial expressions:** viseme-driven mouth shapes from letters, speech emphasis (brow lift, head dip)

### Engine Changes
- articulation.py: 160 lines of pure Python animation helpers
- carry.py: 235 lines of character-prop attachment logic
- actor_motion.py: added sit, stand, turn actions
- V13.7 test suites: selftest_v13_7_articulation.py, selftest_v13_7_carry.py, selftest_v13_7_facial.py

### Verification
- All pure-Python tests pass (articulation maths, carry maths, action validation)
- Skia rendering not yet verified for V13.7 new features
- V12.1 was the last version rendered with real Skia

---

## V13.6 (2026-12-10) — Low-Request Mode

### New Features
- **Low-request rules:** one approval gate, autonomous production after that
- **Checkpoint system:** scripts/checkpoint.py for session continuity
- **Free-plan optimization:** one stage per message, no recaps, no repeated work
- **Split workflow:** Claude (ideas + import + render) ↔ ChatGPT (script + storyboard + story.json)

### Engine Changes
- Embedded chatgpt-pack/ in the plugin
- handoff/vocab.json for ChatGPT vocabulary
- import_handoff.py for validating ChatGPT output

---

## V13.5 (2026-12-08) — Portrait-Fit Format

### New Features
- **portrait-fit format:** whole 16:9 scene in a 9:16 frame with blurred background
- **Free-ChatGPT fallback:** story.json can arrive in parts (story_part1.json, etc.)
- **prop_scan.py:** automatic prop request draft

### Engine Changes
- geometry.py: output_size() derives all sizes from --res
- rendering.py: portrait-fit compositing

---

## V13.4 (2026-12-05) — Resolution System

### New Features
- **Any resolution:** --res from 144 to 2160 (was: 720 or 1080 only)
- **720 and 1080 unchanged:** backward compatible

### Engine Changes
- geometry.py: new output_size() function
- All sizes derive from RES parameter

---

## V13 (2026-12-01) — 21 Categories

### Major Changes
- **21 content categories** (was: What-If only)
- **12 storytelling modes** with suitability enforcement
- **categories.py:** single source of truth for all categories
- **25 example projects** across all categories

### New Categories
Ancient Civilizations, Hidden Philippine History, Space Discoveries, Dinosaurs/Prehistory, Technology/AI, Sports Stories, Inventions, Food Origins, Company Stories, Weird History, Human Body, Animals/Wildlife, Oceans, Natural Disasters, Explorers, Transportation, Architecture, Video Games, Mysteries, Everyday Science, What-If (preserved)

### Engine Changes
- categories.py: 256 lines, all category/mode logic
- visual.py: pre-render semantic audit (pure Python)
- preflight.py: pre-flight validation
- publishing.py: final output packaging
- research.py: research workflow

---

## V12.3 (2026-11-28) — Storyboard Gates

### New Features
- **Enforced storyboard:** plan and render check storyboard.md
- **Payoff timing:** final shot must land payoff on last words
- **Twist sound:** mandatory sound on twist
- **Character similarity gate:** near-identical characters flagged
- **Worked storyboard:** race-finish-line (19 shots)

### Verification
- Offline tests pass
- Frame output unchanged from V12.2

---

## V12.2 (2026-11-25) — Audio Lock, No Captions

### New Features
- **Audio level lock:** voice untouched, music -6 dB, SFX -6 dB
- **Narration captions removed:** no text repeating the voiceover
- **Ambient motion:** clouds, dust, smoke, harbour shimmer
- **Sound effects by name:** whoosh, thud, ding, etc.
- **Music cues:** intentional stops and resumes
- **Character test sheet:** `engine characters <P>`
- **Frame-zero check:** shot 0 must show character

### Engine Changes
- mixlevels.py: audio level policy
- ambient.py: ambient motion maths
- fx.py: visual effects
- workflow.py: workflow checks, storyboard linter
- Cache namespace: work/segs_v12_2*

---

## V12.1 (2026-11-22) — Real Render Verified

### Verification
- **V12 demo rendered with real Skia** (720p portrait)
- Camera, blur, and actions verified as pixels
- Synthetic voice used (not human narrator)
- End-to-end: align → plan → stills → render → audio → final → qa

### Fixes
- Everything found during first real Skia render

---

## V12 (2026-11-20) — Living Camera

### New Features
- **Living camera:** curved paths, hold drift, impact kicks
- **Soft-focus background:** bg_blur with focus pulls
- **Cue lead-in:** 2 frames early for in-sync reactions
- **Final MP4 QA:** `engine qa` checks finished video
- **Safety rules:** no real people, brands, copyrighted content
- **Fact/fiction labels:** every idea labelled

### Engine Changes
- camera.py: new camera system
- qa.py: post-render quality checks

---

## V11.1 (2026-11-15) — Dependency Diagnostics

### New Features
- Explicit requirements.txt
- Dependency check before render
- Actionable missing-Skia instructions
- Portrait payoff flash fix

---

## V11 (2026-11-12) — Audit-Fix Release

### Fixes
- All bugs found during V10 audit
- Location validator improved
- Sentence parsing edge cases
- ASR failure fallback

---

## V10 (2026-11-08) — Character Actions

### New Features
- **Cue-driven character actions:** run, walk_to, move_to, step_back, jump, tremble, fade, materialize, merge_into
- **Visible transformations:** materialize, fade, merge
- **Body performance:** faster run cycle, trembling, action-aware planning
- **Bedroom-window environment:** school building outside window
- **Dialogue attribution:** quoted dialogue + speech tag = one sentence

---

## V9 (2026-11-01) — New Environments

### New Features
- New sets: space_station, farm, hospital, supermarket
- New props: rocket, spaceship, chicken, water_bottle, backpack, school_bus, hospital_bed
- Prop motion: launch, fly, fall, slide, bounce, shake, pulse
- 9:16 portrait export
- Contact sheets

---

## V8 (2026-10-25) — Original Engine

### Features
- Skia-Python 2D renderer
- Round-head puppet characters
- Dark inked style (near-black outlines, flat colours, hard shadows)
- 15+ built-in sets
- 15+ built-in props
- Voice alignment (sentence-level fallback)
- Audio mixing pipeline
- Resumable FFmpeg MP4 output
- What-If moral story workflow

### First Verified Render
- V8 pipeline tested end-to-end with real Skia
- 3-shot classroom/school-gate story
- Synthetic voice
- 1280×720, 30 fps H.264 MP4

---

## History

The project began as a What-If moral cartoon generator (V8-V12), evolved into a multi-category engine (V13), incorporated a split Claude+ChatGPT workflow (V13.6), and was unified into a single-AI system with Android support (V14).
