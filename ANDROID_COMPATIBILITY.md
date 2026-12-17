# ANDROID_COMPATIBILITY.md — Android Device Analysis and Constraints

## Target Device Specifications

| Spec | Value |
|------|-------|
| Device | Infinix Smart 9 X6532 |
| OS | Android 14 |
| RAM | 3 GB |
| Architecture | ARM |
| Storage | Limited (budget device) |
| Computer available | **NO** |
| Primary interface | Claude.ai on Android (web browser or app) |

---

## What Claude.ai Can and Cannot Do on Android

### What Claude CAN do (via Claude.ai)
- ✅ Generate text (ideas, scripts, storyboards, story.json)
- ✅ Read uploaded files (text, JSON, markdown)
- ✅ Execute Python code (if code execution is enabled)
- ✅ Generate images (DALL-E integration)
- ✅ Run simple Python calculations and data processing
- ✅ Write and edit files within the project

### What Claude CANNOT do on Android
- ❌ Access the phone's filesystem directly
- ❌ Install system packages (libEGL, ffmpeg at system level)
- ❌ Run arbitrary native binaries
- ❌ Access GPU hardware for rendering
- ❌ Execute skia-python (needs libEGL.so.1 — not in Android's library path)
- ❌ Run Node.js or headless Chrome
- ❌ Execute Three.js or Remotion
- ❌ Maintain persistent background processes
- ❌ Run Termux commands (unless user installs Termux separately)

### What a "Claude Skill" actually is
- A Skill is a **markdown instruction document** that Claude reads and follows
- It does NOT install software or give Claude access to the phone
- It does NOT run native code by itself
- It tells Claude what to do, what files to create, what commands to suggest
- Code execution (Python) in Claude.ai runs in a sandboxed environment — NOT on the user's phone

### Critical misunderstanding to avoid
> "Do not pretend that a Skill automatically installs software or gives Claude access to my phone's filesystem."

This is correct. The Skill is instructions for Claude, not an app installer. Any rendering must happen either:
1. Inside Claude.ai's code execution sandbox (if available)
2. In a cloud environment the user accesses
3. Via Termux on the phone (if feasible)

---

## Rendering Path Analysis

### Path A: Claude.ai Code Execution Sandbox

Claude.ai's code execution environment provides:
- Python 3.x with standard libraries
- Possibly numpy, scipy (varies)
- Possibly ffmpeg (via imageio-ffmpeg static binary)
- **NO skia-python** (libEGL dependency blocks it)
- **NO persistent filesystem** between sessions
- **Limited compute time** per execution
- **No GPU access**

**Verdict:** Cannot run the Skia renderer. Can do everything up to rendering (generate story.json, validate it, create all production files).

### Path B: Google Colab (Free Tier)

Google Colab provides:
- Python 3.10+ with full pip access
- numpy, scipy, and any pip packages (including skia-python)
- ffmpeg available
- **GPU available** (T4 or similar)
- 12+ GB RAM
- Persistent Google Drive integration
- Free tier: ~12 hours/day compute

**Workflow:**
1. User generates all project files via Claude.ai on phone
2. User opens Google Colab notebook on phone browser
3. User uploads project files to Colab (or loads from Google Drive)
4. Colab notebook runs the rendering engine
5. User downloads MP4 from Colab (or saves to Google Drive)
6. User accesses MP4 from phone

**Verdict:** VIABLE. This is the most realistic path. The entire engine runs as pure Python with standard dependencies. Colab has everything needed.

**Limitations on phone:**
- Colab web interface is awkward on small screens
- File uploads/downloads require a few taps
- Session may disconnect if phone screen sleeps
- Free tier has usage limits (but generous for short videos)

### Path C: Termux on Android

Termux provides:
- Linux terminal environment on Android
- Python 3.x via `pkg install python`
- ffmpeg via `pkg install ffmpeg`
- pip for Python packages
- Access to Android's filesystem

**skia-python on Termux:**
- The skia-python wheel requires libEGL.so.1
- Android's EGL library is at `/system/lib64/libEGL.so` (or similar)
- Termux does NOT automatically expose system libraries
- **Possible workaround:** `export LD_LIBRARY_PATH=/system/lib64:$LD_LIBRARY_PATH`
- **Risk:** Android's EGL may not be compatible with skia-python's expected version
- **Risk:** May cause crashes or rendering artifacts
- **UNTESTED** — would need experimentation

**3GB RAM constraint:**
- Python + numpy + scipy + skia-python: ~200-400MB
- ffmpeg rendering: ~500MB-1GB peak
- Total: ~1-1.5GB — tight but possibly feasible
- OS and other apps need ~1GB — very tight

**Verdict:** POSSIBLE but HIGHLY UNCERTAIN. Would require significant experimentation. The libEGL issue is the main blocker. 3GB RAM is a secondary concern.

### Path D: Alternative Renderer (No Skia)

Replace skia-python with:
- **Pillow (PIL):** Pure Python, no native dependencies. Can draw shapes, text, images. Slower but works anywhere.
- **Cairo (pycairo):** Similar to Skia, also needs native libraries. Same problem.
- **SVG → PNG:** Generate SVG frames, convert with rsvg-convert or Inkscape. Complex pipeline.
- **HTML Canvas → PNG:** Generate HTML, screenshot with headless browser. Needs Chrome = same problem.

**Pillow-based renderer:**
- Can draw circles, rectangles, lines, text, gradients
- Can composite images (for characters on backgrounds)
- Can produce frame sequences
- Much slower than Skia (pure Python)
- No anti-aliased curves as smooth as Skia
- Would need to rewrite all drawing code

**Verdict:** Feasible but would require rewriting the entire renderer. Quality would be lower. Speed would be much slower.

---

## Recommended Architecture for Android

### Primary: Claude.ai + Google Colab Pipeline

```
┌─────────────────────────────────────────────────────────┐
│                    USER'S PHONE                          │
│                                                         │
│  ┌──────────────────┐     ┌──────────────────────────┐ │
│  │  Claude.ai        │     │  Google Colab             │ │
│  │  (browser/app)    │     │  (browser)                │ │
│  │                   │     │                           │ │
│  │  • Ideas          │     │  • import engine          │ │
│  │  • Script         │     │  • align voice            │ │
│  │  • Storyboard     │     │  • plan + validate        │ │
│  │  • story.json     │     │  • render frames          │ │
│  │  • Validation     │     │  • audio mix              │ │
│  │  • File management│ ──→ │  • final MP4              │ │
│  │                   │     │  • QA check               │ │
│  └──────────────────┘     └───────────┬───────────────┘ │
│                                       │                  │
│                                       ↓                  │
│                          ┌──────────────────────────┐   │
│                          │  Download / Google Drive   │   │
│                          │  → MP4 file on phone       │   │
│                          └──────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

### Plugin Structure

The unified plugin ZIP contains:
1. **SKILL.md** — Claude follows this for the entire workflow
2. **Engine source code** — Python files for rendering
3. **Colab notebook** — Pre-configured Google Colab URL that:
   - Installs dependencies (skia-python, numpy, scipy, soundfile, ffmpeg)
   - Accepts project file upload
   - Runs the full render pipeline
   - Outputs MP4 for download
4. **Reference documents** — Categories, story.json format, research rules
5. **Example projects** — Working examples across all 21 categories

### Fallback: Termux (Advanced Users Only)

If the user wants to try rendering directly on the phone:
1. Install Termux from F-Droid (not Play Store)
2. `pkg install python ffmpeg`
3. Attempt skia-python installation with libEGL workaround
4. If it works, the engine runs natively
5. If it fails, fall back to Colab

**This should be documented but NOT the primary path.**

---

## What the Plugin Can Realistically Deliver on Android

### Fully on Phone (via Claude.ai)
- ✅ Idea generation (21 categories, 12 modes, 10 ideas)
- ✅ Script writing (narration, hook, payoff)
- ✅ Storyboard creation (shot-by-shot)
- ✅ story.json generation (with all valid names)
- ✅ Research and source verification (web search)
- ✅ Asset audit (what exists, what's missing)
- ✅ Prop request workflow (describe new props)
- ✅ File validation (import_handoff.py logic in Python)
- ✅ Session continuity (checkpoint/resume)

### Requires Google Colab (or similar cloud)
- ⚠️ Voice alignment (engine align — needs scipy + optional ASR)
- ⚠️ Contact sheet rendering (engine stills — needs skia-python)
- ⚠️ Frame rendering (engine render — needs skia-python + libEGL)
- ⚠️ Audio mixing (engine audio — needs ffmpeg + soundfile)
- ⚠️ Final MP4 assembly (engine final — needs ffmpeg)
- ⚠️ QA checks (engine qa — needs ffprobe)

### NOT Possible on Target Device
- ❌ Three.js / WebGL rendering (Kit approach)
- ❌ Real-time preview / studio mode
- ❌ Headless Chrome rendering
- ❌ GPU-accelerated rendering on device

---

## Honest Status

The plugin will work end-to-end on the user's phone **if** Google Colab (free) is used for the rendering steps. The entire creative and planning workflow runs inside Claude.ai. The rendering is a Colab notebook that the user opens, pastes/uploads files into, and runs.

If neither Colab nor Termux-with-libEGL works, the plugin can still deliver all production files (script.txt, storyboard.md, story.json, sources.md, asset_check.md) that could be rendered on any computer with Python 3.10+ and skia-python installed.

The plugin does NOT pretend to render MP4s directly on the phone. It clearly explains what needs cloud compute and provides the simplest possible path to get it done.
