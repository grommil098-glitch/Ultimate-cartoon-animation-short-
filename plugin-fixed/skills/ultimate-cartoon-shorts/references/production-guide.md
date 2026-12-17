# Production guide (Stage 5 in full)

SKILL.md keeps the mandatory rules; this file has the full detail. Use it when running Stage 5.

## Stage 5 — Voiceover timing and production

Use the bundled renderer. The project root is this skill directory. Treat engine code and references as read-only unless a genuine bug fix is required.

### 5.0 Locate and prepare

- Locate this skill folder and verify `engine/__main__.py`, `engine/`, `scripts/setup.sh`, `fonts/`, `references/` and `examples/marshmallow/` exist.
- Create a project directory such as `~/whatif-moral-videos/<slug>/` in the writable workspace.
- First run `python3 scripts/check_dependencies.py`. It checks imports for `skia` (provided by the `skia-python` package), `numpy`, `scipy` and `soundfile`, plus FFmpeg on PATH. If the check passes, skip setup; do not reinstall. If imports are missing in a fresh runtime, run `bash <skill>/scripts/setup.sh` once. It installs the packages in `requirements.txt` when PyPI access is available.
- The user's settings for **Create and edit files** and **Use the internet while making files** were already enabled when installation succeeded. Do not send the user back to toggle them again unless a new, specific settings error proves they are disabled. If PyPI access fails despite enabled settings, report the actual pip/network error; do not loop through repeated installs.
- The optional `sherpa-onnx` package and ~460 MB ASR model are not required for the tested renderer. Do not install or download them unless explicitly requested. Without ASR, the improved pause-aware fallback anchors sentence starts to detected pauses and distributes word cues within each sentence; word-level timing is still approximate, not verified transcription.
- Run engine commands from the skill root: `cd <skill> && python3 -m engine <command> <project_dir>`.

### 5.1 Prepare transcript and audio

- Save the exact final narration as `<P>/script.txt` (one paragraph per line; no stage directions). Save the uploaded audio as `<P>/voice.mp3`, `<P>/voice.wav` or `<P>/voice.m4a`.
- If audio is split into parts, use `python3 -m engine join <P> part1.mp3 part2.mp3 ...` to create `voice.wav`.
- Run `python3 -m engine align <P>` (re-run it whenever `script.txt` or the voice file changes; a stale `timing.json` is the usual cause of sentence-count errors). It reports duration, alignment method and match percentage. Sentences are split on `. ! ?`; an ellipsis followed by a lowercase word ("Wait... what?") stays in one sentence, and V10 keeps quoted dialogue plus its speech tag together ("Wait!" he shouted.). Always check the numbers printed by `engine sentences`.
- If ASR is available, use its word timestamps. If the model is unavailable, use the built-in pause/syllable fallback and clearly state that cue timing is approximate. **Do not ask the user to confirm word-for-word when the exact approved script is already in the conversation and the audio is reasonably aligned.**
- If ASR match is below 70%, inspect the alignment report. Ask for the exact final transcript only if evidence suggests the recording differs from the approved script. If fallback is used, do not pretend it verified the spoken words. A fallback report may show `matched=0%` because no ASR model is present; this alone does not mean the audio is unusable.

### 5.2 Build the storyboard

- Read `references/story-format.md` fully and inspect `examples/marshmallow/story.json` as the schema example.
- Run `python3 -m engine sentences <P>` to get exact sentence indices. Quoted dialogue followed by a speech tag (for example, “Wait!” he shouted.) is kept as one narration sentence by V10's sentence parser; always use the indices the command prints.
- Read `references/storyboard-template.md`. **First create `<P>/storyboard.md` before writing `story.json`.** Make one row per narration sentence: sentence index, exact sentence text, exact place, shot kind, character, visible action phases (start → movement/transformation → result), required props/background details, exact cue word, and things that must NOT appear. Do not skip this step.
- **Map the narration literally before using metaphors.** If the sentence says a student is in a classroom, show a classroom. If it says the character enters a school, show the school exterior or gate. Do not use a cafe storefront, house, office or generic street as a substitute. Metaphors may be used only when the sentence is abstract and the metaphor clearly supports its meaning.
- Write `<P>/story.json` using the documented schema. Include 2–4 original recurring characters, clear silhouettes/colours, and varied shot kinds. Every spoken shot must include a specific `visual_intent` describing the precise setting, action, key objects that must be visible, and unrelated objects/settings that must be excluded.
- Every `wide`, `dialogue`, `closeup` and `walk` shot must have an explicit `set`. Supported sets include `office`, `home`, `bedroom_window`, `street`, `classroom`/`school`, `school_exterior`, `space_station`/`space`, `farm`, `hospital`, `supermarket`, `skyline`, `board`, `table`, `void`, `black` and `map`. `classroom` is a dedicated classroom interior; `school_exterior` is the outside school building/gate. The street's generic storefront now says `STORE`, not `CAFE`. Only use `shop: "CAFE"` when a cafe is actually in the narration.
- If a location changes within the narration, make the change visible at the correct sentence boundary. Do not group sentences from different places into one physical shot. Prefer one shot per sentence; combine up to two only when the location and action genuinely remain continuous. Keep every sentence covered exactly once and in order.
- Use visual metaphors and concrete props for the moral. Use `closeup` reactions after major decisions, `table` for letters/contracts/objects, `versus` for contrasting choices, `map` for journeys, `counter`/`chart` only when supported by real story facts, and `polaroid` for the ending payoff.
- Cue each important movement, reveal, expression change and prop entrance with an exact spoken word or short phrase from that shot using `at`. For characters, use V10 `actions` when a visible movement/transformation is required; for props, use V9 `motion` modes (`launch`, `fly`, `fall`, `slide`, `bounce`, `shake`, `pulse`). Give each action a suitable `duration`. Do not guess cue words or rely on the default 40% cue fallback. Fix every missing-cue warning from `plan`.
- **Short-form pacing:** aim for a new shot every 2–5 s (about 10–25 shots for 60–150 s); the long-form 3–8 s guidance in `references/story-format.md` is too slow here. Do not use `counter`/`chart` unless the story has real numbers. Avoid more than two of the same shot kind in a row.
- For short videos, do not force long-form chapter cards or 3–6 chapters. Use at most one silent title card only if it genuinely helps; the voice is shifted, never cut.
- Maintain character identity, outfit, body scale, location, prop, time-of-day and lighting continuity across adjacent shots in the same scene. Do not change a character's clothes or hair without a story reason.
### 5.3 Plan and contact sheet

- Run `python3 -m engine plan <P>`. It hard-fails on missing/duplicated/out-of-order sentence coverage, a missing `visual_intent`, a missing/unsupported physical `set`, and unambiguous school/classroom/cafe mismatches. Fuzzier home/office/school heuristics print as `WARNING:` lines. Read each warning; if the set really is right (a school bus on a street, an idiom like "brought home the trophy"), add `"location_ok": true` to that shot. Do not use `location_ok` to hide a real mismatch. Negated text in `visual_intent` ("no classroom desks") is ignored by the checker, so exclusions are safe to write.
- Read the plan output shot by shot. Confirm that the printed sentence range, explicit `set` and `VISUAL` note describe the same event. If one sentence says “inside the classroom,” a `street`/`home`/`office` set is not acceptable.
- Run `python3 -m engine stills <P> --fracs .25,.5,.75` for a multi-moment contact sheet. Tiles are labelled with shot number, kind, set, sentence range and timestamp (production metadata only, never part of the video). The first tile is FRAME 0. The tool also prints an audit table (narration against what each shot must show); check every tile against it.
- **Semantic contact-sheet audit (mandatory):** compare every tile with the matching row in `storyboard.md` and the exact narration sentence. Check the background first, then the action, character, prop and timing. Reject any tile that shows the wrong location (for example cafe instead of school), an unrelated building/object, an action that is not being narrated, missing required items, or character/wardrobe inconsistency. Edit `story.json`, re-run `plan`, and regenerate the contact sheet until every tile passes.
- Show the user the contact sheet and a brief shot summary when the environment supports file delivery. Render only after the semantic audit passes.

### 5.4 Render MP4

- Landscape output remains 16:9: 1920×1080 default or 1280×720 with `--res 720`. For Shorts, use `--format portrait` for native 9:16: 1080×1920 default or 720×1280 with `--res 720`. Portrait is a centered 9:16 crop of the legacy 16:9 design canvas (about 608 design-space pixels wide by 1080 high). Use one or two centered characters; keep must-show props and captions inside the narrow central safe region (approximately x=656–1264 in the 1920px design canvas). Some wide graphic shot kinds may require a dedicated portrait composition or should be avoided.
- Check available CPU/RAM. The user's successful test environment had 1 CPU core and about 3.9 GB RAM; one 6-second 720p engine test took about 38 seconds. Use 720p for the first story render in a similar environment. This benchmark is approximate and must not be presented as a guaranteed render time. Do not imply that a free-plan session has unlimited execution time.
- Run `python3 -m engine render <P> --res 720 --format portrait` for a vertical draft, `python3 -m engine render <P> --res 720 --format landscape` for a landscape draft, or omit `--res` for full resolution. Use resumable rendering; monitor progress and errors. Do not run heavy jobs concurrently on a small machine.
- Run `python3 -m engine audio <P>` to create original music and SFX matched to the story, then `python3 -m engine final <P>` to mux the MP4 (it runs the V12 quality check automatically and prints PASS/WARN/FAIL). Alternatively, after alignment and storyboard are ready, `python3 -m engine all <P> --res 720 --format portrait` runs the complete pipeline in vertical format (or use `--format landscape`); use the separate commands when you need to inspect or correct intermediate stages.
- Do not change the established cartoon art direction to fix scene errors. Correct the shot set, objects, character action, pose or timing while preserving the same 2D outline/colour style.

### 5.5 Verify and deliver

- Confirm the MP4 actually exists. `python3 -m engine qa <P>` (already run by `final`) checks resolution, 30 fps, audio stream, A/V length, loudness, black and frozen spans and writes `out/<name>_qa_sheet.jpg`: read every WARN/FAIL and open the sheet. Extract and inspect frames from the hook, every location change, every important prop/action cue, turning point and final payoff.
- Compare those rendered frames to `storyboard.md`, not just to a general impression of animation quality. If the narration says school, the rendered frame must clearly read as a school/classroom. If it fails, correct the `set`/shot details and re-render the affected shots before delivery.
- **Synchronization check:** verify the first visual of every shot appears at its assigned narration sentence, and key actions occur at their exact cue words. If ASR is unavailable, disclose that sentence timing is pause-aware but word-level cue timing is estimated; do not claim phoneme-perfect synchronization. The renderer's puppet mouth motion is driven by the voice amplitude envelope, not full phoneme/viseme recognition.
- Do not say “finished” if any step failed. Report the exact failure and offer the completed assets that do exist (script, storyboard.md, story.json, contact sheets, audio mix, or rendered segments).
- Deliver the MP4 file when available, with its duration, resolution and a short note about the scenes. Ask the user to watch once for timing and continuity.

