# PROGRESS — Production State Tracker

Use this file to track production state across sessions. Copy and fill in for each project.

---

## Project: [TITLE]

**Category:** [category id]
**Mode:** [mode id]
**Duration:** [chosen option] ([word range])
**Created:** [date]

### Stages

| Stage | Status | Notes |
|-------|--------|-------|
| 1. Category + Ideas | ✅ / ⬜ | |
| 2. Approval | ✅ / ⬜ | |
| 3. Research + Narration | ✅ / ⬜ / 🔄 | |
| 4. Storyboard | ✅ / ⬜ / 🔄 | |
| 5. Asset Audit | ✅ / ⬜ / 🔄 | |
| 6. Production Files | ✅ / ⬜ / 🔄 | |
| 7. Animation | ✅ / ⬜ / 🔄 | |
| 8. Final Video | ✅ / ⬜ / 🔄 | |
| 9. Quality Assurance | ✅ / ⬜ / 🔄 | |

### Current State

- **Current stage:** [number and name]
- **Next action:** [exact next step]
- **Last checkpoint:** [timestamp]

### Project Files

- [ ] script.txt
- [ ] sources.md
- [ ] storyboard.md
- [ ] asset_check.md
- [ ] story.json
- [ ] voice.mp3/wav/m4a
- [ ] props_custom.py (if applicable)
- [ ] sets_custom.py (if applicable)

### Missing Assets / Unresolved Issues

- [none / list items]

### Notes

[Any important decisions, user preferences, or issues encountered]

---

## Resume Instructions

When starting a new session, provide this information:

1. Say `RESUME`
2. Share this PROGRESS.md content
3. Upload the project folder (or individual files)

Claude will:
- Read the checkpoint: `python3 scripts/checkpoint.py <P> --show`
- Confirm the files exist
- Continue at the exact next action
- Never redo finished stages
