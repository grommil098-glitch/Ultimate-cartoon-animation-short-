# STORY_JSON_GUIDE - how to write story.json for the cartoon engine

story.json is the ONLY thing the renderer reads. Every name below is checked by a script; anything not on these lists is an ERROR.
Never invent a set, prop, pose, emotion, shot kind, action or sound. If the script needs something that is not listed, change the
narration or the visual, and list it in asset_check.md as UNSUPPORTED.

## Canvas
1920x1080 design canvas, output is a vertical (portrait) crop. The visible portrait crop is x 656-1264, so keep characters at x = 730-1190 (one character 960; two 790/1130; three 730/960/1190); a shot can carry its own "portrait": {...} block of overrides for the vertical crop.

## Top level
```
{"title": "...", "mood": "mystery", "ambient": "auto", "cast": {...}, "shots": [...],
  "music_cues": [{"shot": 14, "at": "twist", "fade": 0.5, "resume_shot": 15, "resume_fade": 0.6}]}
```
mood: bittersweet, calm, dramatic, mystery, playful, tense, upbeat, uplifting. NO "captions" key and no caption/subtitle overlays (removed). Text inside the world (signs, letters) is fine.

## cast  (id -> look; ids are lowercase words, e.g. "mia")
skin: brown, dark, fair, light, olive, tan or "#RRGGBB" | outfit: suit, hoodie, tshirt, sweater, dress | hair: short, slick, bun, long, curly, bald, none | hat: fedora, cap (+ hat_col) | color (clothes), hair_col, shirt, tie: "#RRGGBB"
glasses / moustache / beard: true or false. Give every character a clearly different colour/outfit/hair.

## shots (an ordered list; one shot per sentence or per 2 sentences)
Every spoken shot has: "kind", "s": [first_sentence] or [first, last] (0-based numbers of the script sentences, in order, no gaps, no overlaps,
every sentence covered once), and "visual_intent" (what is shown: exact place, action, key objects, and what must NOT appear).
kinds: chart, closeup, counter, crowd, dialogue, icon, list, map, skyline, table, title, versus, walk, wide
- wide / dialogue: ONLY the characters listed in "chars" are drawn; "who" does nothing on these kinds (a wide with only "who" is an EMPTY room). "set" REQUIRED, "chars": [{"id","x","emotion","pose","beats":[{"at","pose","emotion"}],"actions":[...],"talk":true}], optional "props", "labels", "time"
- closeup: "who" REQUIRED (the render crashes without it), "side": "left|right", "set" REQUIRED, "emotion", "pose", "beats"
- walk: "set" REQUIRED, "chars": [{"id", "walk": [700, 1220]}] (walks across; keep the range inside the portrait crop)
- skyline (city establishing), crowd ("count" 9-30, "emotion", "highlight": id, "set": void|street), title (spoken: "s"; silent chapter card: "text","sub", no "s")
- icon: "icons": [{"name": <icon>, "label": "THE IDEA", "at": "word"}] (1-3) | counter: "value": {"from":0,"to":244000,"prefix":"$","at":"word"}, "sublabel"
- chart: "board": "chalk|white", "chart": {"type":"bar|line","values":[..],"labels":[..],"title":"..","at":"word"} (real numbers only)
- table: "items": [{"type": "newspaper|letter|contract|receipt|photo|cash|phone","title","text","at"}] | map: "places": [{"name"}], "vehicle": train|plane|ship|car|none
- versus: "left"/"right": {"who","title","emotion","pose","at"} | list: "number","text","who"
Shared optional fields: "time": night|dusk|day, "labels": [{"text": max 4 words, "at": word, "color": "lime"}] (max 3), "stamp": {"text","at"} (max 1),
"tag": "PARIS 1925", "lower_third": {"name","sub","at"}, "bubble": {"who","text","icon","at","thought":true}, "sfx": [{"name","at"}], "polaroid": {"at": word, "who": id} (the final payoff: a KEY on the last shot, never a "kind"; the engine stops at "kind": "polaroid").

## Valid names (copy exactly)
sets: barn, bedroom, bedroom_window, black, board, classroom, clinic, farm, grocery_store, home, hospital, mall, map, office, orbital_station, restaurant, school, school_exterior, shopping_mall, skyline, space, space_station, street, supermarket, table, void
set options (optional shot keys, drawn into the background): "stores": [three short shop-sign words] for shopping_mall, "sign": "MENU" for restaurant, "aisle": "BAKERY" for supermarket. A plain void/black background is only for an intentional abstract beat, never for a real place.
emotions: angry, calm, confident, embarrassed, excited, greedy, happy, nervous, neutral, sad, shocked, smile, smug, thinking, tired, worried
poses: arms_crossed, celebrate, explain, facepalm, hips, hold, idle, pockets, point, present, present_left, push, shrug, stressed, think, tiphat, wave
props / icons: backpack, book, brain, bulb, calendar, car, chart_down, chart_up, chicken, clock, coins, gift, heart, hospital_bed, hourglass, house, laptop, lock, marshmallow, money, moneybag, phone, pig, rocket, school_bus, shopping, spaceship, target, trophy, warning, water_bottle  (aliases: bag, bed, bottle, hen, hog, hospitalbed, piglet, rocketship, saucer, schoolbus, space_rocket, ufo, water)
prop motion (optional, props only): launch, fly, fall, slide, bounce, shake, pulse, sway, float
character actions (inside "actions": [{"type","at","duration", "to_x"...}]): fade, jump, materialize, merge_into, move_to, run, step_back, tremble, walk_to  - every action needs "at" and a positive "duration"; walk_to/run/move_to/step_back need "to_x"; jump needs "height"; merge_into needs "target": cast id
sfx names: whoosh, thud, ding, tick, crash, shimmer, sting, pop, paper, scribble, boom, shutter (also accepted: chime, click, collapse, hit, impact, reveal, rumble, step, sting_twist, stinger, swoosh, ting, transform, transformation, twist, whoosh_big)

## Camera, ambient and other optional fields (all validated; omit anything you do not need)
"cam": {"zoom": [1.0, 1.12], "focus": [[960, 545], [900, 520]], "drift": 6, "kicks": [{"at": "word", "amp": 14, "dur": 0.4}], "bg_blur": 8, "bg_focus": [0, 1], "rack_at": "word", "rack_dur": 0.6, "path": [[900, 540], [1000, 500]]}
  drift 0-40 (gentle sway on a hold), kicks = shake on an impact word (amp 0-60, dur 0.05-2), bg_blur 0-max with a focus pull on "rack_at", path = 2+ [x, y] points. Subtle works: one or two camera moves per scene.
"ambient": "auto" | "off" | ["clouds", "water", "dust", {"kind": "smoke", "x": 900, "y": 700}] (smoke and puff need x and y). Top level default is "auto".
"required_props": ["rocket"] lists objects the shot MUST draw; each one must also appear in "props" or "icons" or the engine stops.
"beats": [{"at": "word", "pose": "...", "emotion": "..."}] (per character, or at shot level with "who"); "talk": true on a character who is speaking; "enter"/"exit": left|right; "walk": [x0, x1].
Prop fields: {"icon", "x", "y", "s", "motion", "at", "duration"}. Never use the "allow_*" override flags. Use "location_ok": true only when the picture deliberately differs from a place word in the narration (the example's last shot: "learned at home" is said, the street outside is shown).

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
