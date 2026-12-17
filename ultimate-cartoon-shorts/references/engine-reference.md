# Engine reference (all engine facts live here; SKILL.md holds only the workflow)

Read this before writing `story.json`. Companion files: `story-format.md` (schema), `storyboard-template.md`, `ideas-and-scripts.md`, `production-guide.md` (Stage 5 detail).

## V12 additions (2D only: no 3D renderer, the established look is unchanged)

### Living camera (`cam` keys, all optional, all off by default)
Existing keys stay: `zoom` `[start, end]`, `focus` `[[x,y],[x,y]]`, `rot`. New keys:

| Key | Meaning |
|---|---|
| `path` | `[[x,y],[x,y],...]` curved focus move through 2+ via-points (Catmull-Rom). Replaces `focus`. |
| `drift` | Slow sway in design px (0-40; 6-10 is subtle). Stops a long hold from feeling frozen. |
| `kicks` | `[{"at": "exact word", "amp": 14, "dur": 0.35, "roll": 1.2, "sound": false}]` decaying impact shake with optional roll; `sound: true` adds a thud. |
| `bg_blur` | Soft-focus background, gaussian sigma 0-16 design px. Only the set background is blurred; characters and props stay sharp. Computed once per shot. |
| `bg_focus` | `[k0, k1]` blur mix at shot start/end (0 sharp, 1 soft). Default `[1, 1]` when `bg_blur` is set. |
| `rack_at`, `rack_dur` | Focus pull: the mix moves from `k0` to `k1` around this cue (default 0.5 s) instead of over the whole shot. |

Examples: `"cam": {"drift": 8}` on any long hold; `"cam": {"zoom": [1.0, 1.15], "bg_blur": 6}` for an emotional close-up; `"cam": {"kicks": [{"at": "slammed", "amp": 16, "roll": 1.5, "sound": true}]}` on an impact; `"cam": {"path": [[700,545],[960,480],[1200,545]]}` for a reveal. Cue words must be exact phrases from that shot's narration (`plan` rejects anything else). Use these sparingly: one or two per scene, never everywhere.

### Cue lead-in
Phrase cues now land `cue_lead` seconds BEFORE the spoken word (default 0.067 s = 2 frames) so reactions read as in sync. Set `"cue_lead": 0` at the top of `story.json` for exact word time. Fractions and `"+1.5"` offsets are not shifted.

### Final MP4 quality check
`python3 -m engine qa <project | file.mp4>` (runs automatically after `final`) checks the finished file: video and audio streams, 30 fps, even frame size, audio/video length (WARN over 0.1 s, FAIL over 0.25 s), integrated loudness (target -14 LUFS: PASS within 2, FAIL beyond 6), true peak (WARN above -1 dBFS), black frames inside the video (WARN, FAIL over 0.5 s) and frozen spans of 0.4 s or more (a short hold on the final payoff is normal; FAIL if over 25% of the video is frozen). It writes `out/<name>_qa.json` and `out/<name>_qa_sheet.jpg` (a contact sheet of the whole video). Exit code 1 on FAIL. It cannot judge story, humour, lip-sync feel or scene accuracy: always look at the sheet.

### Status of V12
Verified offline: camera maths (path passes through its points, drift bounded, kicks decay to zero), validation, background blur on pixel arrays, cue lead, and the QA module on real ffmpeg-made videos. **Update (V12.1): the camera, blur and actions have since been rendered with real Skia on the V12 demo; see `V12.1_TEST_REPORT.md`.** Originally not verified: The soft-background crossfade (`Paint.setAlphaf` + `drawImage`) and the camera offsets have never been rendered; the soft background falls back to the sharp one with a printed warning if Skia rejects the call.

---

## Engine status and capability facts (V11.1 baseline, still true unless V12 sections below say otherwise)

**V11.1 maintenance patch:** adds an explicit `requirements.txt`, a dependency check before render-related CLI commands, actionable missing-Skia instructions, and a portrait payoff-flash bounds fix. See `history/V11.1_CHANGELOG.md` for the exact scope.

**V10 adds cue-driven character actions** (run, walk, tremble, jump, fade/materialize and merge), a dedicated bedroom-window set, quote-attribution sentence parsing, and action-aware planning/audio cues. It carries forward V9's props, environments, object checks, captions and portrait output. The original V8 character art direction and workflow are preserved.

- **Tested end to end (Version 8 audit, 2026-11-30):** with Python 3.12, NumPy 2.5, SciPy 1.18, `skia-python` 144, `soundfile` 0.14 and FFmpeg 6.1, a three-shot classroom/school-gate story with a synthetic voice went through `align → plan → stills → render → audio → final` and produced a 1280×720, 30 fps H.264 MP4 with stereo 48 kHz AAC audio. That used synthetic audio, not a real narrator, so real-speech alignment and a full-length story are untested. Never describe a test as a finished production.
- **V11/V11.1 verification status (read before claiming anything works):** V11 fixes the bugs found when auditing V10; V11.1 adds dependency checks and fixes the portrait payoff flash (see `history/V11.1_CHANGELOG.md`). V11's prior verification and V11.1's patch checks were OFFLINE only: `scripts/selftest.py` and `scripts/selftest_v11.py` ran the engine's validation, cue matching, cache keys, camera maths and output naming, with a stubbed renderer because `skia-python` was unavailable. **Update (V12.1): the V12 demo has now been rendered with real Skia (portrait 720p) and inspected; landscape 1080p and real speech are still untested. Earlier text, written before that:** nothing from V9, V10, V11 or V11.1 had been visually verified with a real render: the extra sets, props, character actions, captions, portrait mode and the V11 portrait camera correction are all untested against real pixels. Only the V8 pipeline above has produced a real MP4. After the first real render, inspect contact sheets and the MP4 (early/middle/late frames, portrait crop, lip-sync, audio) and report what you actually saw.
- **Check imports before rendering:** run `python3 scripts/check_dependencies.py` and `ffmpeg -version`. The check confirms that `skia-python` (imported as `skia`), NumPy, SciPy, SoundFile and FFmpeg are available. If it fails, run `bash scripts/setup.sh` once from the project folder; it installs missing Python packages listed in `requirements.txt` when PyPI access is available. If it fails, report the actual pip/network error; do not loop through reinstalls or repeatedly tell the user to toggle settings.
- **Speed:** on a 1 CPU / ~4 GB machine, about 11 s of 720p video rendered in about 60 s (roughly 5–6× real time). Treat this as a rough guide. Use `--res 720` for the first render and never run heavy renders in parallel on a small machine.
- **Format:** landscape remains 16:9 (1920×1080 default; `--res 720` gives 1280×720). V9 also supports `--format portrait` for native 9:16 output (1080×1920 default; `--res 720` gives 720×1280). Portrait uses a centered 9:16 crop of the existing 16:9 design canvas (about 608 design-space pixels wide by 1080 high), not fully re-laid-out 9:16 backgrounds. Stage characters and critical objects in the central safe area; wide graphics may need special composition.
- **Durations** are voiceover target ranges, not engine presets; the engine follows the uploaded audio. At about 150 spoken words per minute: 30–60 s ≈ 75–150 words, 60–90 s ≈ 150–225, 90–120 s ≈ 225–300, 120–150 s ≈ 300–375.
- **ASR is optional.** Setup installs only the four core packages. Without the ~460 MB ASR model the engine uses a pause/syllable fallback: sentence starts are anchored to detected pauses, but word-level cue timing is **approximate**. Say so when the fallback is used. (`RM_INSTALL_ASR=1` installs the optional model; if ASR fails at run time the engine now falls back automatically.)
- **Code execution is required** to render. If the session cannot run shell/Python or deliver files, say exactly which step is blocked and deliver the script, `storyboard.md` and `story.json` instead. Never claim an MP4 exists until it has been rendered and verified with `ffprobe`.
- Carried-over fixes: the location validator no longer rejects valid stories, ellipses inside a sentence do not split narration lines, and ASR failures fall back without crashing `align`.

## V11 behaviour you must know

- **Sentence parsing:** `sentences` keeps a closing quote with its sentence, keeps a quote and its speech tag together (also for multi-sentence quotes: `"Wait. Stop!" he shouted.`), treats "no." as a normal sentence end (only `No.` before a digit, as in "No. 5 bus", is an abbreviation) and merges `Jr.`/`U.S.`-style abbreviations only when the next word is lowercase. A short capitalised phrase like `Mia said nothing.` right after a quote is read as a speech tag. Always check the numbered `sentences` output against your storyboard.
- **`materialize` / `fade`** start from the character's current opacity. `materialize` on a fully visible character is a planning error: use `start_hidden: true` to appear from nothing, or give the character a lower `alpha`, or set `from_alpha`.
- **Caches are keyed on everything that changes pixels:** shot spec, timing, `cast`, the story `ambient` setting, word timings and the lip-sync track. Editing the cast re-renders all shots (deliberately conservative). `work/mouth.json` is rebuilt automatically when the voice file or timeline changes. Segments live in `work/segs_v12_2*` (V12.2 cache namespace; older `segs_v12*` folders are ignored and can be deleted). When in doubt, delete `<P>/work/`.
- **Portrait staging:** portrait shows only design x≈656–1264 and explicit `x` values are NOT re-staged. `plan` now warns when a character's `x` or action destination is cut off (camera pans are taken into account). Put characters at x≈730–1190. The `bedroom_window` set draws its window and school at x≈1178–1702, so for portrait add a per-shot `"portrait": {"cam": {"zoom": [1.0, 1.0], "focus": [[1330, 540], [1330, 540]]}, "chars": [...]}` override (ignored in landscape; see `examples/v10-clone-action-demo` shot 4).
- **Footstep/tick sounds** last as long as the action's `duration`; runs step faster than walks.
- **Final file names** come from the rendered video: `title.mp4` (1080p landscape), `title_720p.mp4`, `title_portrait.mp4`, `title_portrait_720p.mp4`, so portrait and landscape never overwrite each other.


## V9–V10 asset and motion system

New physical locations: `space_station` (aliases `space`, `orbital_station`), `farm` (`barn`), `hospital` (`clinic`) and `supermarket` (`grocery_store`). They are hand-drawn layered 2D environments with perspective cues in the original ink/flat-colour look; never describe them as true 3D scenes.

New props: `rocket`, `spaceship`, `chicken`, `water_bottle`, `backpack`, `school_bus`, and `hospital_bed`. Common aliases include `rocketship`, `ufo`, `water`, `bag`, `schoolbus` and `bed`. The renderer rejects unknown prop names. Do not replace an unavailable required prop with a similar object. Add a matching vector-style drawing to `engine/props.py` and register it in `ICONS` if a story needs an object not yet supported.

Moving props use `motion`: `launch`, `fly`, `fall`, `slide`, `bounce`, `shake` or `pulse`. All movement starts at the cue word/fraction/second in `at`. `duration` controls interpolation time; `to: {"x": ..., "y": ...}` sets a destination for `fly`/`slide`; `distance` controls launch/fall travel; `spin` adds rotation. Example: `{"icon":"rocket","x":960,"y":800,"s":0.8,"at":"launches","motion":"launch","duration":2.0,"distance":630}`. V9 also adds a whoosh/boom/thud for supported movement types.

### V10 character action tracks

V10 adds a separate `actions` list to a character inside `chars` (or on a `closeup` shot with `who`). Unlike a pose beat, an action changes the character's position, opacity, scale or movement over time. Every action must have an exact `at` cue from the shot's own narration and a positive `duration`.

Supported actions:
- `run`: full-body running leg cycle plus travel to `to_x` (optional `to_y`).
- `walk_to`: walking leg cycle and travel to `to_x`/`to_y`.
- `move_to`: general walking-style travel to `to_x`/`to_y`.
- `step_back`: walk-style retreat to `to_x`/`to_y`.
- `jump`: a vertical jump arc; set `height`.
- `tremble`: visible jitter/tilt; tune `amount`, `amount_y`, `angle` and `rate`.
- `fade`: gradually change opacity; defaults to `to_alpha: 0.15`.
- `materialize`: gradually restore opacity; supports `from_alpha`, `to_alpha`, optional `from_scale`/`to_scale` and `start_hidden: true`.
- `merge_into`: move toward another cast member and fade; specify `target` as that character's cast ID and optionally `to_scale`.

Example:
```json
{"id":"noah","x":-280,"emotion":"worried","pose":"stressed",
 "actions":[{"type":"run","at":"ran","duration":2.2,"to_x":940}]}
```

A character can begin with `"alpha": 0.22` for an already translucent state. For a clone appearing from nothing, use `"alpha": 0` plus a `materialize` action with `start_hidden: true`. For a fading clone use `fade`; to restore it use `materialize`; to merge it into another character use `merge_into`. Supported actor actions generate basic matching step/whoosh/ding/tick sound cues. Planning rejects unknown action types, missing cue words, invalid durations, invalid alpha values and merge targets that are not in the cast.

The action system is a deterministic 2D puppet animation system, not a full skeletal rig or 3D character animator. Run/walk use the bundled leg cycle; arms and facial acting still use the existing pose/emotion system. Compose a clear start, moving phase and end result in the storyboard, and inspect the contact sheet at multiple fractions so an action is visibly happening rather than only being named by a caption.

For every spoken shot, extract concrete objects named by the narration. Put those that must be visible in `required_props`, and draw them through `props` or `icons`. `strict_object_match` defaults to true and rejects a shot mentioning a rocket, spaceship, chicken, water bottle, backpack, school bus or hospital bed unless its exact matching asset is drawn. Set `object_match_overrides` only when the word is clearly figurative and should not be depicted literally. The contact-sheet audit remains mandatory; automated checks do not understand every noun or metaphor.

V12.2 removed narration captions entirely (see the V12.2 section at the end).



## V12.1 additions
- Set `bedroom` (bed, lamp, poster, desk, window). `bedroom_window` is still the home set with a school visible through the window.
- Moods: mystery, upbeat, dramatic, calm, tense, playful, bittersweet, uplifting. Aliases: funny, sad, emotional, happy, hopeful, suspenseful and more. Unknown names print a warning.
- `story.json` key `allow_short_shots` (default false): without it, `render`/`all` stop if a spoken shot is shorter than 0.3 s.
- `tag` text now shrinks to fit the portrait width; the payoff card no longer has narration text.
- `timing.json` carries a `source` fingerprint; `all` re-aligns automatically, `plan`/`render` stop if script or voice changed, `final` refuses a video older than `story.json`/`timing.json`.

## V12.2 additions

- **Audio level policy** (`engine/mixlevels.py`, used by `engine/audio.py`): the voice is never modified (its samples are copied at gain 1.0). Music is held at -6 dB (50 %) of the voice's gated RMS, measured from the samples over steady music sections. SFX are held at -6 dB or lower, and their peak is capped at 70 % of the voice peak. There is no speech-driven ducking; only intentional `music_cues` change the music envelope. The final mix gets one linear gain to about -14 LUFS plus a peak limiter. `audio` prints the measured levels and writes `work/audio_levels.json`; `qa` reads that file and checks music, SFX and peak levels against the voice.
- **Narration captions removed.** No narration text is drawn in the picture. Removed: `captions`, `polaroid.caption`, the caption drawing function and its cache keys. Stories still using them fail with a message. A counter's `caption` became `sublabel`.
- **Cache and engine version** `v12-2.0`: segments live in `work/segs_v12_2*`. `final` refuses a `work/video.mp4` that was not rendered by this version (`work/video.version`). Old cached segment folders are ignored and reported.
- **Ambient motion** (`engine/ambient.py` maths, `engine/fx.py` drawing): clouds, harbour shimmer, dust motes, smoke, landing dust and jump squash. Deterministic, bounded, and off unless the story or shot opts in. Close-ups stay calm.
- **Prop motion** `sway` and `float`.
- **Sound effects by name** with storyboard aliases (`engine/audio.py`; `crash` and `shimmer` are new). Unknown names are rejected.
- **Music cues** (`music_cues`): intentional music stops and resumes at exact words.
- **Workflow checks** (`engine/workflow.py`): removed-key errors; ambient, sfx and music_cues validation; on-screen text that repeats the narration; a hook check for shot 0; cast pose/emotion and look-alike checks; a storyboard linter for the production-plan fields; payoff-timing and sound-plan helpers; the audit table printed by `stills`.
- **Opening frame:** `stills` renders FRAME 0 as its first tile and warns if it is blank. `qa` decodes the first frame of the finished MP4 and reports `opening frame` PASS/WARN/FAIL.
- **Character test sheet:** `python3 -m engine characters <P>` (`engine/charsheet.py`).
- **Skia-free modules:** `engine/mixlevels.py`, `engine/ambient.py`, `engine/workflow.py` and the timing/voice lookups import without skia-python, so the level and workflow tests run anywhere.

**Verification status of V12.2 (read before claiming anything works):** in the development sandbox skia-python and soundfile could not be installed (no package index access), so NO real frame has been rendered and NO MP4 has been produced for V12.2. The offline suites pass (`scripts/selftest_v12_2.py`, plus the V11, V12 and V12.1 suites with their Skia steps marked NOT RUN). The audio level lock was measured on synthetic samples. Not yet verified: real pixels of ambient motion, the character sheet drawing, the opening frame, the 9:16 render, and real speech levels. Run `scripts/smoke_render.py` where skia-python is installed before claiming any of these.

**Not yet wired into `plan`:** the final-payoff timing check and the sound-plan density check exist as helpers in `engine/workflow.py` but `plan` does not call them yet. The storyboard linter is also a helper, not a gate.
