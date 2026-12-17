# WORKFLOW_COMPARISON.md — Comparison of All Four Project Workflows

## Workflow Overview

### 1. V13.7 (cartoon-animation-v13_7) — Split Claude + ChatGPT Pipeline

```
Stage A: Claude → 10 ideas → user picks ONE → IDEA CARD
         ↓ (user pastes card into ChatGPT)
Stage S3: ChatGPT → research (factual) → narration → script.txt
Stage S4: ChatGPT → script analysis → storyboard plan
Stage S5: ChatGPT → asset/prop audit → prop_request.md if needed
Stage S6: ChatGPT → 5 files (script.txt, sources.md, asset_check.md, storyboard.md, story.json)
         ↓ (user records voice, gives files + voice to Claude)
Stage D: Claude → IMPORT → import_handoff.py validates everything
         → FIX LIST if errors (paste back to ChatGPT)
         → PROP REQUEST if unsupported props
Stage P: Claude → draws new props/sets → props_custom.py / sets_custom.py
Stage E: Claude → align → plan → stills → render → audio → final → qa → MP4
```

**Approval gates:** ONE (the idea card). Everything after runs autonomously.
**Session continuity:** PROGRESS NOTE (ChatGPT side), checkpoint.py (Claude side).
**Free-plan optimization:** low-request mode, minimal messages, one stage per message.

### 2. What-If v12.3 — Single Claude Workflow

```
Stage 1: Intake → ask "where to start?"
Stage 2: Generate 10 story ideas → user picks one
Stage 3: Choose video duration (4 options)
Stage 4: Story blueprint + narrator script → user records voice
Stage 5: Production (5 sub-stages):
  5.1 Prepare → check dependencies
  5.2 Transcript + audio → engine align
  5.3 Storyboard → storyboard.md + story.json
  5.4 Characters → engine characters
  5.5 Plan + contact sheet → engine plan → engine stills → semantic audit
  5.6 Render → engine render → engine audio → engine final
  5.7 Verify + deliver → engine qa → MP4
```

**Approval gates:** FOUR (idea, script+voice, set still, final video).
**Session continuity:** PROJECT_NOTES.md.
**Single AI:** all stages done by Claude (no ChatGPT needed).

### 3. ChatGPT Pack — ChatGPT-Side Workflow (Part of V13.7)

```
Receive IDEA CARD from Claude
→ APPROVE gate (one approval)
→ S3: Research + narration → script.txt (locked)
→ S4: Script analysis (sentence-by-sentence table)
→ S5: Asset audit → prop_request.md if needed
→ S6: Generate 5 files
→ QC checklist (10-point)
→ Deliver files to user
```

**Approval gates:** ONE (APPROVE on idea card).
**Output:** 5 production files handed off to Claude for rendering.

### 4. Cartoon Shorts Kit — Single Claude Code Workflow

```
Step 0: Environment setup (npm install, fetch-assets, typecheck, check)
Step 1: Script → references/script.md (idea, hook, ~205-235 words)
        → USER STOP 1+2: approve idea + record voice
Step 2: Production sheet → references/production_sheet.md (one row per sentence)
Step 3: Build the set in Three.js → render one still
        → USER STOP 3: approve still
Step 4: Characters → cast.ts (Style3 + Face data)
Step 5: Animation → pure functions of frame (poses, walk cycles, gestures)
Step 6: Camera → pure function of frame (shipCam)
Step 7: Checkers → camera_check, contacts, flaw_scan → PASS/FAIL
Step 8: Render → Remotion → MP4 → sound mix → delivery
        → USER STOP 4: hand over files
```

**Approval gates:** FOUR (idea, script+voice, set still, final video).
**Rendering:** Remotion + Three.js (headless Chrome, GPU recommended).
**Output:** 1080x1920 vertical MP4 at 30fps.

---

## Detailed Comparison Matrix

| Aspect | V13.7 | What-If v12.3 | ChatGPT Pack | Kit (Three.js) |
|--------|-------|---------------|--------------|----------------|
| **Idea generation** | 21 categories, 12 modes, 10 ideas | What-If only, 10 ideas | N/A (receives ideas) | Any topic, single idea |
| **Approval model** | ONE gate | FOUR gates | ONE gate | FOUR gates |
| **Narration writing** | ChatGPT (S3) | Claude (Stage 4) | ChatGPT (S3) | Claude (Step 1) |
| **Research** | ChatGPT with RESEARCH_RULES.md | Claude with web search | ChatGPT with rules | Claude with search |
| **Script format** | 6-14 words/sentence, locked | 6-14 words/sentence | 6-14 words/sentence, locked | ~205-235 words total |
| **Storyboard** | ChatGPT writes story.json + storyboard.md | Claude writes story.json + storyboard.md | ChatGPT writes both | Claude writes production sheet |
| **Asset audit** | ChatGPT (S5) → prop_request.md | Claude (Stage 5.3) | ChatGPT (S5) | Claude (Step 3-4) |
| **Validation** | import_handoff.py (Claude) | engine plan (Claude) | N/A (handoff) | checkers (camera, contacts) |
| **Rendering** | Skia-Python | Skia-Python | N/A | Remotion + Three.js |
| **Voice source** | User recording | User recording | N/A | User recording |
| **Voice alignment** | engine align (ASR or fallback) | engine align (ASR or fallback) | N/A | voice_prep.py + words.json |
| **Output format** | 9:16 or 16:9, 144p-2160p | 9:16 or 16:9, 720p-1080p | N/A | 1080x1920 (9:16 only) |
| **QA system** | engine qa (ffprobe-based) | engine qa (ffprobe-based) | N/A | flaw_scan.py (pixel-based) |
| **Subtitles** | None (removed in V12.2) | None (removed in V12.2) | N/A | Word-by-word (always on) |
| **Session resume** | checkpoint.py + PROGRESS NOTE | PROJECT_NOTES.md | PROGRESS NOTE | N/A |
| **Multi-AI** | Yes (Claude + ChatGPT) | No (Claude only) | ChatGPT only | No (Claude Code only) |

---

## Workflow Strengths and Weaknesses

### V13.7 (Best foundation for unification)
**Strengths:**
- Most complete system (21 categories, full engine, split workflow)
- Lowest approval friction (ONE gate)
- Free-plan optimized (minimal Claude usage)
- Checkpoint/resume system
- V13.7 additions (articulation, carry, facial) significantly improve animation quality
- Already incorporates ChatGPT pack

**Weaknesses:**
- Split workflow adds complexity (user must switch between Claude and ChatGPT)
- ChatGPT side is documentation-only (no code execution)
- User must manually transfer files between AIs
- skia-python rendering impossible on Android
- Some V13.7 features not yet visually verified

### What-If v12.3
**Strengths:**
- Complete single-AI workflow (no handoff needed)
- Excellent reference documentation
- Detailed stage-by-stage production guide
- More user approvals (safer for beginners)

**Weaknesses:**
- Single category only (What-If moral stories)
- Missing V13 engine improvements (categories, articulation, carry)
- Four approval gates = more Claude usage
- No checkpoint system
- Superseded by V13.7

### ChatGPT Pack
**Strengths:**
- Extremely detailed story.json schema
- Comprehensive quality control checklist
- PROGRESS NOTE system for free-plan limits
- Well-tested on free ChatGPT plan

**Weaknesses:**
- No code (cannot render or validate)
- Depends entirely on Claude side for rendering
- Separate from the engine (must be kept in sync manually)

### Cartoon Shorts Kit (Three.js)
**Strengths:**
- Most sophisticated visual quality (3D lighting, HDRI skies, detailed sets)
- Excellent character animation (3D skeleton, IK, planted feet)
- Automated checkers (camera, contacts, flaw detection)
- Detailed reference documents (9 files covering every aspect)
- Word-by-word subtitles

**Weaknesses:**
- **INCOMPATIBLE:** Three.js, WebGL, 3D rendering
- Requires desktop (8GB+ RAM, Node.js, GPU)
- Impossible on Android
- Only one example scene (pirate ship)
- No full-short production system
- No multi-category support
- Very different art style (3D world vs flat 2D)

---

## Features to Preserve in Unified Plugin

From **V13.7:**
- The complete engine (all 28 modules)
- 21 categories and 12 modes
- Split workflow (or unified single-AI workflow)
- Checkpoint/resume system
- Prop request workflow
- V13.7 articulation, carry, and facial systems
- All example projects
- Import/validation pipeline

From **What-If v12.3:**
- Reference documents (engine-reference.md, production-guide.md)
- Single-AI workflow option
- Stage-based approval model (optional)
- Detailed idea generation rules

From **ChatGPT Pack:**
- Story.json schema and valid name catalogues
- 10-point QC checklist
- PROGRESS NOTE system
- Research rules

From **Cartoon Shorts Kit:**
- Reference document structure and quality
- Checker concepts (adapted to 2D engine)
- Character design rules (proportions, colours)
- Camera and cuts reference
- Sound and subtitle techniques (without the Three.js implementation)
- Known errors troubleshooting

---

## Duplicate Systems to Combine

1. **Engine code:** What-If v12.3 engine → superseded by V13.7 engine. Keep only V13.7.
2. **Categories:** ChatGPT pack categories.md = V13.7 engine/categories.py. Keep only V13.7 as source of truth.
3. **Story.json schema:** ChatGPT pack STORY_JSON_GUIDE.md and V13.7 handoff/vocab.json describe the same thing. Unify into one reference.
4. **Workflow instructions:** What-If SKILL.md and V13.7 SKILL.md overlap heavily. Merge into one unified SKILL.md.
5. **Scripts/selftests:** Both V13.7 and What-If have selftest scripts. Keep only V13.7's (they test the same engine).
6. **Reference docs:** What-If references/ and Kit references/ have overlapping topics. Merge content, keep 2D engine constraints.
7. **Examples:** What-If has 5, V13.7 has 14 (including What-If's). Keep only V13.7's set.

---

## Incompatible Technologies

| Technology | Source | Issue | Resolution |
|-----------|--------|-------|------------|
| Three.js / WebGL | Kit | 3D rendering forbidden by requirements | EXCLUDE entirely |
| Remotion | Kit | Requires Node.js + headless Chrome | EXCLUDE entirely |
| React / React Three Fiber | Kit | Desktop-only rendering framework | EXCLUDE entirely |
| HDRI sky environments | Kit | Tied to Three.js renderer | Replace with V13.7 sky drawing |
| Poly Haven CC0 assets | Kit | Tied to Three.js textures | Not needed for 2D engine |
