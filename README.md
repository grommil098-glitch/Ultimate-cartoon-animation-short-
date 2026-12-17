# Ultimate Cartoon Shorts — Claude Plugin

**Version 14.0.0**

Unified 2D cartoon short production system. 21 categories, 12 storytelling modes, Skia-based renderer. Complete idea-to-MP4 pipeline that works with Claude.ai on Android phones (Google Colab for rendering).

## Structure

```
.claude-plugin/plugin.json       — Plugin manifest
skills/ultimate-cartoon-shorts/  — Main skill
├── SKILL.md                     — 9-stage workflow (category → ideas → render)
├── engine/                      — 29 Python modules (7,300+ lines)
├── references/                  — 12 documentation files
├── fonts/                       — 3 bundled fonts
├── examples/                    — 25 example projects (all 21 categories)
├── scripts/                     — 31 utility scripts
├── handoff/vocab.json           — Engine vocabulary
└── colab/                       — Google Colab notebook for phone rendering
```

## Quick Start

1. Load this plugin into Claude.ai
2. Say "I want to make a cartoon short"
3. Pick a category and an idea
4. Record your voice reading the script
5. Render on Google Colab (free)
6. Download your MP4

See `QUICK_START.md` for the full 30-minute guide.

## Categories (21)

What-If Moral Stories · Ancient Civilizations · Hidden Philippine History · Space Discoveries · Dinosaurs/Prehistory · Technology/AI · Sports Stories · Inventions · Food Origins · Company Stories · Weird History · Human Body · Animals/Wildlife · Oceans · Natural Disasters · Explorers · Transportation · Architecture · Video Games · Mysteries · Everyday Science

## Requirements

- Claude.ai (free plan works)
- Google account (for Colab rendering — free)
- Phone voice recorder
- Internet connection

No computer, no paid tools, no Termux needed.

## Files

- `QUICK_START.md` — First video in 30 minutes
- `ANDROID_INSTALLATION_GUIDE.md` — Phone setup
- `TEST_REPORT.md` — What works, what needs cloud
- `CHANGELOG.md` — Version history (V8 through V14)
- `PROGRESS.md` — Session continuity tracker
