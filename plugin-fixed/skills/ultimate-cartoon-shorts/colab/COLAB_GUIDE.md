# Google Colab Rendering Guide

The Ultimate Cartoon Shorts engine uses **skia-python** for rendering, which requires `libEGL` — a system library not available on Android phones. Google Colab provides a free Linux environment with everything needed.

## Requirements

- Google account (free)
- Phone browser (Chrome recommended)
- Internet connection
- Project files (script.txt, story.json, storyboard.md, voice.mp3/wav/m4a)

## Quick Start

### Option 1: Use the Pre-Made Notebook (Recommended)

1. Open this URL on your phone:
   ```
   https://colab.research.google.com/
   ```

2. Sign in with your Google account

3. Click **File → Upload notebook** or **Open with Google Drive**

4. Upload `colab/render_notebook.ipynb` from the plugin ZIP

5. Follow the notebook cells (see step-by-step below)

### Option 2: Manual Colab Setup

If you prefer to set up manually:

1. Open https://colab.research.google.com/

2. Click **New notebook**

3. Run these cells in order (see notebook for details):

```python
# Cell 1: Install dependencies
!pip install skia-python numpy scipy soundfile
!apt-get install -y ffmpeg

# Cell 2: Upload project files
from google.colab import files
import os
os.makedirs('project', exist_ok=True)
uploaded = files.upload()  # Upload all project files
for name, data in uploaded.items():
    with open(f'project/{name}', 'wb') as f:
        f.write(data)

# Cell 3: Clone the engine (or upload it)
# If you have the engine as a ZIP:
uploaded = files.upload()  # Upload engine.zip
!unzip -o engine.zip

# Cell 4: Run the render pipeline
!python3 -m engine sentences project/
!python3 -m engine align project/
!python3 -m engine plan project/
!python3 -m engine stills project/ --fracs .5
!python3 -m engine all project/ --res 720 --format portrait-fit
!python3 -m engine qa project/

# Cell 5: Download the MP4
from google.colab import files
files.download('project/out/VIDEO_TITLE_portrait_fit_720p.mp4')
```

## Step-by-Step Instructions

### Step 1: Prepare Your Project

Before opening Colab, make sure you have these files:
- `script.txt` — the narration (one sentence per line)
- `story.json` — the complete shot specification
- `storyboard.md` — the shot-by-shot plan
- `voice.mp3` or `voice.wav` or `voice.m4a` — your narration recording
- `sources.md` — (optional) research sources
- `asset_check.md` — (optional) asset audit

Put them all in one folder on your phone.

### Step 2: Open Colab

1. Go to https://colab.research.google.com/ in your phone browser
2. Sign in with your Google account
3. Upload the notebook: **File → Upload notebook → Browse**
4. Select `render_notebook.ipynb` from the plugin

### Step 3: Run the Notebook

The notebook has 5 sections:

1. **Setup** — installs skia-python, numpy, scipy, soundfile, ffmpeg (~2 minutes)
2. **Upload** — you upload your project files + the engine code
3. **Validate** — runs import_handoff.py, plan, stills (contact sheet preview)
4. **Render** — runs the full pipeline (align → render → audio → final → qa)
5. **Download** — downloads the finished MP4 to your phone

Tap the **play button** (▶) next to each cell to run it. Wait for each cell to finish before running the next.

### Step 4: Check the Contact Sheet

After the **Validate** section, look at the contact sheet image. It shows key frames from your video. Compare it with your storyboard.md:
- Do the backgrounds match the narration?
- Are characters in the right places?
- Are required props visible?

If something is wrong, fix story.json and re-upload.

### Step 5: Render

The **Render** section takes 3-10 minutes depending on video length. A progress bar appears. Do not close the browser tab.

If Colab disconnects (screen sleeps too long), reconnect and re-run from the **Render** cell — rendering is resumable.

### Step 6: Download

When rendering finishes, the **Download** cell creates a download link. Tap it to save the MP4 to your phone.

Find the file in your **Downloads** folder or **Files** app.

## Tips for Phone Users

### Keep the Screen On
Colab disconnects if your phone screen sleeps. Options:
- Set screen timeout to 10+ minutes in phone settings
- Tap the screen occasionally during rendering
- Use a phone stand and keep it plugged in

### Storage Space
- Colab uses Google Drive storage (15 GB free)
- The MP4 file is small (10-50 MB for a 1-2 minute video)
- Delete old renders from Drive to free space

### Free Tier Limits
- Google Colab free tier: ~12 hours/day compute
- One video takes 5-15 minutes
- You can make 50-100 videos per day (far more than needed)
- If you hit a limit, wait a few hours or use a different Google account

### Resolution
- Draft: `--res 720` (fast, ~5 minutes)
- Final: `--res 1080` (slower, ~10 minutes)
- The notebook uses 720 by default; change to 1080 for the final version

### Portrait vs Landscape
- `--format portrait-fit` — whole scene in vertical frame (recommended)
- `--format portrait` — tight crop (only center third)
- `--format landscape` — horizontal 16:9

## Troubleshooting

### "skia-python could not be imported"
- Re-run the Setup cell
- Check that `!pip install skia-python` succeeded
- Colab may need a factory reset: **Runtime → Factory reset runtimes**

### "ffmpeg not found"
- Re-run: `!apt-get install -y ffmpeg`
- Verify: `!ffmpeg -version`

### "No module named 'engine'"
- Make sure you uploaded/unzipped the engine folder
- Verify: `!ls engine/` should show Python files

### "voice.mp3 not found"
- Check the filename matches exactly (case-sensitive)
- Upload again in the Upload cell

### Colab disconnects during render
- Reconnect to Colab
- Re-run Setup and Upload cells
- Rendering is resumable — re-run the Render cell
- The engine picks up where it left off

### MP4 file is corrupted or won't play
- Check the QA report in the notebook output
- Re-render at 720p (lower resolution = fewer errors)
- Try a different video player on your phone

### Render is very slow (>30 minutes)
- Colab free tier may assign a slow CPU
- Disconnect and reconnect to get a different runtime
- Reduce resolution to 480p for testing: `--res 480`

## Advanced: Using Google Drive

Instead of uploading files each time, store them in Google Drive:

1. In Colab, mount Drive:
```python
from google.colab import drive
drive.mount('/content/drive')
```

2. Copy files to a Drive folder:
```python
!cp -r /content/drive/MyDrive/cartoon-projects/my-video/* project/
```

3. After rendering, copy the MP4 back:
```python
!cp project/out/*.mp4 /content/drive/MyDrive/cartoon-projects/my-video/
```

This way you don't need to re-upload the engine or project files each session.

## Cost

**Google Colab is free.** No credit card required. No subscription needed.

The free tier provides:
- ~12 hours/day compute
- Standard CPUs (no GPU needed for 2D rendering)
- 15 GB Google Drive storage
- Internet access for pip installs

This is more than enough for producing cartoon shorts on a phone.

## Privacy

Your project files are uploaded to Google's servers during the Colab session. They are deleted when the runtime disconnects (unless you save them to Google Drive).

The engine runs entirely in Python — no data is sent to third-party services.

## Alternative: Termux (Advanced)

If you have Termux installed on your phone, you can attempt to run the engine locally:

```bash
pkg install python ffmpeg
pip install skia-python numpy scipy soundfile
python3 -m engine all project/ --res 720 --format portrait-fit
```

**Warning:** skia-python needs `libEGL`, which is not in Termux by default. You may need to:
```bash
export LD_LIBRARY_PATH=/system/lib64:$LD_LIBRARY_PATH
```

This is experimental and may not work on all devices. Colab is the recommended path.

## Summary

1. Open Colab on your phone browser
2. Upload the notebook + project files
3. Run the cells in order
4. Download the MP4
5. Watch your cartoon short!

Total time: ~15-30 minutes per video (including upload/download).
Total cost: $0 (Google Colab free tier).
Total difficulty: Easy (tap the play buttons).
