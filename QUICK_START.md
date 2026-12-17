# QUICK START — First Video in 30 Minutes

This guide gets you from zero to your first cartoon short MP4.

---

## Prerequisites

- Claude.ai access (free or paid)
- Google account (for Colab rendering)
- Phone browser (Chrome recommended)
- 30 minutes of time

---

## Step 1: Load the Plugin (5 minutes)

1. Open Claude.ai on your phone
2. Go to **Settings → Capabilities** (or wherever Skills/Plugins are configured)
3. Upload the plugin ZIP: `ULTIMATE_CARTOON_SHORTS_CLAUDE_PLUGIN.zip`
4. Enable the "ultimate-cartoon-shorts" skill
5. Start a new chat

---

## Step 2: Generate Ideas (5 minutes)

In the new chat, say:

> "I want to make a cartoon short. Give me ideas."

Claude will ask for a category. Choose one of the 21 categories:
- What-If Moral Stories
- Ancient Civilizations
- Hidden Philippine History
- Space Discoveries
- Inventions That Changed the World
- ...and 16 more

Claude generates 10 ideas. Pick one.

---

## Step 3: Approve and Duration (2 minutes)

Claude shows the chosen idea as an IDEA CARD. It asks for duration:
1. 30–60 seconds (75–150 words)
2. 60–90 seconds (150–225 words)
3. 90–120 seconds (225–300 words)
4. 120–150 seconds (300–375 words)

Pick one. **This is your only approval.** Everything after runs automatically.

---

## Step 4: Script and Storyboard (5 minutes)

Claude writes:
- The narration script (script.txt)
- Research sources if factual (sources.md)
- Shot-by-shot storyboard (storyboard.md)
- Complete story specification (story.json)
- Asset audit (asset_check.md)

Review the script. If you want changes, say so now. After approval, Claude validates everything.

---

## Step 5: Record Your Voice (5 minutes)

Claude gives you script.txt. Record yourself reading it:
- Use your phone's voice recorder app
- Read exactly as written (no changes)
- Save as MP3 or WAV
- Keep it quiet (no background noise)

Upload the voice file to the chat.

---

## Step 6: Render on Google Colab (10 minutes)

Claude cannot render directly on your phone. It uses Google Colab (free).

1. Claude gives you a link to open the Colab notebook
2. Open it in your phone browser
3. Upload your project files (Claude packages them for you)
4. Tap the ▶ play button on each cell
5. Wait 5-10 minutes for rendering
6. Download the MP4

**Keep your screen on during rendering!** Set timeout to 10+ minutes.

---

## Step 7: Watch Your Video (1 minute)

The MP4 is in your Downloads folder. Open it and watch!

- Check if the visuals match the narration
- Check if characters are in the right places
- Check if the timing feels right

If something is wrong, tell Claude and it will fix story.json and re-render.

---

## That's It!

You made a cartoon short. Total time: ~30 minutes. Total cost: $0.

---

## What Happens Next

- **Make another video:** Start a new chat, pick a different category
- **Improve quality:** Try 1080p resolution in Colab
- **Custom props:** Say "PROP REQUEST" if you need something the engine can't draw
- **Session continuity:** If the chat ends, say "RESUME" in a new chat with your PROGRESS.md

---

## Troubleshooting

**"Claude won't start the workflow"**
- Make sure the plugin is loaded and enabled
- Say "use the ultimate cartoon shorts skill"

**"Colab won't install skia-python"**
- Re-run the setup cell
- Try: Runtime → Factory reset runtimes → re-run

**"Voice doesn't sync with animation"**
- Make sure you read script.txt exactly as written
- Re-record if needed
- The engine uses sentence-level timing (not word-perfect)

**"Video looks zoomed or cut off"**
- Re-render with `--format portrait-fit` instead of `portrait`
- Or use `--format landscape`

**"I hit my Claude free limit"**
- Wait for the reset (usually a few hours)
- Say "RESUME" in a new chat with your PROGRESS.md
- Finished work is not redone

---

## Next Steps

- Read `ANDROID_INSTALLATION_GUIDE.md` for detailed phone setup
- Read `colab/COLAB_GUIDE.md` for advanced Colab tips
- Explore different categories and storytelling modes
- Try longer videos (90-120 seconds)
- Experiment with different art styles (within the 2D inked look)

Welcome to cartoon shorts!
