# Sentence-to-scene storyboard template

Create this file as `<project>/storyboard.md` before `story.json`. Use one row for every spoken narration sentence. Copy the exact sentence from `script.txt`; do not paraphrase it in the map.

| Sentence index | Exact narration sentence | Exact location / set | Shot kind | Character + action phases (start → movement/transformation → result) | Required drawn props | Must-show set details | Must NOT appear | Exact cue word(s) |
|---:|---|---|---|---|---|---|---|
| 0 | “Lina stepped into the classroom.” | Classroom interior / `classroom` | `wide` | Lina enters through the classroom door | `[]` | Chalkboard, student desks, classroom door | Cafe counter, storefront, living-room sofa | “stepped” |
| 1 | “Her teacher pointed to the empty desk.” | Same classroom / `classroom` | `closeup` or `wide` | Teacher points; Lina looks toward the desk | `[]` | Teacher, empty student desk, chalkboard softly visible | Cafe, house, office desk | “pointed” |
| 2 | “After class, Lina waited outside the school gate.” | School exterior / `school_exterior` | `wide` or `walk` | Lina waits by the gate | `[]` | School building/sign, front gate, path | Cafe storefront, classroom interior, house | “waited” |

## V12.2 production plan (one block per spoken shot; `engine stills` and the QA read these)

The table above is the summary. Write one block per sentence with every field filled (no empty fields, no "tbd"). `storyboard_lint` in `engine/workflow.py` checks for them.

```
## Shot 0
- **Narration:** The king shrank the doors.        (exact sentence from script.txt)
- **Location:** palace hall, daylight               (must match the story set)
- **Shot type:** wide                               (wide / closeup / walk / ...)
- **Character:** King Bramwell, crown and velvet cape
- **Pose:** idle, then points at the door           (a pose name from the engine)
- **Action phases:** stands → arm lifts → door shrinks
- **Props:** doors (required_props in story.json)
- **Background:** banners, stone pillars
- **Lighting:** warm daylight from the windows
- **Camera:** slow push-in, drift 6
- **Visual effects:** none
- **Environment movement:** banners sway (ambient: "auto")
- **SFX:** shimmer at "shrank" (only where a visible event needs it)
- **Trigger word:** shrank
- **Must NOT:** modern furniture, text on screen
- **Frame zero hook:** the king and the tiny doors already in frame
```

The first block also needs **Frame zero hook** (what frame 0 already shows; never a blank frame). The last block needs **Final payoff** (the physical action that lands on or just before the last spoken word).

## Rules

1. One sentence should describe one main action in one continuous location. If the narration changes from classroom to home, split it into separate sentences before recording.
2. Use the same location key for all closeups and wide shots that remain in the same physical place. Repeat the `set` explicitly on every physical shot.
3. Every spoken shot's `visual_intent` in `story.json` must agree with this table.
4. If a required location is not supported, add a real dedicated set to the renderer. Never substitute a cafe, house, office or street because it is easier to draw.
5. If narration names an important drawable object (for example, a rocket, chicken, school bus or water bottle), list its exact prop name under Required drawn props. In `story.json`, copy that list into `required_props` and add matching entries under `props`/`icons`.
6. Use the V9 strict object check; do not swap a named item for a vaguely similar symbol. If a word is only figurative, document why and use `object_match_overrides` at the story root.
7. After `python3 -m engine stills`, compare every thumbnail to its matching row. Correct any mismatch before rendering the full MP4.
