# SOURCE_AUDIT.md — Complete Audit of All Four ZIP Files

## 1. cartoon-animation-v13_7-WIP-carry.zip (V13.7)

**Version:** 13.5.0 (plugin.json) / 13.7 (engine additions)
**Author:** ReachMora
**Type:** Claude Plugin with bundled Python 2D rendering engine

### Structure
```
.claude-plugin/plugin.json          # Claude plugin manifest
skills/ultimate-cartoon-shorts-engine/
├── SKILL.md                        # Main skill (200 lines) — split Claude+ChatGPT workflow
├── engine/                         # 28 Python modules, 7302 lines total
│   ├── render.py (499)             # Skia-based frame renderer, per-shot MP4 segments
│   ├── shots.py (840)              # Shot composition, actor system
│   ├── sets.py (703)               # 25+ hand-drawn 2D backgrounds
│   ├── kit.py (453)                # Core drawing primitives, colour, puppet characters
│   ├── props.py (405)              # 30+ hand-drawn props
│   ├── assets.py (366)             # Asset analysis/classification
│   ├── workflow.py (346)           # Workflow checks, storyboard linter
│   ├── publishing.py (313)         # Final output packaging
│   ├── audio.py (311)              # Audio mixing pipeline
│   ├── timing.py (303)             # Voice alignment, sentence parsing
│   ├── visual.py (292)             # Pre-render semantic audit gates
│   ├── preflight.py (282)          # Pre-flight validation
│   ├── categories.py (256)         # 21 categories, 12 modes (single source of truth)
│   ├── carry.py (235)              # V13.7: character-to-prop attachment
│   ├── actor_motion.py (202)       # Cue-driven character actions
│   ├── research.py (176)           # Research workflow
│   ├── qa.py (176)                 # Post-render quality assurance
│   ├── __main__.py (174)           # CLI entry point
│   ├── articulation.py (160)       # V13.7: 2D character articulation helpers
│   ├── fx.py (143)                 # Visual effects (ambient, smoke, dust)
│   ├── camera.py (139)             # Living camera system
│   ├── mixlevels.py (125)          # Audio level policy
│   ├── timeline.py (112)           # Timeline management
│   ├── charsheet.py (90)           # Character test sheet
│   ├── duration.py (68)            # Duration calculations
│   ├── geometry.py (46)            # Output size computation
│   ├── dependencies.py (46)        # Dependency checking
│   └── ambient.py (41)             # Ambient motion maths
├── chatgpt-pack/                   # Embedded ChatGPT instructions (copy of chatgpt-pack_5)
├── examples/                       # 14 example projects across categories
├── scripts/                        # 20+ utility scripts (selftests, render, setup)
├── handoff/vocab.json              # Engine vocabulary for ChatGPT
├── docs/RENDER_READINESS.md        # Honest render status
└── storyboards/                    # Worked storyboard example
```

### Key Features
- **21 content categories** with 12 storytelling modes
- **Split workflow:** Claude (ideas + import + render) ↔ ChatGPT (script + storyboard + story.json)
- **Skia-Python rendering:** deterministic 2D vector/puppet renderer
- **Dark cartoon style:** round-head puppets, near-black outlines, flat colours, hard shadows
- **25+ built-in sets** (barn, bedroom, classroom, clinic, farm, hospital, office, restaurant, school, street, space_station, etc.)
- **30+ built-in props** (rocket, chicken, backpack, laptop, phone, etc.)
- **V13.7 additions:** articulation system (walk/run easing, blink, saccade, visemes, reactions), carry system (prop pickup/release), facial expression system
- **Voice alignment:** sentence-level fallback or optional ASR model
- **Portrait/landscape output:** 9:16 or 16:9, resolution 144p to 2160p
- **Checkpoint/resume system** for session continuity
- **Prop request workflow:** hand-drawn new props in engine style

### Dependencies
- Python 3.10+
- skia-python >= 144 (needs libEGL — desktop/server only)
- numpy, scipy, soundfile
- ffmpeg + ffprobe on PATH

### Verification Status
- V12.1 was rendered end-to-end with real Skia (720p portrait)
- V13.x changed no frame code; V13.4 only changed output size computation
- No V13 example project has been rendered: checked with import_handoff.py only
- Render requires libEGL (unavailable on Android, many cloud sandboxes)

---

## 2. what-if-moral-cartoon-short-v12.3.zip

**Version:** 12.3
**Author:** ReachMora
**Type:** Claude Skill with bundled Python 2D rendering engine

### Structure
```
what-if-moral-cartoon-short/
├── SKILL.md                        # Main skill (~250 lines) — full What-If workflow
├── engine/                         # 18 Python modules (earlier version of V13 engine)
│   ├── render.py, shots.py, sets.py, kit.py, props.py
│   ├── audio.py, timing.py, camera.py, fx.py, workflow.py
│   ├── actor_motion.py, charsheet.py, dependencies.py
│   ├── ambient.py, mixlevels.py, timeline.py, qa.py
│   └── __init__.py, __main__.py
├── references/
│   ├── engine-reference.md         # Complete engine facts
│   ├── ideas-and-scripts.md        # Idea generation rules
│   ├── production-guide.md         # Full production detail
│   ├── story-format.md             # Schema reference
│   └── storyboard-template.md      # Storyboard format
├── examples/                       # 5 example projects (marshmallow, clone demo, camera demo, rocket demo)
├── scripts/                        # Selftests, setup, build tools
├── fonts/                          # CaveatBrush, Kalam-Bold, PermanentMarker
├── history/                        # V9-V11 changelogs and test reports
└── storyboards/                    # Worked storyboard (race-finish-line)
```

### Key Features
- **Focused on What-If moral stories only** (single category)
- **Complete workflow:** ideas → duration → blueprint → narrator script → voiceover → storyboard → MP4 → QA
- **Same Skia-based renderer** as V13.7 (earlier version)
- **Stage-based workflow** with user approvals at each stage
- **Detailed reference documents** for engine capabilities
- **Bundled fonts** (CaveatBrush, Kalam-Bold, PermanentMarker)
- **Session continuity** via PROJECT_NOTES.md

### Differences from V13.7
- No categories.py (single What-If focus)
- No articulation.py, carry.py (V13.7 additions)
- No chatgpt-pack embedded
- No preflight.py, publishing.py, research.py, visual.py, geometry.py
- No checkpoint system (scripts/checkpoint.py)
- Fewer examples (5 vs 14)
- Fewer sets and props

### Dependencies
- Same as V13.7: Python 3.10+, skia-python, numpy, scipy, soundfile, ffmpeg

---

## 3. chatgpt-pack_5.zip

**Version:** N/A (documentation only)
**Type:** Pure instructions and reference documents for ChatGPT

### Structure
```
chatgpt-pack/
├── 00_START_HERE.md                # Setup instructions
├── CHATGPT_INSTRUCTIONS.md         # Complete ChatGPT instructions (~200 lines)
├── FREE_PASTE_1_START.md           # Paste-as-first-message version
├── FREE_PASTE_2_GUIDE.md           # Story JSON guide paste version
├── STORY_JSON_GUIDE.md             # Exact story.json format + valid names
├── categories.md                   # 21 categories, 12 modes
├── RESEARCH_RULES.md               # Factual research guidelines
├── PROP_REQUEST_TEMPLATE.md        # Template for requesting new props
├── example/                        # Example: script.txt, story.json, storyboard.md
└── example_actions/                # Example with character actions
```

### Key Features
- **No code** — pure documentation and instructions
- **Detailed story.json schema** with every valid name (sets, props, poses, emotions, actions, SFX)
- **ChatGPT workflow:** S3 (research + narration) → S4 (storyboard) → S5 (asset audit) → S6 (five files)
- **Low-request mode:** one approval gate, then autonomous production
- **PROGRESS NOTE system** for session continuity across ChatGPT limits
- **Prop request workflow** for unsupported objects
- **Quality control checklist** (10-point QC before delivery)

### Key Contents
- All 21 categories with story structures and suitable modes
- Valid name catalogues: 25+ sets, 30+ props, 16 emotions, 17 poses, 20+ SFX names
- Camera system documentation (zoom, focus, drift, kicks, bg_blur, path)
- Composition rules (character presence, variety, pacing)

### Dependencies
- None (text only)

---

## 4. cartoon-shorts-kit-main.zip

**Version:** N/A (kit for Claude Code)
**Author:** mr-omi (per LICENSE-mr-omi)
**Type:** TypeScript/Three.js/Remotion animation kit

### Structure
```
cartoon-shorts-kit-main/
├── SKILL.md                        # Main skill (~250 lines)
├── kit/
│   ├── character/                  # 3D character system
│   │   ├── Character3.tsx          # React Three Fiber character component
│   │   ├── build.ts                # Character builder
│   │   ├── skeleton.ts             # 3D skeleton with IK
│   │   ├── motion.ts               # Movement system
│   │   ├── paint.ts                # Visual painting
│   │   ├── hats.ts, props3.ts      # Accessories and 3D props
│   │   └── debug.ts                # Skeleton overlay
│   ├── builder.ts, light.ts, sea.ts, ink.ts
│   ├── materials.ts, painted_wood.ts, rope.ts, cloth.ts
├── examples/pirate_ship/           # Complete 10s example scene
│   ├── PirateShip.tsx              # Main React component (Three.js + Remotion)
│   ├── Root.tsx, index.ts          # Remotion entry point
│   ├── cast.ts, acting.ts, layout.ts
│   ├── ship.ts, props.ts, lights.ts, world.ts
│   └── checks.ts                   # Automated checks
├── checkers/                       # Camera, contacts, flaw scanning
├── audio/                          # Voice prep, sound, SFX library, loudness
├── references/                     # 9 reference documents
│   ├── script.md, production_sheet.md, look_and_light.md
│   ├── character_sheet.md, character_techniques.md
│   ├── acting_and_poses.md, camera_and_cuts.md
│   ├── sound_and_subtitles.md, known_errors.md
├── scripts/fetch_assets.mjs        # Downloads CC0 assets from Poly Haven
├── package.json                    # Node.js dependencies
└── tsconfig.json                   # TypeScript config
```

### Key Features
- **Three.js + React Three Fiber** for 3D world rendering
- **Remotion** for frame-by-frame video output
- **Flat 2D "card" characters** inside a detailed painted 3D world
- **Sophisticated character system:** 3D skeleton with planted feet, clothes on invisible cylinder, face shade follows light, staged face changes
- **Camera system:** pure function of frame, moving in almost every frame
- **Automated checkers:** camera_check.ts, contacts.ts, flaw_scan.py, hit_scan.py
- **Word-by-word subtitles**
- **9 detailed reference documents** covering every production aspect

### Technology Stack
- **Node.js 18+** (tested with Node 26)
- **Three.js** (3D rendering)
- **Remotion** (React-based video framework)
- **TypeScript** (all source code)
- **Python 3.10+** (optional: audio checkers, numpy/scipy/pillow)
- **~1 GB free disk** (dependencies ~300 MB, Remotion browser ~300 MB, assets 20 MB)
- **8 GB RAM minimum** (rendering used ~3 GB)
- **Graphics card recommended** (GPU rendering with --gl=angle)

### Dependencies (from package.json)
- @remotion/three, @react-three/fiber, three
- remotion (core)
- esbuild, typescript
- @remotion/renderer (headless browser for frame rendering)

### INCOMPATIBLE with user requirements
- Uses Three.js, WebGL, 3D animation/rendering
- Requires desktop computer with 8GB+ RAM
- Requires Node.js (not available on Android without Termux)
- Remotion renders in headless Chrome (impossible on Android)
- Explicitly violates "no 3D technologies" rule

---

## Summary Table

| Feature | V13.7 | What-If v12.3 | ChatGPT Pack | Kit (Three.js) |
|---------|-------|---------------|--------------|----------------|
| Rendering | Skia-Python 2D | Skia-Python 2D | None | Three.js 3D |
| Language | Python | Python | Markdown | TypeScript |
| Categories | 21 | 1 (What-If) | 21 (docs) | Any (general) |
| Workflow | Split (Claude+ChatGPT) | Single (Claude) | ChatGPT side | Single (Claude Code) |
| Character style | Round-head puppet | Round-head puppet | N/A | 2D card in 3D world |
| Camera | Living camera (drift, kicks, path) | Living camera | Documented | Pure function of frame |
| Audio | Full pipeline | Full pipeline | N/A | Voice prep + mix |
| Props/Sets | 30+ props, 25+ sets | 20+ props, 15+ sets | N/A | N/A (code-based) |
| Android viable | No (needs libEGL) | No (needs libEGL) | N/A | No (needs Node.js + 8GB RAM) |
| Active development | V13.7 WIP | Frozen at v12.3 | Frozen | Active (external) |
