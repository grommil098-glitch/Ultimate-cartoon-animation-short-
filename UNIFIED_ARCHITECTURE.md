# UNIFIED_ARCHITECTURE.md — Proposed Architecture for the Unified Plugin

## Design Principles

1. **One plugin, one workflow** — no switching between separate tools or AIs
2. **V13.7 engine as foundation** — preserve and improve, do not replace
3. **2D only** — no Three.js, WebGL, Blender, or 3D technologies
4. **Android-first design** — Claude.ai for creative work, Colab for rendering
5. **21 categories supported** — not restricted to moral stories
6. **Session-continuity optimized** — built for Claude Free plan limits
7. **Honest about capabilities** — never claim a render succeeded if it didn't

---

## Unified Plugin Structure

```
ULTIMATE_CARTOON_SHORTS_CLAUDE_PLUGIN/
├── .claude-plugin/
│   └── plugin.json                    # Claude plugin manifest
│
├── SKILL.md                           # Main skill (unified workflow)
│
├── engine/                            # V13.7 engine (preserved + improved)
│   ├── __init__.py
│   ├── __main__.py                    # CLI entry point
│   ├── render.py                      # Skia frame renderer
│   ├── shots.py                       # Shot composition + actor system
│   ├── sets.py                        # 25+ hand-drawn backgrounds
│   ├── kit.py                         # Core drawing primitives + puppet characters
│   ├── props.py                       # 30+ hand-drawn props
│   ├── assets.py                      # Asset analysis/classification
│   ├── workflow.py                    # Workflow checks + storyboard linter
│   ├── publishing.py                  # Final output packaging
│   ├── audio.py                       # Audio mixing pipeline
│   ├── timing.py                      # Voice alignment
│   ├── visual.py                      # Pre-render semantic audit
│   ├── preflight.py                   # Pre-flight validation
│   ├── categories.py                  # 21 categories, 12 modes
│   ├── carry.py                       # Character-prop attachment (V13.7)
│   ├── actor_motion.py                # Cue-driven character actions
│   ├── articulation.py                # 2D articulation (V13.7)
│   ├── research.py                    # Research workflow
│   ├── qa.py                          # Post-render QA
│   ├── fx.py                          # Visual effects
│   ├── camera.py                      # Living camera system
│   ├── mixlevels.py                   # Audio level policy
│   ├── timeline.py                    # Timeline management
│   ├── charsheet.py                   # Character test sheet
│   ├── duration.py                    # Duration calculations
│   ├── geometry.py                    # Output size computation
│   ├── dependencies.py                # Dependency checking
│   └── ambient.py                     # Ambient motion maths
│
├── references/                        # Unified reference documents
│   ├── categories.md                  # 21 categories with story structures
│   ├── story-format.md                # story.json schema + valid names
│   ├── engine-reference.md            # Complete engine capabilities
│   ├── ideas-and-scripts.md           # Idea generation rules per category
│   ├── production-guide.md            # Full production detail
│   ├── storyboard-template.md         # Storyboard format
│   ├── research-rules.md              # Factual research guidelines
│   ├── look-and-style.md              # Art style rules (from V13.7 + Kit references)
│   ├── animation-techniques.md        # Animation techniques (merged from Kit)
│   ├── camera-and-cuts.md             # Camera language (merged)
│   ├── sound-and-audio.md             # Audio production (merged)
│   └── known-errors.md                # Troubleshooting (merged)
│
├── fonts/                             # Bundled fonts
│   ├── CaveatBrush-Regular.ttf
│   ├── Kalam-Bold.ttf
│   └── PermanentMarker-Regular.ttf
│
├── examples/                          # Example projects (from V13.7)
│   ├── marshmallow/                   # Basic demo
│   ├── v12-camera-demo/              # Camera features
│   ├── v13-hidden-philippine-legend/ # Philippine history
│   ├── v13-ancient-civilizations-grid/ # Ancient civilizations
│   ├── v13-invention-bulb/           # Inventions
│   ├── v13-space-discoveries/        # Space (if exists)
│   └── ... (all 14 V13.7 examples)
│
├── scripts/                           # Utility scripts
│   ├── selftest.py                    # Main test suite
│   ├── selftest_v13_7_*.py           # V13.7 feature tests
│   ├── check_dependencies.py          # Environment check
│   ├── setup.sh                       # Dependency installation
│   ├── import_handoff.py              # Validate imported files
│   ├── checkpoint.py                  # Session state management
│   ├── build_vocab.py                 # Regenerate vocab.json
│   ├── new_props.py                   # Create new prop drawing code
│   ├── new_sets.py                    # Create new set drawing code
│   ├── render_colab.py               # Colab-compatible render script
│   ├── make_test_voice.py             # Synthetic test voice
│   ├── smoke_render.py                # End-to-end render test
│   └── preview_frames.py              # Frame preview tool
│
├── handoff/
│   └── vocab.json                     # Engine vocabulary (single source of truth)
│
├── colab/                             # Google Colab integration
│   ├── render_notebook.ipynb          # Pre-configured Colab notebook
│   └── COLAB_GUIDE.md                 # How to use Colab for rendering
│
├── QUICK_START.md                     # Get started in 5 minutes
├── ANDROID_INSTALLATION_GUIDE.md      # Phone-specific setup
├── TEST_REPORT.md                     # What works, what needs cloud
├── CHANGELOG.md                       # Version history
└── PROGRESS.md                        # Session continuation tracking
```

---

## Unified Workflow (Single-AI, No ChatGPT Required)

The original V13.7 split Claude+ChatGPT workflow is unified into a single Claude workflow. ChatGPT is no longer needed. The user stays inside Claude.ai for the entire creative process.

### Complete 9-Stage Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│  STAGE 1: CATEGORY + IDEAS                                     │
│  Claude asks category → generates 10 ideas → user picks ONE    │
│  Output: IDEA CARD                                             │
├─────────────────────────────────────────────────────────────────┤
│  STAGE 2: APPROVAL                                             │
│  User approves idea + selects duration                         │
│  ONE approval gate. Everything after runs autonomously.         │
├─────────────────────────────────────────────────────────────────┤
│  STAGE 3: RESEARCH + NARRATION                                 │
│  Factual: web research, source verification, narration script  │
│  Fiction: original story, characters, plot                     │
│  Output: script.txt, sources.md                                │
├─────────────────────────────────────────────────────────────────┤
│  STAGE 4: STORYBOARD                                           │
│  Sentence-by-sentence analysis                                 │
│  Character list, locations, props, camera, actions, SFX       │
│  Output: storyboard.md                                         │
├─────────────────────────────────────────────────────────────────┤
│  STAGE 5: ASSET AUDIT                                          │
│  Check existing library → reuse → create missing               │
│  Output: asset_check.md, prop_request.md (if needed)          │
├─────────────────────────────────────────────────────────────────┤
│  STAGE 6: PRODUCTION FILES                                     │
│  Generate engine-ready files                                   │
│  Output: script.txt, sources.md, asset_check.md,              │
│          storyboard.md, story.json                             │
├─────────────────────────────────────────────────────────────────┤
│  STAGE 7: ANIMATION (Colab or local)                           │
│  Import files into engine                                      │
│  align → plan → stills → render                                │
│  Output: frame segments                                        │
├─────────────────────────────────────────────────────────────────┤
│  STAGE 8: FINAL VIDEO                                          │
│  audio → final → MP4 assembly                                  │
│  Output: MP4 file                                              │
├─────────────────────────────────────────────────────────────────┤
│  STAGE 9: QUALITY ASSURANCE                                    │
│  qa → contact sheet inspection → narration/visual sync check   │
│  Output: QA report, final MP4 (or fix list)                   │
└─────────────────────────────────────────────────────────────────┘
```

### Key Design Decisions

1. **No ChatGPT handoff.** The original V13.7 required the user to copy an IDEA CARD to ChatGPT, get 5 files back, then bring them to Claude for rendering. This is eliminated. Claude handles everything.

2. **One approval gate.** After the idea is approved, stages 3-9 run autonomously. Claude only stops for: missing assets (prop request), render errors, or the finished result.

3. **Category-aware storytelling.** Each of the 21 categories has its own story structure and suitable modes. The engine does not force a moral-lesson format on history or science topics.

4. **Colab as rendering backend.** The plugin includes a pre-configured Google Colab notebook. The user opens it on their phone browser, uploads project files, and the notebook runs the full render pipeline. No Termux required (though Termux instructions are provided as an advanced option).

5. **Checkpoint/resume at every stage.** After each stage, a checkpoint is saved. If the session ends (free plan limit), the user types RESUME and continues from the exact next action.

---

## Category-Specific Storytelling

Each category has a tailored approach:

| Category | Story Structure | Key Techniques |
|----------|---------------|----------------|
| What-If Moral Stories | Unusual Rule → Consequences → Escalation → Twist → Payoff | Character flaw, earned lesson shown not told |
| Ancient Civilizations | Event → Background → Conflict → Turning Point → Consequence | Historical context, primary sources |
| Hidden Philippine History | Event → Background → Conflict → Turning Point → Consequence | Local heroes, resistance stories |
| Space Discoveries | Question → Explanation → Demonstration → Discovery | Visual demonstrations, scale comparisons |
| Dinosaurs/Prehistory | Question → Explanation → Demonstration → Discovery | Timeline visualization, fossil evidence |
| Technology/AI | Question → Explanation → Demonstration → Discovery | How-it-works diagrams |
| Sports Stories | Origin → Development → Important Moments → Influence | Action sequences, competition drama |
| Inventions | Problem → Inventor → Idea → How It Works → Impact | Mechanism animation, before/after |
| Food Origins | Question → Origin → Adaptation → Impact | Journey maps, cultural context |
| Company Stories | Beginning → Problem → Early Idea → Growth → Impact | Business drama, key decisions |
| Weird History | Event → Background → Twist → Consequence | Mystery framing, surprising reveals |
| Human Body | Question → Explanation → Demonstration → Discovery | Interior diagrams, process animation |
| Animals/Wildlife | Question → Explanation → Demonstration → Discovery | Behaviour observation, adaptation |
| Oceans/Underwater | Question → Evidence → Investigation → Known → Unknown | Depth exploration, discovery |
| Natural Disasters | Question → Cause → Demonstration → Known | Process visualization, safety |
| Explorers | Origin → Adventure → Discovery → Consequence | Journey maps, expedition drama |
| Transportation | Origin → Development → Key Moments → Influence | Evolution timeline, mechanics |
| Architecture | Problem → Designer → Idea → How It Works → Impact | Construction process, engineering |
| Video Games | Origin → Development → Key Moments → Influence | Retro aesthetics, cultural impact |
| Mysteries | Question → Evidence → Investigation → Known → Unknown | Evidence presentation, deduction |
| Everyday Science | Question → Explanation → Demonstration → Discovery | Everyday object focus, reveal |

---

## Rendering Path Decision Tree

```
Can Claude.ai execute Python with skia-python?
├── YES → render directly in Claude.ai sandbox
└── NO →
    Can user access Google Colab?
    ├── YES → use Colab notebook (recommended)
    └── NO →
        Can user install Termux?
        ├── YES → attempt Termux + libEGL workaround
        └── NO →
            Can user access any computer?
            ├── YES → transfer files, render locally
            └── NO → deliver production files only
                     (script.txt, storyboard.md, story.json)
                     Rendering requires external service
```

---

## Data Flow

```
User
 │
 ├──→ Claude.ai (creative work)
 │    ├── Ideas, script, storyboard
 │    ├── story.json generation
 │    ├── Validation (import_handoff.py logic)
 │    ├── Asset audit
 │    ├── Session management
 │    └── Checkpoint save/load
 │
 ├──→ Google Colab (rendering)
 │    ├── Upload: project files + voice
 │    ├── Install: skia-python, numpy, scipy, soundfile, ffmpeg
 │    ├── Run: engine pipeline (align → render → audio → final)
 │    ├── QA: quality checks
 │    └── Download: MP4 file
 │
 └──→ Phone storage
      └── Final MP4 video
```

---

## Module Dependency Map

```
SKILL.md (orchestrates everything)
    │
    ├──→ engine/categories.py (pure Python, no deps)
    ├──→ engine/research.py (pure Python)
    ├──→ engine/visual.py (pure Python)
    ├──→ engine/preflight.py (pure Python)
    ├──→ engine/workflow.py (pure Python, some skia)
    ├──→ engine/articulation.py (pure Python)
    ├──→ engine/actor_motion.py (pure Python)
    ├──→ engine/carry.py (pure Python)
    │
    ├──→ engine/timing.py (needs: numpy, scipy, optional: faster-whisper)
    ├──→ engine/mixlevels.py (needs: numpy, scipy, soundfile)
    │
    ├──→ engine/kit.py (needs: skia-python, numpy)
    ├──→ engine/sets.py (needs: kit.py)
    ├──→ engine/props.py (needs: kit.py)
    ├──→ engine/shots.py (needs: kit.py, sets.py, props.py)
    ├──→ engine/camera.py (needs: kit.py)
    ├──→ engine/fx.py (needs: kit.py)
    ├──→ engine/ambient.py (pure Python)
    ├──→ engine/render.py (needs: kit.py, shots.py, timing.py, numpy, skia)
    ├──→ engine/audio.py (needs: numpy, scipy, soundfile, ffmpeg)
    ├──→ engine/qa.py (needs: ffmpeg, ffprobe, numpy)
    │
    └──→ engine/__main__.py (CLI: orchestrates all above)
```

Modules marked "pure Python" can run anywhere (Claude.ai sandbox, Termux, Colab).
Modules needing skia-python require Colab or a desktop environment.
