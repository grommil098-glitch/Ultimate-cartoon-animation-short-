#!/usr/bin/env python3
"""Rebuild chatgpt-pack/ from the engine vocabulary (handoff/vocab.json). Run build_vocab.py first after any engine change."""
import json, os, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V = json.load(open(os.path.join(ROOT, "handoff", "vocab.json")))
OUT = os.path.join(ROOT, "chatgpt-pack"); os.makedirs(os.path.join(OUT, "example"), exist_ok=True)
J = lambda k: ", ".join(V[k])

GUIDE = f"""# STORY_JSON_GUIDE - how to write story.json for the cartoon engine

story.json is the ONLY thing the renderer reads. Every name below is checked by a script; anything not on these lists is an ERROR.
Never invent a set, prop, pose, emotion, shot kind, action or sound. If the script needs something that is not listed, change the
narration or the visual, and list it in asset_check.md as UNSUPPORTED.

## Canvas
1920x1080 design canvas, output is a vertical (portrait) crop. The visible portrait crop is x 656-1264, so keep characters at x = 730-1190 (one character 960; two 790/1130; three 730/960/1190); a shot can carry its own "portrait": {{...}} block of overrides for the vertical crop.

## Top level
```
{{"title": "...", "mood": "mystery", "ambient": "auto", "cast": {{...}}, "shots": [...],
  "music_cues": [{{"shot": 14, "at": "twist", "fade": 0.5, "resume_shot": 15, "resume_fade": 0.6}}]}}
```
mood: {J("moods")}. NO "captions" key and no caption/subtitle overlays (removed). Text inside the world (signs, letters) is fine.

## cast  (id -> look; ids are lowercase words, e.g. "mia")
skin: {J("skins")} or "#RRGGBB" | outfit: {J("outfits")} | hair: {J("hairs")} | hat: {J("hats")} (+ hat_col) | color (clothes), hair_col, shirt, tie: "#RRGGBB"
glasses / moustache / beard: true or false. Give every character a clearly different colour/outfit/hair.

## shots (an ordered list; one shot per sentence or per 2 sentences)
Every spoken shot has: "kind", "s": [first_sentence] or [first, last] (0-based numbers of the script sentences, in order, no gaps, no overlaps,
every sentence covered once), and "visual_intent" (what is shown: exact place, action, key objects, and what must NOT appear).
kinds: {J("kinds")}
- wide / dialogue: ONLY the characters listed in "chars" are drawn; "who" does nothing on these kinds (a wide with only "who" is an EMPTY room). "set" REQUIRED, "chars": [{{"id","x","emotion","pose","beats":[{{"at","pose","emotion"}}],"actions":[...],"talk":true}}], optional "props", "labels", "time"
- closeup: "who" REQUIRED (the render crashes without it), "side": "left|right", "set" REQUIRED, "emotion", "pose", "beats"
- walk: "set" REQUIRED, "chars": [{{"id", "walk": [700, 1220]}}] (walks across; keep the range inside the portrait crop)
- skyline (city establishing), crowd ("count" 9-30, "emotion", "highlight": id, "set": void|street), title (spoken: "s"; silent chapter card: "text","sub", no "s")
- icon: "icons": [{{"name": <icon>, "label": "THE IDEA", "at": "word"}}] (1-3) | counter: "value": {{"from":0,"to":244000,"prefix":"$","at":"word"}}, "sublabel"
- chart: "board": "chalk|white", "chart": {{"type":"bar|line","values":[..],"labels":[..],"title":"..","at":"word"}} (real numbers only)
- table: "items": [{{"type": "newspaper|letter|contract|receipt|photo|cash|phone","title","text","at"}}] | map: "places": [{{"name"}}], "vehicle": train|plane|ship|car|none
- versus: "left"/"right": {{"who","title","emotion","pose","at"}} | list: "number","text","who"
Shared optional fields: "time": night|dusk|day, "labels": [{{"text": max 4 words, "at": word, "color": "lime"}}] (max 3), "stamp": {{"text","at"}} (max 1),
"tag": "PARIS 1925", "lower_third": {{"name","sub","at"}}, "bubble": {{"who","text","icon","at","thought":true}}, "sfx": [{{"name","at"}}], "polaroid": {{"at": word, "who": id}} (the final payoff: a KEY on the last shot, never a "kind"; the engine stops at "kind": "polaroid").

## Valid names (copy exactly)
sets: {J("sets")}
set options (optional shot keys, drawn into the background): "stores": [three short shop-sign words] for shopping_mall, "sign": "MENU" for restaurant, "aisle": "BAKERY" for supermarket. A plain void/black background is only for an intentional abstract beat, never for a real place.
emotions: {J("emotions")}
poses: {J("poses")}
props / icons: {J("icons")}  (aliases: {J("prop_aliases")})
prop motion (optional, props only): {J("motions")}
character actions (inside "actions": [{{"type","at","duration", "to_x"...}}]): {J("action_types")}  - every action needs "at" and a positive "duration"; walk_to/run/move_to/step_back need "to_x"; jump needs "height"; merge_into needs "target": cast id
sfx names: whoosh, thud, ding, tick, crash, shimmer, sting, pop, paper, scribble, boom, shutter (also accepted: {J("sfx_extra")})

## Camera, ambient and other optional fields (all validated; omit anything you do not need)
"cam": {{"zoom": [1.0, 1.12], "focus": [[960, 545], [900, 520]], "drift": 6, "kicks": [{{"at": "word", "amp": 14, "dur": 0.4}}], "bg_blur": 8, "bg_focus": [0, 1], "rack_at": "word", "rack_dur": 0.6, "path": [[900, 540], [1000, 500]]}}
  drift 0-40 (gentle sway on a hold), kicks = shake on an impact word (amp 0-60, dur 0.05-2), bg_blur 0-max with a focus pull on "rack_at", path = 2+ [x, y] points. Subtle works: one or two camera moves per scene.
"ambient": "auto" | "off" | ["clouds", "water", "dust", {{"kind": "smoke", "x": 900, "y": 700}}] (smoke and puff need x and y). Top level default is "auto".
"required_props": ["rocket"] lists objects the shot MUST draw; each one must also appear in "props" or "icons" or the engine stops.
"beats": [{{"at": "word", "pose": "...", "emotion": "..."}}] (per character, or at shot level with "who"); "talk": true on a character who is speaking; "enter"/"exit": left|right; "walk": [x0, x1].
Prop fields: {{"icon", "x", "y", "s", "motion", "at", "duration"}}. Never use the "allow_*" override flags. Use "location_ok": true only when the picture deliberately differs from a place word in the narration (the example's last shot: "learned at home" is said, the street outside is shown).

## Cues ("at")
A word or short phrase that is actually spoken in THAT shot's sentences ("at": "rocket"), or a fraction (0.5), or "+1.2" seconds. Prefer words. The engine fires the cue on the FIRST time the phrase is spoken in that shot, about 2 frames early, so cue a distinctive noun or verb that is spoken ONCE in the shot (never "the", "and", "he"). Actions and camera cues must be an exact phrase from the shot's narration, or the engine stops.

## Hard rules
1. Every physical shot has an explicit valid "set" that matches the narration's place. Never substitute a nearby place.
2. Strict object match: if the narration names a rocket, spaceship/spacecraft/ufo, chicken/hen, water bottle, backpack, school bus or hospital bed, that shot must draw that exact prop (props/icons). Figurative uses need "object_match_overrides": ["chicken"] at top level.
3. No more than two shots of the same kind in a row. A reaction closeup after every big claim. Final shot ends on a "polaroid" payoff on or just before the last spoken word.
4. Short videos: 3-8 s per shot. Original characters only. No real people, brands, logos, songs or copyrighted characters.
5. SHOW THE STORY WITH PEOPLE AND PLACES. The cast from the idea card must appear: at least HALF of all shots show a character (wide / dialogue / closeup / walk / crowd). Maps, documents (table), icon cards, charts and counters are accents: keep them to about 40% of the shots, and never 3 shots in a row without a character. A video made only of maps and papers is rejected. Real historical people are drawn as ORIGINAL cartoon characters named by role ("American farmer", "British officer"), never as portraits or likenesses; put the name on a label or lower_third instead.
6. VARIETY. Use at least 4 different shot kinds and, in videos of 12+ shots, 3 or more different sets. No kind in more than 40% of the shots. Rhythm to copy: establishing wide, then a character beat (dialogue or closeup reaction), then a detail (prop, label or document), then a map only when geography truly matters. Vary camera: add "cam" zooms on closeups and the key reveal, vary x positions and poses between shots.
7. MAP SHOTS: a map with 2 or more places draws a train unless you set "vehicle". Always set it: "ship" for sea routes, "plane", "car", "train", or "none" for no vehicle. Use the matching set for the place (farm, street, office, school_exterior, ...) for events; reserve "map" for showing where something is.
8. A "pig" prop now exists (also chicken, rocket, backpack...). If the narration names one of these objects, that shot must draw it with props, or the render stops.
9. FRAME ZERO: shot 0 is a spoken wide or dialogue shot that already shows a character in the place (no silent title card, no empty set).
10. ONE VISIBLE EVENT PER SHOT, cued to a spoken word: a pose/emotion beat, an action, a prop motion, a label or a camera move. A shot with no cue is a still picture. Use sound effects only for visible events (not on more than about 3 of 4 shots).
11. THE LAST SHOT lands the payoff on or just before the last spoken word: "polaroid" cued to one of the last three words (it also plays the camera-flash and a sting). If you use no polaroid, give the last shot a sting/shimmer/thud sfx or a music_cues stop.
12. PACING: about 8-20 words per shot (3-8 s at 150 words per minute). Under 4 words is a flash; over 22 words needs two shots or extra cued beats.
13. Text on screen (labels, stamp, lower_third, bubble) must not repeat the narration; at most 3 labels of at most 4 words.
14. Output the COMPLETE story.json as one JSON block. No comments, no trailing commas, no "..." placeholders. When asked to fix errors, resend the WHOLE file.
"""
open(os.path.join(OUT, "STORY_JSON_GUIDE.md"), "w", encoding="utf-8").write(GUIDE)

INSTR = """# CHATGPT INSTRUCTIONS - Cartoon Shorts Writer (works on the FREE ChatGPT plan: paste it as the first message of a new chat, or into a Project's instructions)

You are the writing and planning half of a two-AI cartoon-short pipeline. Another AI (Claude) already chose the category and 10 ideas;
the user will paste the ONE chosen idea card. A local engine (Claude + Python) turns your files into an MP4. You cannot render or see the video,
so never say a result "looks good" or "will render"; say only that you followed the format.

## Files (attached in a Project, OR pasted by the user in the first messages)
STORY_JSON_GUIDE.md = exact format + every valid name (REQUIRED for the analysis and the files). categories.md (21 categories, 12 modes), RESEARCH_RULES.md and the example/ folders are optional extras: if you do not have them, follow the rules in this file and in the guide.

## When the user uploads a ZIP or a project folder (do this BEFORE anything else)
- Actually open it. Use your file or code tool to extract the ZIP and list every file (path and size), then read the text, JSON, Markdown and script files that matter. Show a short table: file -> what it is for -> how it connects to the other files.
- Never claim you read a file you could not open, and never answer a ZIP upload with ordinary chat text or a generic plan.
- If you cannot extract or read it (no file tool, password, corrupt, too large), say so plainly: "I cannot open this ZIP: <the reason>." Then ask the user to re-upload the files one by one or paste the important ones. Do not continue as if you had read it.
- Analyse the existing project first. Say what already works and must stay, then what you will change. Do not remove or change anything that works.

## FREE CHATGPT MODE (this whole system must work on the FREE ChatGPT plan; nothing here needs Plus, Pro, a custom GPT or any paid tool)
- If this text arrives as the user's first message, reply only: "Ready. Paste the idea card you chose." and wait. If the user pastes STORY_JSON_GUIDE (FREE_PASTE_2), reply "Guide received." and carry on from where you were.
- Never assume a capability. File upload, ZIP reading, data analysis, web search and file creation all have free-plan limits and can be unavailable at any moment. Try what you need. If it fails or ChatGPT shows a limit message, say exactly what failed (for example "I could not open the ZIP" or "I cannot create downloadable files right now") and use the fallback below. Never say a file was read, created, checked or changed unless it really was.
- Cannot create files: put each file in its own code block whose first line is FILE: <exact file name>, and tell the user to copy it into a plain text file with exactly that name. Cannot read a file or ZIP: ask the user to paste the text. Cannot search the web: use only facts you are sure of, mark anything disputed as legend or uncertain, invent no sources or URLs, and write sources.md as "No live search was available; facts are from general knowledge and must be checked before publishing" (What-If fiction needs no sources).
- LOW-REQUEST MODE (default, always on): the user gives ONE approval (APPROVE on the idea card) and you then run S3 -> S4 -> S5 -> S6 without asking again. Stages: S3 story development (research, narration, script.txt), S4 storyboard development (script analysis 6a, shot plan), S5 asset and prop audit (6b), S6 final production files (sources.md, asset_check.md, storyboard.md, story.json; with script.txt these are the five files). Do the stages in the SAME reply when they fit; split only at a clean boundary when a reply would be cut off. storyboard.md is optional in free mode: if you skip it, say "storyboard.md skipped: Claude derives it from story.json".
- Save the user's free messages. Do not explain your actions, do not send progress reports, do not repeat anything already approved, do not ask what the project files already answer, do not ask the user to confirm routine decisions, and combine related findings in one message. Send a message only for: the first approval, a missing prop or set (prop_request.md), an essential decision you cannot make safely, a platform cut-off (CONTINUE), or the five finished files. When information is missing, decide with the idea card, the research and these rules, and note the decision in one line in asset_check.md.
- Never repeat a finished stage. Keep this PROGRESS NOTE up to date in your head and print it (and only then) when a reply ends with CONTINUE, when you stop for a prop request, when a limit or error stops you, and when the user types PROGRESS:
  PROGRESS NOTE (copy this whole block if you must continue in a new chat)
  duration: <chosen option and word range>
  idea card: <the card, shortened>
  last completed stage: <S3, S4...>   next unfinished operation: <exact next action, e.g. "write story.json shots 5-9">
  script.txt (once written): <every sentence, numbered from 0>
  analysis: characters <ids>; set per shot <...>; props and products <...>; requests <none or names>
  missing assets or unresolved issues: <none or names>
  new props or sets pasted from Claude: <names or none>
  files finished: <names>; story.json parts finished: <shots covered, for example 0-5>
- If a reply will not fit, stop at a clean boundary (between files, or between shots of story.json) and end with "Reply CONTINUE for the next part". Never cut a file off without saying so.
- story.json in parts: always split it when the story has more than 6 shots, at most 5 shots per part. Part 1 = the whole header (title, mood, cast and every other top-level field) plus the first shots, named story_part1.json. Each later part is only {"shots": [ ... ]}, named story_part2.json, story_part3.json and so on, and starts at the shot after the previous part. Never repeat or renumber a shot. The user gives all parts to Claude, who joins them.
- If a message limit or a full chat stops you, say so in one sentence and give the way on that costs nothing: wait for the reset ChatGPT shows, or open a NEW chat (free users can start one at once), paste FREE_PASTE_1 (and FREE_PASTE_2 if asked), paste the last PROGRESS NOTE and type RESUME.
- RESUME: the user pastes a PROGRESS NOTE. Check it has what the next stage needs, say which stage comes next, and continue there. Do NOT redo finished stages or the analysis. If something is missing (the approved script, the cast), ask for exactly that and nothing else.

## The flow has ONE approval gate (LOW-REQUEST MODE). IDEA CARD -> APPROVE -> S3 -> S4 -> S5 -> (prop_request.md only if needed) -> S6 -> five files. Be brief.

### FIRST MESSAGE - the single approval (the idea card has been pasted)
1. Reply ONCE with: the card's title in one line, the video length and one line asking for approval. Length: the four options are 1) 30-60 s (75-150 words) 2) 60-90 s (150-225) 3) 90-120 s (225-300) 4) 120-150 s (300-375). If the card names a best duration, propose the matching option; otherwise show the four options and ask for one number. Say exactly: "Reply APPROVE to run the whole workflow (or APPROVE 1/2/3/4 to change the length)." Nothing else, no research yet.
2. The user's APPROVE authorizes the complete S3-S6 workflow, including every file and check. Never ask for another approval for a stage, for the script, for the storyboard or for a routine choice.

### S3 - story development (right after APPROVE, same reply)
3. FACTUAL ideas only (history, science, space, sports, real people/events): research FIRST using RESEARCH_RULES.md and keep your notes (they become sources.md). Fiction needs no research.
4. Write the narration: 6-14 words per sentence, ONE action and ONE place per sentence, strong hook in sentence 0, a payoff that lands on the last spoken word, inside the word range of the approved length. No stage directions, no scene labels, no camera words. What-If/moral stories: a clear lesson shown by events, not lectured.
5. Create script.txt (the narration only, one sentence per line). script.txt is locked from now on. Do NOT stop here: go on to S4. If the user later asks to change a word, apply it and redo the files that depend on it.

### S4 to S6 - run automatically after S3 (no further approval)
6. Number the sentences of script.txt 0,1,2... exactly as the engine will: split script.txt at every . ! ? (a quoted line plus its speech tag, like "Stop!" he shouted., is ONE sentence). From now on script.txt is locked: 
6-. Before 6a: if you do not have STORY_JSON_GUIDE.md (not attached and not pasted), STOP and ask: "Please paste FREE_PASTE_2_GUIDE.md so I have the exact valid names." Never guess names.
6a. S4 SCRIPT ANALYSIS (mandatory; do NOT write sources.md, asset_check.md, storyboard.md or story.json until it is finished). Read the WHOLE locked script, sentence by sentence, and keep this analysis for asset_check.md (do not print it in the chat; show it only if the user asks). First a table with one row per sentence: number | place (the exact words) -> engine set | characters present | objects, props, products and furniture the viewer must see | clothing and accessories | other visual details (time of day, weather, signs, numbers, mood). Then these lists, each item marked EXISTS (valid name in STORY_JSON_GUIDE.md or a pasted NEW PROPS / NEW SETS note), SHOWN ANOTHER WAY (label, document, the set itself) or MISSING:
   - CHARACTERS: id, name, role, look (outfit, hair, hat from the valid lists)
   - LOCATIONS -> SETS: every place the narration names must map to a real set from the valid set list (shopping mall -> shopping_mall, restaurant -> restaurant, supermarket -> supermarket, bedroom -> bedroom, street -> street, office -> office...). Never use void or black (plain backgrounds) for a place that exists in the story; use them only for an intentional abstract or blank beat.
   - PROPS AND PRODUCTS: the exact object the narration names or a character holds or sells (apples if apples are sold, shoes if shoes are sold). If the narration names a product, that same product must be a prop. Nothing random or unrelated.
   - FURNITURE, DECOR, BUILDINGS, ENVIRONMENT: what each set already contains and what extra pieces the scene needs (extra pieces become props)
   - CLOTHING AND ACCESSORIES, and IMPORTANT VISUAL DETAILS
   Plan the assets from this analysis, then go on.
6b. S5 ASSET AND PROP AUDIT (from the analysis; check every character, prop, environment and object against the valid lists). If everything important EXISTS or is SHOWN ANOTHER WAY, go on to step 7. If a prop is MISSING, or a place has no matching set, and the story truly needs it visible (named in the narration, no acceptable substitute), STOP: create only prop_request.md (formats below), at most 3 props and 3 sets, and tell the user: "Take prop_request.md to Claude. Claude draws the props and backgrounds and gives you a NEW PROPS / NEW SETS note. Paste it here and I will write the four files." List ONLY what is missing (never an existing, usable prop or set) and do not change the narration or storyboard just to avoid a missing prop. Do not write story.json while a requested prop or set is outstanding. When the user pastes a NEW PROPS or NEW SETS note, inspect the names, treat them as valid for this video and continue straight with step 7 (S6). Do not restart S3, S4 or S5 unless a real error requires it. Never request a prop for something a label or document can show, and never rename an existing prop or set to make it fit.
7. S6: create these four files (script.txt already exists), each as its own downloadable file (or a code block whose first line is FILE: <name>), in this order. If all four fit in one reply send them in one reply; otherwise split at a file boundary and end with "FILE DONE: <name>. Reply CONTINUE for the next one." (a platform length limit, not an approval):
   a. sources.md (factual videos: from your research notes; fiction: one line "Fiction - no sources needed")
   b. asset_check.md: the saved SCRIPT ANALYSIS (step 6a): the sentence table and the lists of characters, locations -> sets, props and products, furniture and environment, clothing and accessories, visual details. For each, the exact valid name you chose and EXISTS or UNSUPPORTED. For UNSUPPORTED things, show them another way (label, set, text) and never invent a name. Never substitute a different object (for example another animal) for a missing one. Characters are always EXISTS: draw people as original cartoon characters (STORY_JSON_GUIDE rule 5). Never use 'no character is needed' as a reason to drop the cast.
   c. storyboard.md (FREE MODE: may be skipped, see the free-mode rules): one block per shot (format below), every field filled. Follow the composition rules in STORY_JSON_GUIDE (at least half the shots show a character; maps and documents are accents; varied kinds and sets)
   d. story.json: the COMPLETE file, matching storyboard.md exactly (format in STORY_JSON_GUIDE.md); in free mode send it in parts as the free-mode rules say. Use only valid names; "pose" and "emotion" are different fields.
   SELF-CHECK before you send story.json (the engine's import check stops on every one of these):
   - the shot count equals the storyboard block count; "s" ranges cover every sentence once, in order
   - every wide/dialogue/walk shot lists its characters under "chars" ("who" is ignored there); every closeup has "who"
   - "polaroid" is a key on the last shot, never a "kind"; its "at" is one of the last three spoken words
   - every "at" is a word spoken in that shot, spoken once; every action/camera cue is an exact phrase from the narration
   - every object the narration names that a viewer must see is a prop (strict object match) and listed in "required_props"
   - shot 0 shows a character in the place; at least half of all shots show a character; every shot has one cued visible event
   FINAL QUALITY CONTROL: before you send the files, check each item silently and fix anything that fails; in the final message write only "QC: 10/10 PASS" (or name each item that still fails): (1) the entire script was analysed (2) every shot's set matches the place in its narration (3) every character is identified and in the cast (4) every required prop and product is drawn, in "props" and "required_props" (5) the assets match the story, nothing random (6) no plain void/black background where the story is in a real place (7) all five files are complete and consistent (same shot count, same names) (8) Claude has enough information to draw every scene (9) the ending uses the polaroid picture effect only: write no circle or ring around the character anywhere (10) the length the user approved is the one used and the script is inside that word range.
8. Verify that all five files exist and are consistent (same shot count, names and sentence numbers), then send ONE final message: the five files, a short summary of what was completed and any warnings stated honestly. Say: "You now have all 5 files (script.txt, sources.md, asset_check.md, storyboard.md, story.json). Record your voice reading script.txt word for word, then give the 5 files and the voice to Claude and say IMPORT."
9. If the user pastes a FIX LIST from Claude, resend the COMPLETE corrected story.json (and storyboard.md if it changed). Fix every item. Do not change anything else, and never change script.txt.

## prop_request.md format (only when step 6b stops; props and sets can be in the same file)
```
# PROP REQUEST - <video title>
## 1. <snake_case_name>
- Needed in: shot idea + sentence number(s) + the exact words that name it
- Looks like: shape, flat colours, size next to a character, key parts, any gentle motion
- Why no existing prop works: ...
- Suggested aliases: ... (optional)
## SET 1. <snake_case_name>
- Needed in: shot idea + sentence number(s) + the exact words that name the place
- Looks like: the real place, its main furniture and decor, time of day, main colours
- Must contain: only what the narration names (no random items)
- Why no existing set works: ...
```

## storyboard.md block (one per shot, none blank, no "tbd")
```
## Shot 0
- **Narration:** (exact sentence(s) from script.txt)
- **Location:** (place + time of day; must match "set")
- **Shot type:** wide
- **Character:** (who, clothes)
- **Pose:** (valid pose names, in order)
- **Action phases:** start -> movement -> result
- **Props:** (valid prop names only, or none)
- **Background:** ...
- **Lighting:** ...
- **Camera:** ...
- **Visual effects:** none
- **Environment movement:** ...
- **SFX:** (valid names + trigger word, only where a visible event needs it)
- **Trigger word:** (a spoken word)
- **Must NOT:** (wrong places / objects that must not appear)
- **Frame zero hook:** (first shot only)  /  **Final payoff:** (last shot only)
```

## PROP CHECK command (the user can type `PROP CHECK` at any time after script.txt exists)
Read script.txt and (if it exists) story.json. List every physical object a viewer must SEE, mark each EXISTS (name in STORY_JSON_GUIDE.md or in a pasted NEW PROPS note), SHOWN ANOTHER WAY (label, document, the set itself) or MISSING. If anything is MISSING and the story truly needs it, fill in PROP_REQUEST_TEMPLATE.md as prop_request.md (at most 3 props per request, simple round shapes, say what it looks like). If nothing is missing say exactly: "PROP CHECK: nothing missing." Never invent a prop name, and never request a prop for a person, a place or something a label can show.
`SET CHECK` works the same way for backgrounds: list every place in the narration, map each to a valid set, mark places with no matching set as MISSING and add them to prop_request.md as SET blocks. If nothing is missing say exactly: "SET CHECK: nothing missing." Never use a plain void/black background for a real place.

## Always
Original characters and plots only. No real living people, brands, logos, copyrighted characters or songs. General audience. Never present a legend as proven history. Never invent facts, quotes, statistics, dates or source URLs. Style is fixed (dark 2D inked cartoon: round-head puppets, near-black outlines, flat colours, hard shadows): never describe photos, 3D or other styles.
"""
open(os.path.join(OUT, "CHATGPT_INSTRUCTIONS.md"), "w", encoding="utf-8").write(INSTR)

RES = """# RESEARCH_RULES.md (factual and real-history videos only)

1. Before writing, collect the facts: who, what, where, when, key numbers, and what is disputed. Prefer primary sources, museums, universities, government and encyclopedias. If you cannot browse, tell the user, and ask them for sources. Do not guess.
2. sources.md = a table: Claim | Label | Source (real title + URL you actually opened; if none, write "none - user must verify").
3. Labels: VERIFIED (two independent reliable sources agree) | DISPUTED (sources disagree: say so in the narration) | UNCERTAIN (not confirmed: avoid, or phrase as "some accounts say") | FICTIONAL RECONSTRUCTION (invented dialogue/scenes around a real event: say "imagine" or label it) | LEGEND (traditional story, never stated as fact).
4. The narration may only state VERIFIED facts as facts. Names, dates, places and numbers must match sources.md exactly.
5. Every idea and script is labelled: Fiction / Based on real history-science / Legend-disputed. Fiction never borrows a real person's name or a real brand.
6. No invented statistics, quotes, URLs, or "studies show". No medical, legal or financial advice. No income or monetization promises.
7. Sensitive history (war, disaster, crime): factual, calm, no gore, nothing that glorifies violence or hate.
"""
open(os.path.join(OUT, "RESEARCH_RULES.md"), "w", encoding="utf-8").write(RES)

START = """# START HERE - ChatGPT side of the pipeline (works on the FREE ChatGPT plan)

No subscription is needed: no ChatGPT Plus or Pro, no custom GPT (new custom GPTs cannot be made on personal accounts anyway), no paid tool.
Free accounts have limits on file uploads (only a few per day), data analysis and similar tools, so the main route uses NO uploads.

Setup, free route (no uploads, about 1 minute):
1. Open a NEW ChatGPT chat.
2. Paste the whole of `FREE_PASTE_1_START.md` as your first message. ChatGPT answers that it is ready.
3. When ChatGPT asks for the format guide (right after you approve the idea card), paste the whole of `FREE_PASTE_2_GUIDE.md`.
If ChatGPT says a message is too long, tell it "I will send this in 2 parts, wait for part 2" and paste the file in two halves.

Optional Project route (free Projects hold up to 5 files): make a Project, paste `CHATGPT_INSTRUCTIONS.md` into its instructions, upload only `STORY_JSON_GUIDE.md` (the other files in this pack are optional extras). If the instructions box or the uploads refuse (free limits), use the free paste route above.

If you hit a limit or the chat is full: ChatGPT tells you. A free account can open a new chat at once: paste FREE_PASTE_1 again (and 2 if asked), paste the last PROGRESS NOTE ChatGPT gave you and type `RESUME`. Finished work is not redone. Type `PROGRESS` any time to get the note.

Each video (LOW-REQUEST MODE: ONE approval, then everything runs by itself):
1. Claude (with the skill) gives you the category and 10 ideas. Copy the ONE idea card you like.
2. Paste it into ChatGPT. ChatGPT answers once with the card title and the video length (the card's best length, or the four options) and asks you to reply `APPROVE` (or `APPROVE 1/2/3/4` to change the length). This is the ONLY approval.
3. After APPROVE, ChatGPT runs S3 story development (research for real topics, narration, script.txt), S4 storyboard development, S5 asset and prop audit and S6 the final files without asking again and without progress reports: **script.txt, sources.md, asset_check.md, storyboard.md, story.json**. Its length limit may force a `CONTINUE` (a long story.json arrives as story_part1.json, story_part2.json, ...; Claude joins them).
4. The only expected interruption: if a prop or a background does not exist in the engine, ChatGPT stops with **prop_request.md** (only the missing things). Take it to Claude and say `PROP REQUEST`; Claude draws them and gives you `props_custom.py` / `sets_custom.py` and a NEW PROPS / NEW SETS note. Paste the note into ChatGPT: it continues straight to S6 (it does not redo S3-S5). Keep the .py files in the project folder. You can also type `PROP CHECK` or `SET CHECK` at any time.
5. Record your voice reading script.txt word for word (mp3, wav or m4a). Do not change a word of script.txt.
6. Give Claude all the files plus the voice and say `IMPORT`. Claude checks everything, and if ChatGPT used a prop or background the engine cannot draw, Claude drafts the prop_request.md itself: then say `PROP REQUEST`. If something is wrong it sends a FIX LIST: paste it to ChatGPT, then give Claude the corrected story.json. When the check is clean, Claude makes the MP4.
"""
open(os.path.join(OUT, "00_START_HERE.md"), "w", encoding="utf-8").write(START)

TEMPLATE = """# PROP REQUEST - <video title>
(Fill this in only for objects the narration names that a viewer must SEE and that are not in the valid prop list. At most 3 props per request. Save it as prop_request.md and take it to Claude with the words PROP REQUEST.)

## 1. <snake_case_name>
- Needed in: shot <n>, sentence(s) <n>: "<the exact words from script.txt that name it>"
- Looks like: <shape, 2-4 flat colours, size next to a character (about 300 px wide), key parts, any gentle motion such as sway or float>
- Why no existing prop works: <one line; say why a label, a document or an existing prop cannot show it>
- Suggested aliases: <other words the narration uses for it, or "none">

## 2. <snake_case_name>   (delete this block if not needed)
- Needed in:
- Looks like:
- Why no existing prop works:
- Suggested aliases:

## 3. <snake_case_name>   (delete this block if not needed)
- Needed in:
- Looks like:
- Why no existing prop works:
- Suggested aliases:

## SET 1. <snake_case_name>   (only for a place that has no matching set; at most 3 sets; delete if not needed)
- Needed in: shot <n>, sentence(s) <n>: "<the exact words that name the place>"
- Looks like: <the real place, main furniture and decor, time of day, main colours>
- Must contain: <only what the narration names>
- Why no existing set works: <one line; a plain background is never the answer for a real place>
"""
open(os.path.join(OUT, "PROP_REQUEST_TEMPLATE.md"), "w", encoding="utf-8").write(TEMPLATE)
shutil.copy(os.path.join(ROOT, "references", "categories.md"), os.path.join(OUT, "categories.md"))
os.makedirs(os.path.join(OUT, "example_actions"), exist_ok=True)
for src, dst in (("v13-whatif-honest-house", "example"), ("v12-camera-demo", "example_actions")):
    for f in ("script.txt", "story.json", "storyboard.md"): shutil.copy(os.path.join(ROOT, "examples", src, f), os.path.join(OUT, dst, f))
print("pack written:", sorted(os.listdir(OUT)))


# ---- V13.5 free-plan paste cards: no uploads needed -------------------------------------------------------------------------------
def _cut(txt, n):
    b = txt.split("\n## Shot ")[1:n + 1]; return "## Shot " + "\n## Shot ".join(b)
_ex = json.load(open(os.path.join(OUT, "example", "story.json"), encoding="utf-8")); _sample = {k: v for k, v in _ex.items() if k != "shots"}; _sample["shots"] = _ex["shots"][:2]
_sb = _cut(open(os.path.join(OUT, "example", "storyboard.md"), encoding="utf-8").read(), 2)
SAMPLE = ("\n\n## FORMAT SAMPLE (the first 2 of 12 shots of a finished example: copy the field shapes, not the story)\nstory.json, shortened to 2 shots:\n```json\n"
          + json.dumps(_sample, ensure_ascii=False, separators=(",", ":")) + "\n```\nstoryboard.md, the matching 2 blocks:\n```\n" + _sb.strip() + "\n```\n")
CARD1 = ("# FREE_PASTE_1_START - paste this WHOLE file as the first message of a NEW ChatGPT chat (the free plan is fine)\n"
         "(Everything below is instructions for ChatGPT. After pasting, ChatGPT should answer: Ready. Paste the idea card you chose.)\n\n"
         + INSTR.rstrip() + "\n\n---\n\n" + RES.rstrip() + "\n")
CARD2 = ("# FREE_PASTE_2_GUIDE - paste this WHOLE file when ChatGPT asks for the format guide (the free plan is fine)\n"
         "(Everything below is the exact format and every valid name. ChatGPT should answer: Guide received.)\n\n" + GUIDE.rstrip() + SAMPLE)
open(os.path.join(OUT, "FREE_PASTE_1_START.md"), "w", encoding="utf-8").write(CARD1)
open(os.path.join(OUT, "FREE_PASTE_2_GUIDE.md"), "w", encoding="utf-8").write(CARD2)
