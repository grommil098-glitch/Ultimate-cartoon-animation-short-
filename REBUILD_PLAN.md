# REBUILD_PLAN.md — Implementation Plan for the Unified Plugin

## Overview

This plan builds **one unified Claude plugin** from the four source projects. The V13.7 engine is the foundation. The cartoon-shorts-kit contributes reference document quality and animation techniques (NOT its Three.js/Remotion technology). The ChatGPT pack contributes its detailed story.json schema and QC checklist. The What-If project contributes its single-AI workflow model and reference documents.

---

## Phase 1: Foundation (Session 1-2)

### 1.1 Copy V13.7 engine as-is
- Copy the entire `engine/` directory from V13.7
- Copy `fonts/` from What-If v12.3 (V13.7 doesn't include fonts in the ZIP)
- Copy `handoff/vocab.json` from V13.7
- Copy all `scripts/` from V13.7
- Copy all `examples/` from V13.7

### 1.2 Create unified plugin manifest
- `.claude-plugin/plugin.json` — updated name, version 14.0.0, description reflecting unified system
- Keep author, repository references

### 1.3 Preserve V13.7 engine code
- **Zero changes to engine/ modules in Phase 1**
- All 28 Python modules remain as-is from V13.7
- Run `selftest.py` to verify integrity

---

## Phase 2: Unified SKILL.md (Session 2-3)

### 2.1 Merge workflow instructions
Combine the best of each source:

**From V13.7 SKILL.md:**
- Split workflow structure (adapted to single-AI)
- Low-request rules
- Free-plan rules
- Import/check workflow (Step D)
- Prop request workflow (Step P)
- Render workflow (Step E)
- Hard rules
- Honest status reporting

**From What-If SKILL.md:**
- Stage-by-stage production detail
- Duration selection (4 options)
- Story blueprint format
- Recording instructions
- Single-AI workflow model
- Creative mission (adapted from moral-only to all categories)

**From Kit SKILL.md:**
- Working rules (read only the reference for the current step)
- "One builds, one judges" principle
- Four stops model (adapted: reduce to ONE approval)
- Environment setup instructions
- Honest limits section

### 2.2 Unified 9-stage workflow
Write the complete SKILL.md covering:
- Stage 1: Category + Ideas (from V13.7 Step A + What-If Stage 2)
- Stage 2: Approval (from V13.7 low-request rules)
- Stage 3: Research + Narration (from What-If Stage 4 + ChatGPT S3)
- Stage 4: Storyboard (from What-If Stage 5.3 + ChatGPT S4)
- Stage 5: Asset Audit (from V13.7 Step D + ChatGPT S5)
- Stage 6: Production Files (from ChatGPT S6)
- Stage 7: Animation (from V13.7 Step E)
- Stage 8: Final Video (from V13.7 Step E)
- Stage 9: QA (from V13.7 Step E + qa.py)

### 2.3 Category-aware instructions
- For each of the 21 categories, include storytelling approach
- Category determines story structure, not a one-size-fits-all template
- What-If moral stories preserved as category #21 with original workflow

---

## Phase 3: Reference Documents (Session 3-4)

### 3.1 Create unified references/ directory
Merge and deduplicate reference documents:

| New File | Primary Source | Secondary Source |
|----------|---------------|-----------------|
| categories.md | V13.7 categories.py | ChatGPT categories.md |
| story-format.md | ChatGPT STORY_JSON_GUIDE.md | What-If story-format.md |
| engine-reference.md | What-If engine-reference.md | V13.7 docs/ |
| ideas-and-scripts.md | What-If ideas-and-scripts.md | ChatGPT CHATGPT_INSTRUCTIONS.md |
| production-guide.md | What-If production-guide.md | V13.7 SKILL.md |
| storyboard-template.md | What-If storyboard-template.md | ChatGPT storyboard format |
| research-rules.md | ChatGPT RESEARCH_RULES.md | — |
| look-and-style.md | V13.7 kit.py art direction | Kit character_sheet.md, look_and_light.md |
| animation-techniques.md | Kit acting_and_poses.md, character_techniques.md | V13.7 articulation.py concepts |
| camera-and-cuts.md | Kit camera_and_cuts.md | V13.7 camera.py documentation |
| sound-and-audio.md | Kit sound_and_subtitles.md | V13.7 audio.py documentation |
| known-errors.md | Kit known_errors.md | V13.7 RENDER_READINESS.md |

### 3.2 Adapt Kit references for 2D engine
The Kit's references describe Three.js techniques. Extract the **principles** (timing, anticipation, follow-through, chain reactions, etc.) and rewrite them for the Skia engine's puppet system. Do NOT copy Three.js code or concepts that require 3D.

---

## Phase 4: Google Colab Integration (Session 4-5)

### 4.1 Create render_colab.py
A standalone Python script that:
- Accepts a project folder (ZIP or directory)
- Installs dependencies (skia-python, numpy, scipy, soundfile, ffmpeg-python)
- Runs the full engine pipeline: align → plan → stills → render → audio → final → qa
- Outputs the MP4 path for download
- Includes clear progress messages

### 4.2 Create Colab notebook (render_notebook.ipynb)
Pre-configured notebook with cells:
1. Install dependencies
2. Upload project files (or mount Google Drive)
3. Import engine
4. Run render pipeline
5. Download MP4

### 4.3 Create COLAB_GUIDE.md
Step-by-step instructions for using Colab on Android phone:
- Open Colab in phone browser
- Upload files
- Run cells
- Download result
- Troubleshooting

---

## Phase 5: Session Continuity (Session 5)

### 5.1 PROGRESS.md
Template for tracking production state:
```
# PROGRESS — [Project Title]
## Current Stage: [1-9]
## Completed:
- [x] Stage 1: Category + Ideas
- [x] Stage 2: Approval
- [ ] Stage 3: Research + Narration
## Next Action: [exact next step]
## Project Files: [list of files created]
## Checkpoints: [stage, operation, status]
```

### 5.2 Checkpoint system
Adapt V13.7's checkpoint.py for the unified workflow:
- Save after each stage
- Track: stage name, last completed operation, next unfinished operation
- Track: missing assets, unresolved issues
- Resume from exact checkpoint

### 5.3 Session continuation instructions
Clear instructions in SKILL.md for:
- How to RESUME in a new chat
- What information to provide
- What NOT to repeat

---

## Phase 6: Testing (Session 6-7)

### 6.1 Engine tests
- Run `selftest.py` — verify all V13.7 tests pass
- Run category validation tests
- Run articulation tests
- Run carry system tests

### 6.2 Workflow tests
- Test idea generation for each of 21 categories
- Test story.json generation against schema
- Test import_handoff.py validation
- Test prop request workflow

### 6.3 Colab rendering test
- Upload example project to Colab
- Run full render pipeline
- Verify MP4 output
- Check QA results

### 6.4 Android compatibility test
- Verify Claude.ai can run pure-Python stages
- Verify Colab notebook works on mobile browser
- Document any limitations

---

## Phase 7: Documentation (Session 7-8)

### 7.1 QUICK_START.md
5-minute guide to first video:
1. Open Claude.ai with plugin loaded
2. Pick a category
3. Approve an idea
4. Follow the workflow
5. Render on Colab
6. Download MP4

### 7.2 ANDROID_INSTALLATION_GUIDE.md
Phone-specific setup:
1. Load plugin into Claude.ai
2. Set up Google Colab (bookmark the notebook)
3. Optional: Termux setup for advanced users
4. Troubleshooting common issues

### 7.3 TEST_REPORT.md
Honest report of what works:
- ✅ Creative workflow (all 9 stages)
- ✅ Engine validation (all tests)
- ⚠️ Rendering (works on Colab, not on phone directly)
- ❌ Three.js/Kit rendering (excluded by design)

### 7.4 CHANGELOG.md
Version history from V8 through V14.0.0

---

## Phase 8: Packaging (Session 8)

### 8.1 Final ZIP structure
```
ULTIMATE_CARTOON_SHORTS_CLAUDE_PLUGIN.zip
└── ultimate-cartoon-shorts/
    ├── .claude-plugin/plugin.json
    ├── SKILL.md
    ├── engine/ (28 Python modules)
    ├── references/ (12 documents)
    ├── fonts/ (3 TTF files)
    ├── examples/ (14 example projects)
    ├── scripts/ (15+ utility scripts)
    ├── handoff/vocab.json
    ├── colab/ (notebook + guide)
    ├── QUICK_START.md
    ├── ANDROID_INSTALLATION_GUIDE.md
    ├── TEST_REPORT.md
    ├── CHANGELOG.md
    └── PROGRESS.md
```

### 8.2 Size estimate
- Engine code: ~300 KB
- References: ~200 KB
- Examples: ~500 KB
- Scripts: ~200 KB
- Fonts: ~200 KB
- Colab: ~50 KB
- Documentation: ~100 KB
- **Total: ~1.5 MB** (well within limits)

---

## What Is NOT Included (and Why)

| Excluded | Reason |
|----------|--------|
| Three.js / WebGL | 3D technology forbidden by requirements |
| Remotion | Requires Node.js + headless Chrome, impossible on Android |
| React / React Three Fiber | Desktop-only rendering framework |
| Poly Haven assets | Tied to Three.js textures |
| Headless Chrome rendering | Impossible on Android |
| Paid APIs | Free-plan requirement |
| ASR model (460 MB) | Optional, too large for phone; fallback timing used instead |
| ChatGPT instructions as separate system | Unified into single Claude workflow |

---

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| skia-python fails on Colab | Low | High | Colab has libEGL; test early. Fallback: Pillow renderer |
| Colab free tier insufficient | Low | Medium | Rendering is fast (~5-9x real time). Free tier is generous |
| 3GB RAM limits Termux | High | Low | Termux is fallback only. Colab is primary |
| Engine bugs in V13.7 | Medium | High | Run selftests. V12.1 was verified with real Skia |
| User cannot use Colab | Low | High | Provide production files that can render on any computer |
| Session limit interrupts workflow | High | Low | Checkpoint/resume system handles this |

---

## Session Plan Summary

| Session | Phase | Key Deliverables |
|---------|-------|-----------------|
| 1 | Foundation | Copy V13.7 engine, fonts, scripts, examples. Run selftests. |
| 2 | Foundation + SKILL.md | Plugin manifest, begin unified SKILL.md |
| 3 | SKILL.md + References | Complete SKILL.md, begin reference documents |
| 4 | References + Colab | Complete references, create Colab notebook |
| 5 | Session continuity | PROGRESS.md, checkpoint system, resume instructions |
| 6 | Testing | Run all selftests, test Colab rendering |
| 7 | Documentation | QUICK_START, ANDROID_GUIDE, TEST_REPORT, CHANGELOG |
| 8 | Packaging | Final ZIP, present to user |

**Estimated total: 8 sessions** (adjustable based on complexity found during implementation)

---

## Approval Request

**This plan preserves:**
- ✅ The complete V13.7 engine (28 modules, 7302 lines)
- ✅ 21 categories with 12 storytelling modes
- ✅ Dark cartoon art style (round-head puppets, ink outlines, flat colours)
- ✅ All example projects
- ✅ Prop/set extension system
- ✅ Checkpoint/resume for free-plan limits

**This plan adds:**
- ✅ Unified single-AI workflow (no ChatGPT handoff needed)
- ✅ Category-aware storytelling (each category has its own approach)
- ✅ V13.7 articulation, carry, and facial systems
- ✅ Google Colab integration for Android rendering
- ✅ Merged reference documents from all four sources
- ✅ Animation techniques adapted from Kit (principles only, not Three.js code)

**This plan removes:**
- ❌ Three.js / WebGL / Remotion (incompatible with requirements)
- ❌ ChatGPT as required middleman (now optional)
- ❌ Duplicate code between What-If and V13.7
- ❌ Duplicate documentation between projects

**Waiting for your approval before implementation begins.**
