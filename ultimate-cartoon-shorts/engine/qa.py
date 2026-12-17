"""Final-MP4 quality check (V12). Needs only ffmpeg/ffprobe, no Skia.

    python3 -m engine qa <project-folder | video.mp4>

Checks the FINISHED file, not the pieces: streams, frame rate, audio/video length, loudness and true peak,
black frames and frozen spans, the OPENING FRAME (V12.2: frame zero must already be the hook, never blank or black)
and, when the project's work/audio_levels.json exists, the measured music/SFX levels against the voice.
Writes  out/<name>_qa.json  and a contact sheet  out/<name>_qa_sheet.jpg  that must be LOOKED AT before the video
is called finished. Automatic checks cannot judge story, jokes, lip-sync feel, whether a scene is the right place, or
whether any text is burned into the picture (V12.2 has no caption feature, but only a person looking can confirm that).
"""
from __future__ import annotations
import json, os, re, subprocess, glob

TARGET_LUFS = -14.0


def _run(cmd, timeout=900):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def probe(video):
    r = _run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,duration",
              "-show_entries", "format=duration", "-of", "json", video])
    if r.returncode != 0: raise RuntimeError(f"ffprobe failed: {r.stderr.strip()[:300]}")
    d = json.loads(r.stdout or "{}"); out = {"video": None, "audio": None, "duration": float(d.get("format", {}).get("duration", 0) or 0)}
    for s in d.get("streams", []):
        if s.get("codec_type") == "video" and out["video"] is None:
            num, _, den = (s.get("r_frame_rate") or "0/1").partition("/")
            fps = float(num) / float(den or 1) if float(den or 1) else 0.0
            out["video"] = dict(codec=s.get("codec_name"), width=int(s.get("width", 0)), height=int(s.get("height", 0)), fps=fps,
                                duration=float(s.get("duration", 0) or 0))
        elif s.get("codec_type") == "audio" and out["audio"] is None:
            out["audio"] = dict(codec=s.get("codec_name"), duration=float(s.get("duration", 0) or 0))
    return out


def parse_spans(stderr):
    """Frozen and black spans from ffmpeg freezedetect/blackdetect log text -> (freeze, black) lists of dicts."""
    freeze = []; start = None
    for line in stderr.splitlines():
        m = re.search(r"freeze_start:\s*([\d.]+)", line)
        if m: start = float(m.group(1)); continue
        m = re.search(r"freeze_duration:\s*([\d.]+)", line)
        if m and start is not None: freeze.append(dict(start=round(start, 2), duration=round(float(m.group(1)), 2))); start = None
    black = [dict(start=round(float(a), 2), end=round(float(b), 2), duration=round(float(c), 2))
             for a, b, c in re.findall(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)", stderr)]
    return freeze, black


def parse_loudness(stderr):
    """Integrated loudness (LUFS), loudness range (LU) and true peak (dBFS) from the ebur128 summary."""
    i = re.findall(r"\bI:\s*(-?[\d.]+)\s*LUFS", stderr); lra = re.findall(r"\bLRA:\s*([\d.]+)\s*LU", stderr)
    pk = re.findall(r"\bPeak:\s*(-?[\d.]+)\s*dBFS", stderr)
    return (float(i[-1]) if i else None, float(lra[-1]) if lra else None, float(pk[-1]) if pk else None)


def frame_stats(gray):
    """(mean, std) of a 2-D uint8/float array of grey values 0-255."""
    import numpy as np
    a = np.asarray(gray, dtype="float64"); return float(a.mean()), float(a.std())


def opening_verdict(mean, std):
    """Frame zero check -> (level, detail). Black or flat frame zero means the video opens on nothing instead of the hook."""
    if mean < 8 and std < 4: return "FAIL", f"frame zero is black (mean brightness {mean:.0f}, contrast {std:.1f}). The video must open on the hook image, not a blank frame."
    if std < 5: return "WARN", f"frame zero is almost one flat colour (contrast {std:.1f}). Check that the hook image is really in frame at time 0."
    return "PASS", f"frame zero has picture content (mean brightness {mean:.0f}, contrast {std:.0f}); LOOK at it to confirm it is the hook"


def first_frame_stats(video, at=0.0):
    """Decode one frame (default the very first) at 96x96 grey with ffmpeg and return (mean, std), or None."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{at:.3f}", "-i", video, "-frames:v", "1", "-vf", "scale=96:96,format=gray", "-f", "rawvideo", "-"], capture_output=True)
    if r.returncode != 0 or len(r.stdout) < 96 * 96: return None
    import numpy as np
    return frame_stats(np.frombuffer(r.stdout[:96 * 96], dtype="uint8"))


def audio_level_checks(levels):
    """Checks on the stem levels measured by engine/audio.py (work/audio_levels.json) -> [(level, name, detail)]."""
    out = []; m = levels.get("music_rms_db_vs_voice"); mt = levels.get("music_target_db", -6.0)
    if m is None: out.append(("WARN", "music level", "no steady music section was measured"))
    else: out.append(("PASS" if abs(m - mt) <= 1.0 else "WARN", "music level", f"{m:+.1f} dB vs gated voice RMS (target {mt:+.1f} dB, measured from the samples)"))
    sr_, st = levels.get("sfx_rms_db_vs_voice"), levels.get("sfx_target_db", -6.0)
    if sr_ is not None: out.append(("PASS" if sr_ <= st + .1 else "WARN", "sfx level", f"{sr_:+.1f} dB vs gated voice RMS (ceiling {st:+.1f} dB)"))
    sp, sl = levels.get("sfx_peak_db_vs_voice_peak"), levels.get("sfx_peak_limit_db", -3.1)
    if sp is not None: out.append(("PASS" if sp <= sl + .1 else "FAIL", "sfx peak", f"{sp:+.1f} dB vs voice peak (limit {sl:+.1f} dB)"))
    out.append(("PASS" if levels.get("ducking") == "none" else "WARN", "ducking", f"{levels.get('ducking', 'unknown')} (music level never follows the speech)"))
    return out


def contact_sheet(video, jpg, duration, portrait, cols=10, rows=4):
    tiles = cols * rows; fps = max(0.1, min(2.0, tiles / max(duration, 1.0)))
    scale = "scale=-2:240" if portrait else "scale=240:-2"
    r = _run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", f"fps={fps:.4f},{scale},tile={cols}x{rows}:padding=4:color=black",
              "-frames:v", "1", "-q:v", "3", jpg])
    return os.path.exists(jpg) and r.returncode == 0


def run_qa(video, report_dir=None, verbose=True):
    """Check a finished MP4. Returns {status: PASS|WARN|FAIL, checks: [...], ...} and writes report + contact sheet."""
    video = os.path.abspath(video); stem = os.path.splitext(os.path.basename(video))[0]
    report_dir = report_dir or os.path.dirname(video); os.makedirs(report_dir, exist_ok=True)
    info = probe(video); checks = []

    def add(level, name, detail): checks.append(dict(level=level, check=name, detail=detail))
    v, a, dur = info["video"], info["audio"], info["duration"]
    if v is None: add("FAIL", "video stream", "no video stream found")
    if a is None: add("FAIL", "audio stream", "no audio stream: the voiceover is missing from the file")
    if v:
        if abs(v["fps"] - 30) > 0.5: add("FAIL", "frame rate", f"{v['fps']:.2f} fps (the engine renders 30 fps)")
        else: add("PASS", "frame rate", f"{v['fps']:.2f} fps")
        if v["width"] % 2 or v["height"] % 2: add("FAIL", "frame size", f"{v['width']}x{v['height']} has an odd dimension; some players reject it")
        else: add("PASS", "frame size", f"{v['width']}x{v['height']} ({'portrait' if v['height'] > v['width'] else 'landscape'})")
    if v and a and v["duration"] and a["duration"]:
        gap = abs(v["duration"] - a["duration"])
        add("FAIL" if gap > 0.25 else "WARN" if gap > 0.1 else "PASS", "audio/video length", f"video {v['duration']:.2f}s, audio {a['duration']:.2f}s (difference {gap:.2f}s)")
    freeze = black = []; lufs = lra = peak = None
    if v:
        ff = first_frame_stats(video)
        if ff is None: add("WARN", "opening frame", "could not decode frame zero")
        else: add(opening_verdict(*ff)[0], "opening frame", opening_verdict(*ff)[1])
        r = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-vf", "freezedetect=n=0.0005:d=0.4,blackdetect=d=0.05:pix_th=0.10", "-an", "-f", "null", "-"])
        freeze, black = parse_spans(r.stderr)
        inner_black = [b for b in black if b["start"] > 0.15 and b["end"] < dur - 0.15]
        if inner_black:
            worst = max(b["duration"] for b in inner_black)
            add("FAIL" if worst > 0.5 else "WARN", "black frames", "; ".join(f"{b['start']:.2f}-{b['end']:.2f}s" for b in inner_black[:6]))
        else: add("PASS", "black frames", "none inside the video")
        total_freeze = sum(f["duration"] for f in freeze)
        if freeze:
            lvl = "FAIL" if dur and total_freeze > 0.25 * dur else "WARN"
            add(lvl, "frozen frames", f"{len(freeze)} span(s) of 0.4s or longer, {total_freeze:.1f}s in total: " + "; ".join(f"{f['start']:.2f}s for {f['duration']:.1f}s" for f in freeze[:6])
                + ". A short hold on the final payoff is normal; anything else means a stuck shot.")
        else: add("PASS", "frozen frames", "none of 0.4s or longer")
    if a:
        r = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
        lufs, lra, peak = parse_loudness(r.stderr)
        if lufs is None: add("WARN", "loudness", "could not be measured")
        else:
            lvl = "PASS" if abs(lufs - TARGET_LUFS) <= 2 else "WARN" if abs(lufs - TARGET_LUFS) <= 6 else "FAIL"
            add(lvl, "loudness", f"{lufs:.1f} LUFS integrated (target {TARGET_LUFS:.0f}), range {lra:.1f} LU" if lra is not None else f"{lufs:.1f} LUFS")
        if peak is not None: add("WARN" if peak > -1.0 else "PASS", "true peak", f"{peak:.1f} dBFS (keep at or below -1.0)")
    levels = None; proj = os.path.dirname(report_dir) if os.path.basename(report_dir) == "out" else None
    lp_ = os.path.join(proj, "work", "audio_levels.json") if proj else None
    if lp_ and os.path.exists(lp_):
        try: levels = json.load(open(lp_, encoding="utf-8"))
        except (OSError, ValueError): levels = None
    if levels:
        for lvl, name, detail in audio_level_checks(levels): add(lvl, name, detail)
    else: add("INFO", "stem levels", "work/audio_levels.json not found, so music/SFX levels were NOT checked against the voice (re-run `engine audio`)")
    add("INFO", "narration captions", "cannot be detected automatically; V12.2 has no caption feature. Confirm on the contact sheet that no subtitle bar appears")
    sheet = os.path.join(report_dir, f"{stem}_qa_sheet.jpg")
    has_sheet = bool(v) and contact_sheet(video, sheet, dur, bool(v and v["height"] > v["width"]))
    add("PASS" if has_sheet else "WARN", "contact sheet", sheet if has_sheet else "could not be created")
    status = "FAIL" if any(c["level"] == "FAIL" for c in checks) else "WARN" if any(c["level"] == "WARN" for c in checks) else "PASS"
    rep = dict(status=status, video=video, duration=dur, info=info, loudness=dict(lufs=lufs, lra=lra, peak=peak), stem_levels=levels, freeze=freeze, black=black,
               checks=checks, contact_sheet=sheet if has_sheet else None,
               note="Automatic checks only. Look at the contact sheet and the video before calling it finished.")
    with open(os.path.join(report_dir, f"{stem}_qa.json"), "w", encoding="utf-8") as fh: json.dump(rep, fh, indent=2)
    if verbose: print_report(rep)
    return rep


def print_report(rep):
    print(f"\nQA {rep['status']}: {os.path.basename(rep['video'])} ({rep['duration']:.1f}s)")
    for c in rep["checks"]: print(f"  [{c['level']:4s}] {c['check']}: {c['detail']}")
    print("  " + rep["note"])


def resolve_target(arg_path):
    """A project folder (latest out/*.mp4) or a direct .mp4 path."""
    if os.path.isfile(arg_path): return arg_path
    found = sorted(glob.glob(os.path.join(arg_path, "out", "*.mp4")), key=os.path.getmtime)
    if not found: raise SystemExit(f"no MP4 found in {arg_path}/out. Run 'final' first, or pass the .mp4 path.")
    return found[-1]
