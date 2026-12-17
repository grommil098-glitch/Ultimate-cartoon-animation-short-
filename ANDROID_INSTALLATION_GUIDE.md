# Android Installation Guide

Complete setup instructions for producing cartoon shorts on an Android phone using Claude.ai and Google Colab.

---

## Device Requirements

| Spec | Minimum | Recommended |
|------|---------|-------------|
| Device | Any Android phone | Infinix Smart 9 or similar |
| OS | Android 10+ | Android 14 |
| RAM | 2 GB | 3+ GB |
| Storage | 500 MB free | 1+ GB free |
| Browser | Chrome | Chrome (latest) |
| Internet | Mobile data | WiFi preferred |

**No computer required.** Everything runs on the phone.

---

## What You Need to Install

### Required Apps (Free)
1. **Claude** — by Anthropic (Play Store or web)
2. **Chrome** — or your preferred browser
3. **Voice Recorder** — built-in or any recording app
4. **Google account** — for Colab (already on most phones)
5. **Files app** — built-in, for finding downloaded videos

### NOT Required
- ❌ Termux
- ❌ Python
- ❌ FFmpeg
- ❌ Any paid apps or subscriptions

---

## Step 1: Set Up Claude (5 minutes)

### Install Claude
1. Open Play Store
2. Search for "Claude" by Anthropic
3. Install the app (or use claude.ai in Chrome)
4. Sign in with your account (free plan works)

### Load the Plugin
1. Open Claude
2. Go to **Settings** (tap your profile icon)
3. Find **Capabilities** or **Features**
4. Look for **Skills** or **Plugins**
5. Tap **Upload skill** or **Add plugin**
6. Select `ULTIMATE_CARTOON_SHORTS_CLAUDE_PLUGIN.zip`
7. Wait for upload (1-2 minutes on mobile data)
8. Enable the "ultimate-cartoon-shorts" skill

### Verify It Worked
Start a new chat and say:
> "What can the cartoon shorts skill do?"

Claude should respond with a summary of the 21 categories and workflow.

---

## Step 2: Set Up Google Colab (3 minutes)

### First Time Setup
1. Open Chrome
2. Go to: `https://colab.research.google.com/`
3. Sign in with your Google account
4. You should see the Colab home screen

### Bookmark It
1. Tap the three dots (⋮) in Chrome
2. Tap **Add to bookmarks**
3. Name it "Cartoon Render"
4. Now you can open it quickly next time

### Test It Works
1. Tap **File → New notebook**
2. In the code cell, type: `print("Hello from Colab!")`
3. Tap the ▶ play button
4. You should see "Hello from Colab!"

If it works, Colab is ready. If you see errors, check your Google account is signed in.

---

## Step 3: Set Up Voice Recording (2 minutes)

### Use Built-in Recorder
Most Android phones have a voice recorder app:
1. Find "Voice Recorder" or "Recorder" in your apps
2. Open it
3. Test recording: tap the red button, speak, stop
4. Play it back — should sound clear

### Recording Tips
- **Quiet room** — no TV, music, or people talking
- **Hold phone close** — 15-30 cm from your mouth
- **Speak clearly** — normal volume, not shouting
- **No echo** — record in a room with furniture/curtains
- **MP3 or WAV** — both work; MP3 is smaller

### Alternative Apps (Free)
If the built-in recorder doesn't work:
- **Easy Voice Recorder** (Play Store, free)
- **Smart Recorder** (Play Store, free)
- **Audio Recorder** by Sony (Play Store, free)

---

## Step 4: Storage Setup (1 minute)

### Check Available Space
1. Open **Settings** on your phone
2. Go to **Storage**
3. You need at least 500 MB free
4. If low: delete old videos, photos, or apps

### Where Files Go
- **Project files** — stored in Claude chat (no phone storage needed)
- **Voice recordings** — in your Recorder app's folder
- **Colab uploads** — temporary (deleted after session)
- **Final MP4** — in your Downloads folder

### Google Drive (Optional but Recommended)
1. Install **Google Drive** app (Play Store, free)
2. Sign in with same Google account as Colab
3. Create a folder: "Cartoon Shorts"
4. Save finished videos here for safekeeping

---

## Step 5: Phone Settings for Best Results

### Screen Timeout
Colab disconnects if your screen sleeps during rendering.

1. **Settings → Display → Screen timeout**
2. Set to **10 minutes** or **30 minutes**
3. Remember to change it back later to save battery

### Battery Saver
Turn OFF battery saver during rendering:
1. **Settings → Battery → Battery Saver**
2. Turn it off temporarily
3. Or add Chrome to "Never sleep" list

### Data Usage
Rendering uses minimal data (just uploading/downloading files):
- Upload project: ~1-5 MB
- Upload engine: ~2-5 MB
- Download MP4: ~10-50 MB
- Total: ~20-60 MB per video

Use WiFi if possible to avoid mobile data charges.

---

## Step 6: Workflow on Phone

### Making a Video (30 minutes total)

**Minutes 1-5: Ideas**
- Open Claude app
- Start new chat
- Ask for ideas in a category
- Pick one idea

**Minutes 5-10: Script**
- Approve duration
- Claude writes script automatically
- Review script.txt

**Minutes 10-15: Voice**
- Open Voice Recorder app
- Record yourself reading script.txt
- Save the file
- Go back to Claude
- Upload the voice file

**Minutes 15-25: Render**
- Claude gives you Colab link
- Open in Chrome
- Upload project files
- Tap ▶ on each cell
- Wait 5-10 minutes (keep screen on!)

**Minutes 25-30: Download**
- Tap download link
- Find MP4 in Downloads folder
- Watch your video!

---

## Troubleshooting

### "Claude doesn't recognize the plugin"
- Make sure you uploaded the ZIP file (not extracted)
- Check the skill is enabled in Settings
- Try: "use the ultimate cartoon shorts skill"
- Restart the Claude app

### "Colab won't load"
- Check internet connection
- Make sure Google account is signed in
- Try: clear Chrome cache (Settings → Apps → Chrome → Clear cache)
- Try a different browser (Firefox, Samsung Internet)

### "Colab says 'no backend available'"
- Google's free GPUs are busy
- Wait 5-10 minutes and try again
- Or try at a different time (early morning often works)

### "Voice file won't upload to Claude"
- Check file size (must be < 20 MB for free plan)
- Try converting to MP3 (smaller file)
- Or upload to Google Drive and share the link

### "Colab install fails"
```
ERROR: Could not install skia-python
```
- Re-run the setup cell
- Try: Runtime → Factory reset runtimes
- Or: disconnect and reconnect

### "Render is very slow"
- Colab free tier may assign slow CPU
- Disconnect and reconnect for a different runtime
- Or reduce resolution: change `RESOLUTION = 720` to `480`

### "MP4 won't play"
- Try a different video player (VLC, MX Player)
- Check file size (should be 5-50 MB, not 0 bytes)
- Re-render if file is corrupted

### "I can't find the downloaded MP4"
- Open **Files** app
- Go to **Downloads** folder
- Sort by date (newest first)
- Or search for "*.mp4"

### "Claude hit my message limit"
- Free plan: ~50 messages per 3 hours
- Wait for the reset, then say "RESUME"
- Or upgrade to Claude Pro ($20/month) for more messages

---

## Advanced: Termux Setup (Optional)

**Warning:** This is experimental. Colab is the recommended path.

If you want to try rendering directly on your phone:

### Install Termux
1. Download from **F-Droid** (NOT Play Store — that version is outdated)
2. Install and open Termux

### Setup Commands
```bash
pkg update && pkg upgrade
pkg install python ffmpeg
pip install skia-python numpy scipy soundfile
```

### The libEGL Problem
skia-python needs libEGL, which Termux doesn't have by default.

Try:
```bash
export LD_LIBRARY_PATH=/system/lib64:$LD_LIBRARY_PATH
python3 -c "import skia; print('OK')"
```

If it says "OK", you're good. If it fails, Termux won't work — use Colab.

### Why This Might Not Work
- Android's libEGL may not be compatible
- 3 GB RAM is tight for rendering
- Termux is not officially supported
- **Colab is the reliable path**

---

## Battery and Data Tips

### Save Battery
- Plug in phone during rendering
- Lower screen brightness
- Close other apps
- Use WiFi instead of mobile data

### Save Data
- Upload engine once, then use Google Drive for project files
- Download MP4 over WiFi
- Delete old renders from Drive regularly

### Storage Management
- Delete old project files from Claude chats
- Move finished videos to Google Drive
- Clear Downloads folder monthly

---

## Summary

**You need:**
- ✅ Claude app (free)
- ✅ Google account (for Colab)
- ✅ Voice recorder (built-in)
- ✅ Internet connection
- ✅ 500 MB free storage

**You don't need:**
- ❌ Computer
- ❌ Paid apps
- ❌ Technical knowledge
- ❌ Programming skills

**Total setup time:** 15 minutes
**Cost:** $0
**Difficulty:** Easy

You're ready to make cartoon shorts!
