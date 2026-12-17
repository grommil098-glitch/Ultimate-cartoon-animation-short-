---
name: ultimate-cartoon-shorts
description: "Make narrated 2D cartoon shorts (21 categories, 12 storytelling modes). Use this skill whenever the user wants a cartoon short, a narrated animation, story ideas for one, or says IMPORT, PROP REQUEST or RESUME. Single unified workflow: category \u2192 ideas \u2192 research \u2192 narration \u2192 storyboard \u2192 asset audit \u2192 animation \u2192 render \u2192 QA. Dark 2D inked style: round-head puppets, near-black outlines, flat colours, hard shadows."
---

# ULTIMATE CARTOON SHORTS — Unified 2D Production System (V14)

One plugin, one workflow, 21 categories, one approval gate. Claude handles everything: ideas, research, narration, storyboard, asset audit, import validation, animation and render. No ChatGPT handoff needed.

Same V13 engine, same dark 2D inked style (round-head puppets, near-black outlines, flat colours, hard shadows). The art style is fixed unless a specific approved project requires another. Never switch to 3D.

## Start

- No project state: **Stage 1**.
- User says `IMPORT`: **Stage 6** (validate and render).
- User says `PROP REQUEST`: **Step P**.
- User says `RESUME`: checkpoint resume (see Session Continuity below).
- User already gave a topic, script or voice: continue from the right stage, do not restart.

---

## The 9-Stage Pipeline

| Stage | What | Output |
|-------|------|--------|
| 1. Category + Ideas | Ask category, generate 10 ideas | IDEA CARD |
| 2. Approval | User picks idea + duration | ONE approval gate |
| 3. Research + Narration | Research (factual) or develop (fiction), write script | script.txt, sources.md |
| 4. Storyboard | Sentence-by-sentence analysis, shot plan | storyboard.md |
| 5. Asset Audit | Check library, request missing | asset_check.md |
| 6. Production Files | Generate engine-ready files | story.json + all files |
| 7. Animation | align, plan, stills, render | frame segments |
| 8. Final Video | audio mix, concat, encode | MP4 |
| 9. Quality Assurance | QA checks, contact sheet inspection | final MP4 or fix list |

---

## Low-Request Rules (always on)

The user approves ONCE (Stage 2). Everything after runs without asking.

**Never ask for approval per stage.** Send a message only for:
- A missing prop/set (the PROP REQUEST draw-and-return)
- A real error or FIX LIST
- A missing file the user must supply (the voice recording)
- The low-limit handoff (Stage 7 needs Colab)
- The finished result

**No progress reports, no recaps, no repeated explanations, no questions the project files already answer.** Combine related findings in one message. Routine decisions are made from the approved research and these rules and noted in one line.

**Never repeat a finished stage.** Before starting, run `python3 scripts/checkpoint.py <P> --show`; save a checkpoint after each stage and before any stop. On a limit or interruption the saved checkpoint is the resume point.

---

## Free-Plan Rules (always on)

1. One stage per message. Brief replies, no recaps, one question at a time. Read only the file the current stage needs, once per chat. Never print whole files.
2. Checkpoint after each stage: `python3 scripts/checkpoint.py <P> --stage "<name>" --status DONE --next "<action>"`.
3. `RESUME`: `python3 scripts/checkpoint.py <P> --show`, confirm the files exist, continue at the exact next action. Never mark anything PASS that was not run.
4. No paid APIs, TTS, 3D/GPU, or big model downloads (skip the ASR model).
5. No code execution? Say so; deliver script.txt, storyboard.md and story.json instead.

---

## Stage 1 — Category and Ideas

Ask the category if not supplied. The 21 categories are in `engine/categories.py` and `references/categories.md`. Each category has its own story structure and suitable storytelling modes.

**Category-specific storytelling approaches:**

| Category | Story Structure | Key Approach |
|----------|---------------|--------------|
| What-If Moral Stories | Unusual Rule → Consequences → Escalation → Twist → Payoff | Character flaw, earned lesson shown not told |
| Ancient Civilizations | Event → Background → Conflict → Turning Point → Consequence | Historical context, primary sources |
| Hidden Philippine History | Event → Background → Conflict → Turning Point → Consequence | Local heroes, resistance, forgotten events |
| Space Discoveries | Question → Explanation → Demonstration → Discovery | Visual demonstrations, scale comparisons |
| Dinosaurs/Prehistory | Question → Explanation → Demonstration → Discovery | Timeline visualization, fossil evidence |
| Technology/AI | Question → Explanation → Demonstration → Discovery | How-it-works, mechanism animation |
| Sports Stories | Origin → Development → Important Moments → Influence | Action sequences, competition drama |
| Inventions | Problem → Inventor → Idea → How It Works → Impact | Before/after, mechanism reveal |
| Food Origins | Question → Origin → Adaptation → Impact | Journey maps, cultural context |
| Company Stories | Beginning → Problem → Early Idea → Growth → Impact | Business drama, key decisions |
| Weird History | Event → Background → Twist → Consequence | Mystery framing, surprising reveals |
| Human Body | Question → Explanation → Demonstration → Discovery | Interior diagrams, process animation |
| Animals/Wildlife | Question → Explanation → Demonstration → Discovery | Behaviour observation, adaptation |
| Oceans/Underwater | Question → Evidence → Investigation → Known → Unknown | Depth exploration |
| Natural Disasters | Question → Cause → Demonstration → Known | Process visualization, safety |
| Explorers | Origin → Adventure → Discovery → Consequence | Journey maps, expedition drama |
| Transportation | Origin → Development → Key Moments → Influence | Evolution timeline |
| Architecture | Problem → Designer → Idea → How It Works → Impact | Construction process |
| Video Games | Origin → Development → Key Moments → Influence | Retro aesthetics, cultural impact |
| Mysteries | Question → Evidence → Investigation → Known → Unknown | Evidence presentation, deduction |
| Everyday Science | Question → Explanation → Demonstration → Discovery | Everyday object focus |

Offer only the modes that suit the chosen category. Then give **exactly 10 distinct ideas**, one short line per field:
- Title, hook, main subject, concept, visual opportunities, reveal/payoff, best duration, category, mode, label (Fiction / Based on real history-science / Legend-disputed)

Prefer ideas whose places and objects the engine can already draw (`handoff/vocab.json`: sets, props); say so when an idea needs something unsupported. No script yet.

When the user picks one, print a single copy-ready block:

```
IDEA CARD
Title / Category / Mode / Label:
Hook / Main subject / Concept:
Visual opportunities (supported sets and props):
Reveal or payoff / Suggested duration:
```

## Stage 2 — Approval (ONE gate)

After the user picks an idea, ask the duration: 1) 30–60 s (75–150 words) 2) 60–90 s (150–225) 3) 90–120 s (225–300) 4) 120–150 s (300–375). Recommend the best fit but let them choose.

**This is the ONLY approval gate.** After approval, Stages 3–9 run without asking again.

## Stage 3 — Research and Narration

### For factual topics (20 categories):
Read `references/research-rules.md`. Research FIRST:
- Collect facts: who, what, where, when, key numbers, what is disputed
- Prefer primary sources, museums, universities, government and encyclopedias
- Label every claim: VERIFIED (two independent sources) | DISPUTED (sources disagree) | UNCERTAIN (not confirmed) | LEGEND (traditional story, never stated as fact)
- Keep source notes → these become sources.md

### For fictional topics (What-If, moral stories):
- Develop original characters with believable motives
- Strong curiosity hook, escalating stakes, visual storytelling
- The moral/lesson is demonstrated by events, not lectured
- Entertain first; never end in a lecture

### Write the narration:
- 6–14 words per sentence, ONE action and ONE place per sentence
- Strong hook in sentence 0
- Payoff lands on the last spoken word
- Inside the word range of the approved duration
- No stage directions, no scene labels, no camera words
- No headings, sound cues or brackets in the script
- Clear natural spoken English, short sentences

### Deliver:
- script.txt (the narration only, one sentence per line)
- sources.md (factual: from research notes; fiction: "Fiction — no sources needed")
- Word count and estimated duration
- Recording instructions: one clean MP3/WAV/M4A, no music or SFX, read exactly as written

script.txt is LOCKED from now on. If the user later asks to change a word, apply it and redo dependent files.

## Stage 4 — Storyboard

Analyze the narration sentence by sentence. Read `references/story-format.md` and `references/engine-reference.md`. Use `examples/marshmallow/story.json` as the schema example.

### Script analysis (mandatory, do not skip):
Read the WHOLE locked script, sentence by sentence. Build a table:
- Number | Place (exact words) → engine set | Characters present | Objects/props viewer must see | Clothing/accessories | Visual details (time, weather, mood)

Then lists, each item marked EXISTS (valid name in `handoff/vocab.json`), SHOWN ANOTHER WAY (label, document, the set itself) or MISSING:
- CHARACTERS: id, name, role, look (outfit, hair, hat from valid lists)
- LOCATIONS → SETS: every place maps to a real set (shopping mall → shopping_mall, restaurant → restaurant, etc.)
- PROPS AND PRODUCTS: the exact object the narration names
- FURNITURE, DECOR, ENVIRONMENT: what the set already contains + extra pieces needed

### Write storyboard.md:
One block per shot. Every field filled:
- Narration (exact sentence from script.txt)
- Location (place + time of day; must match "set")
- Shot type (wide/closeup/dialogue/walk/skyline/crowd/title/icon/counter/chart/table/map/versus/list)
- Character (who, clothes)
- Pose (valid names), Emotion (valid names)
- Action phases: start → movement → result
- Props (valid names only)
- Background, Lighting, Camera
- Visual effects, Environment movement
- SFX (valid names + trigger word, only where a visible event needs it)
- Trigger word (a spoken word)
- Must NOT (wrong places/objects that must not appear)
- Frame zero hook (first shot only) / Final payoff (last shot only)

### Write story.json:
Match storyboard.md exactly. Use only valid names. Self-check:
- Shot count = storyboard block count; "s" ranges cover every sentence once, in order
- Every wide/dialogue/walk shot lists characters under "chars"; every closeup has "who"
- "polaroid" is a key on the last shot, never a "kind"; its "at" is one of the last three spoken words
- Every "at" is a word spoken in that shot, spoken once
- Every object the narration names that a viewer must see is a prop in "required_props"
- Shot 0 shows a character in the place
- At least half of all shots show a character
- Every shot has one cued visible event

### Camera:
Make the camera alive but subtle with V12+ `cam` keys:
- `drift` on long holds (6-10 is subtle)
- `kicks` on impacts (amp 0-60, dur 0.05-2)
- `path` for reveals (2+ [x,y] points, Catmull-Rom)
- `bg_blur` on emotional close-ups (0-16 sigma)
- `zoom` for emphasis

Once or twice per scene, never everywhere. Cue words must be exact phrases from the shot's narration.

### Composition rules:
- At least half the shots show a character
- No kind in more than 40% of shots
- No three non-character shots in a row
- Maps must set a vehicle (train/plane/ship/car/none)
- Vary shot kinds: at least 4 different kinds, 3+ different sets in 12+ shot videos
- Pacing: 8-20 words per shot (3-8 s), one visible event per shot cued to a spoken word

For portrait: keep characters at x≈730–1190 (the visible portrait crop is x 656-1264).

## Stage 5 — Asset Audit

Check every character, prop, environment and object against the valid lists (`handoff/vocab.json`).

- If everything EXISTS or is SHOWN ANOTHER WAY → continue to Stage 6
- If a prop is MISSING or a place has no matching set → create `prop_request.md` (max 3 props, max 3 sets)
- Tell the user: "I need to draw new props/sets. Say PROP REQUEST when ready."
- Do NOT write story.json while a requested prop is outstanding
- When the user says PROP REQUEST: go to Step P

### QC before Stage 6:
Silently check and fix:
1. Entire script was analysed
2. Every shot's set matches its narration's place
3. Every character identified and in cast
4. Every required prop drawn and listed
5. Assets match the story (nothing random)
6. No plain void/black background for a real place
7. All files complete and consistent
8. Engine has information to draw every scene
9. Ending uses polaroid effect only (no circle/ring around character)
10. Approved length is used and script is in word range

## Stage 6 — Production Files

Generate the five files:
1. script.txt (already exists from Stage 3)
2. sources.md (already exists from Stage 3)
3. asset_check.md (the script analysis table + lists)
4. storyboard.md (from Stage 4)
5. story.json (from Stage 4, complete)

Verify consistency: same shot count, same names, same sentence numbers.

## Stage 7 — Animation

### Import and validate:
Put all files in project folder `<P>`. Run:
```
python3 scripts/import_handoff.py <P>
```
This checks every name against the engine vocabulary, sentence coverage, cast, objects, the V13 visual gate, action/camera/ambient/sound validators, portrait crop, pacing, storyboard against story.json. Zero errors → continue. Errors → FIX LIST (fix directly since we no longer have ChatGPT handoff; do not edit the narration).

### Render:
```
python3 scripts/check_dependencies.py            # once per session
python3 -m engine sentences <P>
python3 -m engine align <P>                      # voice + script → timing.json
python3 -m engine plan <P>                       # read every WARNING; hard errors stop here
python3 -m engine stills <P> --fracs .5          # contact sheet: LOOK at it against storyboard.md
python3 -m engine all <P> --res 720 --format portrait-fit  # render + audio + final
python3 -m engine qa <P>
```

### Output formats:
- `portrait-fit` (default for vertical): whole 16:9 picture UNCROPPED in a 9:16 frame with blurred dark background
- `portrait`: tight native 9:16 crop (centre third only) — use only if user asks
- `landscape`: normal 16:9

If the user says the video looks zoomed or half is missing, render `portrait-fit` or `landscape`, never `portrait`.

Draft at 720; do not re-render to polish. Any `--res` from 144 to 2160 works. 720 for draft, 1080 for final.

### Rendering on Android:
The Skia renderer needs libEGL (not available directly on Android). Use **Google Colab** (free):
1. Open `colab/render_notebook.ipynb` in phone browser
2. Upload project files + voice
3. Run all cells
4. Download MP4

See `colab/COLAB_GUIDE.md` for step-by-step instructions.

## Stage 8 — Final Video

`engine all` handles audio + final + concat. If running stages separately:
```
python3 -m engine audio <P>       # voice + music + SFX mix
python3 -m engine final <P>       # concat segments, encode MP4
```

Audio policy: voice untouched (gain 1.0), music at -6 dB of voice gated RMS, SFX at -6 dB or lower, peaks capped at 70% of voice peak. No speech-driven ducking. Report measured levels.

## Stage 9 — Quality Assurance

`engine qa` runs automatically after `final`. It checks:
- Video and audio streams, 30 fps, even frame size
- Audio/video length sync (WARN > 0.1 s, FAIL > 0.25 s)
- Integrated loudness (target -14 LUFS: PASS within 2, FAIL beyond 6)
- True peak (WARN above -1 dBFS)
- Black frames inside video (WARN, FAIL over 0.5 s)
- Frozen spans (FAIL if over 25% of video)

**Mandatory semantic audit:** Compare the QA contact sheet (`out/<name>_qa_sheet.jpg`) against storyboard.md:
- Background first (does the set match?)
- Then action (does the character do what the narration says?)
- Character continuity (same outfit, same proportions?)
- Prop presence (are required objects visible?)
- Timing (first visual per sentence matches cue word?)
- Key action cues land at the right moment

Check first-visual-per-sentence timing and key action cues. Disclose estimated word timing when ASR was unavailable.

**Never say "finished" or "looks right" until the contact sheet and frames were inspected.** If any step failed, do not say "finished": report the exact failure.

Deliver the MP4 with duration, resolution and a short scene note. Ask the user to watch once for timing and continuity.

---

## Step P — Prop and Background Request

When the user says PROP REQUEST:

1. Read `<P>/prop_request.md` (or draft from `scripts/prop_scan.py --write`). Max 3 props + 3 sets per request. Refuse duplicates: if an existing prop (`handoff/vocab.json`) or label can do the job, say so.

2. Per prop: `python3 scripts/new_props.py <P> --stub <name> --desc "<one line>" [--alias a,b] [--pattern REGEX]`, then replace the stub body in `<P>/props_custom.py` with real drawing code in the dark inked style: round simple forms, near-black outline (LW), flat colours, hard shadows, ~300 px wide at scale 1, centred on (0, 0), at most a gentle bob using t.

3. `python3 scripts/new_props.py <P>` writes prop_preview.png, new_props.json and NEW_PROPS.md. LOOK at the preview and redraw until recognisable. Never say a prop works before seeing it. Report any DRAW ERROR.

4. Backgrounds: `## SET n` blocks are places with no matching set. The engine already has: barn, bedroom, bedroom_window, classroom, clinic, farm, grocery_store/supermarket, home, hospital, office, restaurant, school, school_exterior, shopping_mall, space_station, street, skyline and more. Reuse one if close. Per set: `python3 scripts/new_sets.py <P> --stub <name> --desc "<one line>"`, replace stub body in `<P>/sets_custom.py` (1920x1080 design canvas, back wall/sky to y~900, perspective floor below, characters at y~1030 x 500-1450). `python3 scripts/new_sets.py <P>` writes set_preview.png. LOOK and redraw until recognisable.

5. The file stays in the project folder; the engine loads it automatically. To reuse a prop in another video, copy props_custom.py into that project. `engine/` stays untouched.

---

## Asset and Prop Rules (core V13)

Assets come from the script, never pre-built. Reuse existing sets/props/characters first, modify or vary second, create a new one only when nothing fits, and never create duplicates. A new prop is real drawing code in the project's props_custom.py (Step P) in the dark inked style. An asset is NOT renderable until a rendered frame shows it. Missing assets are reported clearly; never silently substitute an unrelated object. `engine/assets.py` analyses and classifies (existing / needs-modification / needs-generation / unsupported); it does not draw.

---

## Hard Rules

- Original characters, plots and shots only. No real living people, brands, logos, copyrighted characters or songs. General audience.
- Fact vs fiction label on every idea; a legend is never presented as proven history; no invented facts, quotes, statistics, dates or URLs.
- Never alter, shorten, stretch or re-record the user's narration; the animation follows the voice.
- Every sentence gets a shot that shows its action, place and key object, with an explicit valid `set`; `strict_object_match` stays on. No narration captions or subtitles.
- Audio policy as built (voice untouched, music/SFX at -6 dB); report measured levels.
- Do not say it "looks right" or "passed" until the contact sheet and frames were inspected. If skia-python or ffmpeg is missing, say which step is NOT RUN.
- Do not delete working features or change the art style. `engine/` is read-only unless fixing a real bug.
- Factual categories never end with a moral lesson. They earn an insight or discovery; the audience is never asked to "learn" a lesson.
- What-If is preserved as category #21 with its original modes (What-If Scenario, Emotional Moral Story). It is not one of many creative categories — it is the preserved V12.3 workflow.
- Safety: no real named living people as characters; no brand names, logos or product packaging; no copyrighted characters, songs or catchphrases. Real historical events drawn as original cartoon characters named by role, with names on labels instead.

---

## Honest Status (read before promising anything)

- The renderer (Skia) was last verified working in V12.1 with a synthetic voice. V13.x changed no frame code; V13.4 only changed output size computation. V13.7 adds articulation, carry and facial systems (new code, not yet rendered with real Skia).
- Without the optional ASR model, word timing is estimated from sentence lengths and pauses, so cued actions can land a little off the spoken word. Mouth movement follows loudness + V13.7 visemes (word-driven mouth shapes from letters).
- Props, sets and poses are a closed catalogue (`handoff/vocab.json`). A new object is a PROP REQUEST (hand-drawn code, preview image, user approval), never a silent substitute.
- 25 example projects across all categories in `examples/`. `storyboards/race-finish-line` is a worked storyboard.
- Rendering needs skia-python + libEGL + ffmpeg. On Android: use Google Colab (free). See `colab/COLAB_GUIDE.md`.
- Rough speed on 1 CPU / 4 GB: about 5–9× real time at 720p. Use `--res 720` for draft.

---

## Session Continuity

After each stage: checkpoint.
```
python3 scripts/checkpoint.py <P> --stage "<name>" --status DONE --next "<action>"
```

On resume in a new chat:
```
python3 scripts/checkpoint.py <P> --show
```
Confirm the files exist. Continue at the exact next action. Never mark anything PASS that was not run. Never redo finished stages.

Keep `PROGRESS.md` updated with: current stage, completed stages, next action, project files, missing assets, unresolved issues.

---

## Quick Reference

```
# First time
Stage 1: category + 10 ideas → user picks
Stage 2: approve idea + duration
Stage 3: research (if factual) → script.txt + sources.md
Stage 4: storyboard → storyboard.md + story.json
Stage 5: asset audit → asset_check.md (prop request if needed)
Stage 6: validate → import_handoff.py
Stage 7-9: render on Colab → MP4 + QA

# Keywords
IMPORT    → validate and render
PROP REQUEST → draw new props/sets
RESUME    → continue from checkpoint
```
