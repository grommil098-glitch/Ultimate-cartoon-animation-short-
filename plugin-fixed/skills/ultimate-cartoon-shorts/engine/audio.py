"""Audio: the user's voice (unedited, only shifted for silent cards), an original synthesized music bed,
SFX placed from shot events, a level-locked mix and loudness to -14 LUFS.

V12.2 level policy (engine/mixlevels.py): music at -6 dB (50 %) of the voice's gated RMS, SFX at -6 dB or less with a
70 % voice-peak cap, NO speech-driven ducking, measured levels printed and saved to work/audio_levels.json."""
import json, os, re, subprocess
import numpy as np
from scipy.signal import butter, lfilter, sosfilt
from .mixlevels import (MUSIC_DB, SFX_DB, assemble_voice, lock_levels, music_envelope, format_report, FINAL_LUFS)


def _sf():
    """soundfile is imported only where a WAV is written, so the level maths and mood tables import without it."""
    import soundfile
    return soundfile

SR = 48000
rng = np.random.default_rng(5)


def lp(x, fc, o=2): b, a = butter(o, fc / (SR / 2), 'low'); return lfilter(b, a, x)
def hp(x, fc, o=2): b, a = butter(o, fc / (SR / 2), 'high'); return lfilter(b, a, x)
def bp(x, f1, f2): b, a = butter(2, [f1 / (SR / 2), f2 / (SR / 2)], 'band'); return lfilter(b, a, x)
def hz(n): return 440 * 2 ** ((n - 69) / 12)


def place(buf, x, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i < 0: x = x[-i:]; i = 0
    if x.ndim == 1:
        l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414; x = np.stack([x * l, x * r], 1)
    j = min(i + len(x), len(buf))
    if i < len(buf): buf[i:j] += x[:j - i] * gain


# ---------------------------------------------------------------- instruments
def pluck(f, dur=0.34, amp=0.5, decay=10):
    n = int(dur * SR); t = np.arange(n) / SR; env = np.exp(-t * decay) * (1 - np.exp(-t * 500))
    return amp * env * (np.sin(2 * np.pi * f * t) + .5 * np.sin(4 * np.pi * f * t) + .22 * np.sin(6 * np.pi * f * t) + .1 * np.sin(8 * np.pi * f * t))
def bass(f, dur=0.42, amp=0.6):
    n = int(dur * SR); t = np.arange(n) / SR; env = np.exp(-t * 6) * (1 - np.exp(-t * 300))
    return amp * env * lp(np.sin(2 * np.pi * f * t) + .6 * np.sin(4 * np.pi * f * t) + .25 * np.sin(6 * np.pi * f * t), 900)
def vibes(f, dur=0.9, amp=0.2):
    n = int(dur * SR); t = np.arange(n) / SR; env = np.exp(-t * 4.5) * (1 - np.exp(-t * 900))
    return amp * env * (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 14)) * (1 + .25 * np.sin(2 * np.pi * 5.5 * t))
def pad(freqs, dur, amp=0.05, lo=300, hi=3200, buzz=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for f in freqs:
        for d in (-1.8, 0, 2.1):
            ph = ((f + d) * t) % 1; out += (2 * ph - 1) + buzz * np.sign(np.sin(2 * np.pi * (f + d) * t))
    out = bp(out, lo, hi); env = np.minimum(1, t / .12) * np.minimum(1, (dur - t) / .2) * (1 + .12 * np.sin(2 * np.pi * 5 * t))
    return amp * out * env / len(freqs)
def brush(amp=0.06, dur=0.07):
    n = int(dur * SR); return amp * hp(rng.standard_normal(n), 5500) * np.exp(-np.arange(n) / SR * 55)
def kick(amp=0.4):
    n = int(.22 * SR); t = np.arange(n) / SR; return amp * np.sin(2 * np.pi * (48 + 70 * np.exp(-t * 34)) * t) * np.exp(-t * 15)
def snap(amp=.12):
    n = int(.12 * SR); t = np.arange(n) / SR; return amp * bp(rng.standard_normal(n), 1200, 6000) * np.exp(-t * 40)


# ---------------------------------------------------------------- moods (original progressions)
MOODS = {
    # bpm, chords [(root midi, [chord midi])], bass walk offsets, motifs, pad (lo, hi, buzz), drums
    "mystery": dict(bpm=104, prog=[(45, [57, 60, 64]), (41, [53, 57, 60]), (38, [50, 53, 57]), (40, [52, 56, 59])],
                    walk=[[0, 3, 7, 3], [0, 4, 7, 4], [0, 3, 7, 10], [0, 4, 7, 11]],
                    motifs=[[76, None, 75, 76, None, 72, None, None], [None, 69, None, 72, 71, None, 69, None], [77, None, 76, 74, None, 72, None, 74], [None, 71, 72, None, 76, None, 80, None]],
                    pad=(300, 3200, .5), drums="swing"),
    "upbeat": dict(bpm=112, prog=[(48, [60, 64, 67]), (43, [55, 59, 62]), (45, [57, 60, 64]), (41, [53, 57, 60])],
                   walk=[[0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7]],
                   motifs=[[72, None, 76, None, 79, None, 76, None], [74, None, 79, None, 83, None, 79, 77], [76, None, 72, None, 69, None, 72, None], [77, 76, 74, None, 72, None, None, None]],
                   pad=(400, 4000, .2), drums="pop"),
    "dramatic": dict(bpm=84, prog=[(38, [50, 53, 57]), (46, [58, 62, 65]), (41, [53, 57, 60]), (45, [57, 61, 64])],
                     walk=[[0, 0, 12, 0], [0, 0, 12, 0], [0, 0, 12, 0], [0, 0, 12, 7]],
                     motifs=[[74, None, None, 72, None, None, 69, None], [None, None, 74, None, 77, None, None, None], [72, None, None, 69, None, None, 65, None], [None, None, 73, None, 76, None, 73, None]],
                     pad=(200, 2200, .2), drums="heavy"),
    "calm": dict(bpm=76, prog=[(41, [53, 57, 60, 64]), (43, [55, 59, 62, 65]), (45, [57, 60, 64, 67]), (38, [50, 53, 57, 60])],
                 walk=[[0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7]],
                 motifs=[[72, None, 76, None, 79, None, 76, None], [74, None, 77, None, 81, None, 77, None], [76, None, 79, None, 83, None, 79, None], [72, None, 77, None, 81, None, 77, None]],
                 pad=(250, 2400, .1), drums="none"),
    "tense": dict(bpm=96, prog=[(40, [52, 55, 59]), (40, [52, 55, 60]), (41, [53, 56, 60]), (39, [51, 55, 58])],
                  walk=[[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]],
                  motifs=[[None, 76, None, None, 75, None, None, None], [None, None, 79, None, None, 78, None, None], [None, 77, None, None, 76, None, None, None], [None, None, 75, None, 74, None, 71, None]],
                  pad=(180, 1800, .3), drums="pulse"),
}


# V12.1: moods for the tones Stage 2 promises (funny, bittersweet/emotional, uplifting), plus friendly aliases.
MOODS["playful"] = dict(bpm=124, prog=[(48, [60, 64, 67]), (45, [57, 60, 64]), (41, [53, 57, 60]), (43, [55, 59, 62])],
                        walk=[[0, 12, 7, 12], [0, 12, 7, 12], [0, 12, 5, 7], [0, 12, 7, 11]],
                        motifs=[[79, None, 76, 79, None, 84, None, 79], [None, 77, 81, None, 77, None, 74, None], [76, 79, None, 83, None, 79, 76, None], [None, 72, 74, 76, None, 79, None, None]],
                        pad=(500, 5000, .1), drums="pop")
MOODS["bittersweet"] = dict(bpm=70, prog=[(45, [57, 60, 64]), (41, [53, 57, 60]), (48, [60, 64, 67]), (43, [55, 59, 62])],
                            walk=[[0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7]],
                            motifs=[[76, None, None, 72, None, 69, None, None], [None, 72, None, 69, None, None, 65, None], [72, None, 76, None, None, 79, None, None], [None, 71, None, 74, None, 71, None, None]],
                            pad=(250, 2600, .1), drums="none")
MOODS["uplifting"] = dict(bpm=108, prog=[(48, [60, 64, 67]), (43, [55, 59, 62]), (45, [57, 60, 64]), (41, [53, 57, 60])],
                          walk=[[0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7]],
                          motifs=[[72, None, 76, None, 79, None, 84, None], [74, None, 79, None, 83, None, 86, None], [76, None, 79, None, 84, None, 79, None], [77, None, 81, None, 84, 81, 79, None]],
                          pad=(400, 4200, .15), drums="pop")
MOOD_ALIASES = dict(funny="playful", comedy="playful", humorous="playful", whimsical="playful", sad="bittersweet", emotional="bittersweet",
                    touching="bittersweet", nostalgic="bittersweet", happy="uplifting", hopeful="uplifting", inspiring="uplifting",
                    suspense="tense", suspenseful="tense", scary="tense", thriller="tense", sneaky="mystery", gentle="calm", peaceful="calm", epic="dramatic")


def resolve_mood(mood):
    """-> (mood key, warning or None). An unknown mood used to fall back to 'mystery' silently."""
    if not mood: return "mystery", None
    key = str(mood).strip().lower().replace(" ", "_").replace("-", "_")
    if key in MOODS: return key, None
    if key in MOOD_ALIASES: return MOOD_ALIASES[key], None
    for part in key.split("_"):  # 'uplifting_dramatic' -> first known word
        if part in MOODS or part in MOOD_ALIASES:
            k = part if part in MOODS else MOOD_ALIASES[part]
            return k, f"mood '{mood}' is not a mood name; using '{k}'. Valid: {', '.join(sorted(MOODS))}."
    return "mystery", f"mood '{mood}' is not a mood name; using 'mystery'. Valid: {', '.join(sorted(MOODS))}."


def music_bed(L, mood, mutes):
    mood = resolve_mood(mood)[0]; M = MOODS[mood]; beat = 60 / M["bpm"]; e8 = beat / 2; bar = 4 * beat
    out = np.zeros((int((L + 3) * SR), 2)); t = 0.0; bi = 0
    while t < L:
        sec = (bi // 8) % 6  # arrangement: every 8 bars change texture
        root, ch = M["prog"][bi % 4]; muted = any(a - bar * .5 < t < b - .1 for a, b in mutes)
        if not muted:
            lo, hi, bz = M["pad"]
            place(out, pad([hz(n) for n in ch], bar * .98, 0.05 if sec != 3 else .035, lo, hi, bz), t, 1.0, -0.2)
            if sec != 3:
                for i, off in enumerate(M["walk"][bi % 4]): place(out, bass(hz(root + off), beat * .95, .55), t + i * beat)
            if M["drums"] != "none" and sec not in (0, 3):
                for i in (1, 3): place(out, sum(pluck(hz(n + 12), .2, .16) for n in ch[:3]), t + i * beat, 1.0, 0.25)
            if (bi % 2 == 0 and sec in (1, 2, 4)) or sec == 5:
                mot = M["motifs"][(bi + sec) % 4]
                for i, n in enumerate(mot):
                    if n: place(out, vibes(hz(n), .8, .14), t + i * e8, 1.0, -0.3 + .08 * i)
            d = M["drums"]
            if d != "none" and sec not in (0, 3):
                for i in range(8): place(out, brush(.06 if i % 2 == 0 else .035), t + i * e8 + (0.03 if (i % 2 and d == "swing") else 0), 1.0, 0.3)
                for i in ((0, 2) if d in ("swing", "pop") else (0,) if d == "heavy" else (0, 1, 2, 3)): place(out, kick(.32 if d != "pulse" else .2), t + i * beat)
                if d == "pop":
                    for i in (1, 3): place(out, snap(.1), t + i * beat, 1.0, .1)
        t += bar; bi += 1
    return out


# ---------------------------------------------------------------- SFX
def whoosh(dur=0.5):
    n = int(dur * SR); x = rng.standard_normal(n); out = np.zeros(n); seg = 600
    for i in range(0, n, seg):
        u = i / n; fc = 350 + 5200 * np.sin(np.pi * u) ** 1.3; y = bp(x[i:i + seg], max(fc * .55, 120), min(fc * 1.6, 16000)); out[i:i + len(y)] = y
    return out * np.sin(np.pi * np.arange(n) / n) ** 2 * 1.3
def popfx(f0=340): n = int(.13 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (f0 + 900 * np.exp(-t * 42)) * t) * np.exp(-t * 34) * .6
def thud(big=True):
    n = int(.7 * SR); t = np.arange(n) / SR
    out = np.sin(2 * np.pi * (42 + 95 * np.exp(-t * 26)) * t) * np.exp(-t * 8) + lp(rng.standard_normal(n), 2800) * np.exp(-t * 38) * .7
    if big: out += hp(rng.standard_normal(n), 3500) * np.exp(-t * 7) * .22
    return out * .9
def tick(): n = int(.016 * SR); return hp(rng.standard_normal(n), 2800) * np.exp(-np.arange(n) / SR * 280) * .5
def step(): n = int(.09 * SR); t = np.arange(n) / SR; return lp(rng.standard_normal(n), 1400) * np.exp(-t * 60) * .8 + np.sin(2 * np.pi * 150 * t) * np.exp(-t * 50) * .5
def shutter():
    out = np.zeros(int(.45 * SR)); a = tick() * 2.2; out[:len(a)] += a; k = int(.07 * SR); out[k:k + len(a)] += a
    t = np.arange(len(out)) / SR; out += hp(rng.standard_normal(len(out)), 6000) * np.exp(-t * 12) * .12; return out
def scribble(dur=.42): n = int(dur * SR); t = np.arange(n) / SR; return bp(rng.standard_normal(n), 1400, 5200) * (0.5 + 0.5 * np.sin(2 * np.pi * 13 * t)) * .26
def boom(): n = int(1.6 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * 36 * t) * np.exp(-t * 2.4) * .8 + lp(rng.standard_normal(n), 180) * np.exp(-t * 3) * .4
def ding(): n = int(.9 * SR); t = np.arange(n) / SR; return (np.sin(2 * np.pi * 2637 * t) + .5 * np.sin(2 * np.pi * 3951 * t)) * np.exp(-t * 7) * .25
def paper(): n = int(.35 * SR); t = np.arange(n) / SR; return bp(rng.standard_normal(n), 900, 7000) * np.sin(np.pi * t / .35) ** 2 * .35
def sting():
    out = np.zeros(int(1.8 * SR))
    for n, g in ((45, .3), (57, .25), (64, .22), (68, .18), (72, .15)): out += np.pad(vibes(hz(n), 1.6, g) + pluck(hz(n), 1.6, .2, 4), (0, int(.2 * SR)))[:len(out)]
    return out
def crash(dur=1.5):
    """Collapse: a low rumble that swells, then a bright crash of debris (V12.2: the storyboard's 'collapse' cue)."""
    n = int(dur * SR); t = np.arange(n) / SR
    rumble = lp(rng.standard_normal(n), 160) * np.minimum(1, t / .25) * np.exp(-t * 1.6) * 1.6
    burst = hp(rng.standard_normal(n), 1800) * np.exp(-np.clip(t - .18, 0, None) * 5.5) * (t > .18) * .55
    hit = np.sin(2 * np.pi * (40 + 60 * np.exp(-t * 20)) * t) * np.exp(-t * 6) * .6
    return rumble + burst + hit
def shimmer(dur=0.9):
    """Dramatic transformation: a short rising shimmer with a soft sparkle on top (V12.2)."""
    n = int(dur * SR); t = np.arange(n) / SR; f = 500 + 1500 * (t / dur) ** 1.5
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / dur) ** 1.5 * .35
    spark = hp(rng.standard_normal(n), 6000) * np.sin(np.pi * t / dur) ** 3 * .12
    return tone + spark
SFX = dict(pop=lambda: popfx(rng.uniform(320, 440)), thud=thud, whoosh=lambda: whoosh(.45), tick=tick, shutter=shutter, scribble=scribble,
           boom=boom, ding=ding, paper=paper, step=step, sting=sting, crash=crash, shimmer=shimmer)
# Storyboard vocabulary -> generator name (V12.2). `steps` (a footstep run) is produced from actions/walks, not from this table.
SFX_ALIASES = dict(ting="ding", chime="ding", reveal="ding", click="tick", whoosh_big="whoosh", swoosh="whoosh", impact="thud", hit="thud",
                   collapse="crash", rumble="crash", transform="shimmer", transformation="shimmer", twist="sting", stinger="sting", sting_twist="sting")


def resolve_sfx(name):
    """-> generator key or None. Accepts the generator names and the storyboard aliases."""
    key = str(name or "").strip().lower().replace(" ", "_").replace("-", "_")
    if key in SFX: return key
    return SFX_ALIASES.get(key)


def music_stops(tl, story):
    """Intentional music stops/fades from story.json  "music_cues": [{"shot": 14, "at": "exact word", "fade": 0.5, "resume_shot": 15}]
    -> [(t_stop, fade, t_resume | None, resume_fade)] on the output clock. (This is the ONLY way the music level changes mid-story.)"""
    out = []
    for cue in story.get("music_cues", []) or []:
        sh = tl.shots[int(cue["shot"])]; t0 = tl.cue(sh, cue.get("at"), 0.0); fade = float(cue.get("fade", .5))
        t1 = tl.shots[int(cue["resume_shot"])]["t0"] if cue.get("resume_shot") is not None else None
        out.append((t0, fade, t1, float(cue.get("resume_fade", .6))))
    return out


def build(P, mood=None, music_db=MUSIC_DB, sfx_db=SFX_DB):
    from .render import setup, _G, whip_flags
    from .shots import build as build_shot
    setup(P); tl = _G["tl"]; story = _G["story"]; mood, mood_warn = resolve_mood(mood or story.get("mood", "mystery"))
    if mood_warn: print("WARNING:", mood_warn)
    from .render import voice_path
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", voice_path(P), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    vx = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)
    L = tl.duration; N = int(L * SR) + SR
    voice = assemble_voice(vx, tl.voice_segments(), N, SR)          # samples copied unchanged: the voice is never modified
    mutes = [(s["t0"], s["t1"]) for s in tl.shots if s["silent"] and s["spec"].get("kind") == "title"]
    music = music_bed(L, mood, mutes)[:N]; sfx = np.zeros((N, 2)); whips = whip_flags(tl)
    for (a, b) in mutes: place(sfx, boom(), a, .6)
    for i, s in enumerate(tl.shots):
        if whips[i]: place(sfx, whoosh(.45), s["t1"] - .3, .45, rng.uniform(-.3, .3))
        if s["spec"].get("kind") == "title" and not s["silent"]: place(sfx, boom(), s["t0"], .4)
        shot = build_shot(s, tl, _G["cast"], _G["env"])
        for ev in shot.sfx_events():
            name, t = ev[0], ev[1]; dur = ev[2] if len(ev) > 2 else None; period = ev[3] if len(ev) > 3 else None
            if name == "steps":
                if dur is None: dur = (s["t1"] - s["t0"]) if any(a.walk for a in shot.actors) else 1.1; period = .285
                for k in range(max(1, int(dur / period + 1e-6))): place(sfx, step(), t + .1 + k * period, .35, -.4 + .03 * k)
            elif name == "tick":
                if dur is None: dur = 18 * .07; period = .07
                for k in range(max(1, int(dur / period + 1e-6))): place(sfx, tick(), t + .05 + k * period, .35, .2)
            elif resolve_sfx(name):
                key = resolve_sfx(name); place(sfx, SFX[key](), t, .8 if key != "thud" else 1.0, rng.uniform(-.3, .3))
            else: print(f"WARNING: shot {i}: unknown sound effect '{name}' was skipped. Known: {', '.join(sorted(set(SFX) | set(SFX_ALIASES)))}.")
        if shot.pol: place(sfx, sting(), shot.pol["t"], .5)
    sfx += (lp(rng.standard_normal(N), 400) * 0.003)[:, None]
    # ---- level lock: gated voice RMS is the reference. Music -6 dB, SFX <= -6 dB with a 70 % voice-peak cap. NO ducking.
    env = music_envelope(N, L, music_stops(tl, story), SR)
    voice, music, sfx, rep = lock_levels(voice, music, sfx, music_db, sfx_db, music_env=env, sr=SR)
    mix = voice + music + sfx
    os.makedirs(os.path.join(P, "work"), exist_ok=True); rawp = os.path.join(P, "work", "mix_raw.wav"); sf = _sf()
    sf.write(rawp, mix[:int(L * SR)].astype(np.float32), SR)
    for nm, x in (("voice", voice), ("music", music), ("sfx", sfx)): sf.write(os.path.join(P, "work", f"stem_{nm}.wav"), x[:int(L * SR)].astype(np.float32), SR)
    print(format_report(rep))
    with open(os.path.join(P, "work", "audio_levels.json"), "w", encoding="utf-8") as fh: json.dump(dict(stage="pre-loudness mix", **rep), fh, indent=2)
    return rawp


def loudness(src, dst, target=FINAL_LUFS):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    if not m: raise SystemExit("loudness measurement failed:\n" + r.stderr[-800:])
    js = json.loads(m[-1]); gain = target - float(js["input_i"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.84:level=false", "-ar", str(SR), dst], check=True)
    print(f"loudness: input {js['input_i']} LUFS -> one linear gain {gain:+.1f} dB + peak limiter (no compression, no ducking)"); return dst


def measure_final(path):
    """Integrated loudness and true peak of the finished mix (ffmpeg ebur128) -> dict, or None if it cannot be measured."""
    from .qa import parse_loudness
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    lufs, lra, peak = parse_loudness(r.stderr)
    return None if lufs is None else dict(lufs=lufs, lra=lra, true_peak_dbfs=peak, target_lufs=FINAL_LUFS)


def record_final_levels(P, mixwav):
    """Measure the encoded-ready mix and add it to work/audio_levels.json (written by build)."""
    fin = measure_final(mixwav); jp = os.path.join(P, "work", "audio_levels.json")
    if fin is None: print("final loudness could not be measured"); return None
    data = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else {}
    data["final"] = fin
    with open(jp, "w", encoding="utf-8") as fh: json.dump(data, fh, indent=2)
    print(f"final mix measured: {fin['lufs']:.1f} LUFS integrated (target {FINAL_LUFS:.0f}), true peak {fin['true_peak_dbfs']:.1f} dBFS" if fin["true_peak_dbfs"] is not None else f"final mix measured: {fin['lufs']:.1f} LUFS")
    return fin


def mux(P, title="final"):
    v = os.path.join(P, "work", "video.mp4"); a = os.path.join(P, "work", "mix.wav")
    for need in (v, a):
        if not os.path.exists(need): raise SystemExit(f"STOP: {os.path.relpath(need, P)} is missing. Run render (all shots) and audio first.")
    from .timing import engine_version; VERSION = engine_version()   # V12.2: never pair a video rendered by another engine version (V12.1 and earlier could carry burned-in captions)
    vv = os.path.join(P, "work", "video.version")
    if not os.path.exists(vv) or open(vv).read().strip() != VERSION:
        raise SystemExit(f"STOP: work/video.mp4 was not rendered by this engine version ({VERSION}). Delete work/video.mp4 and run render again; it will not reuse old cached shots.")
    for src in ("story.json", "timing.json"):  # V12.1: refuse to pair an old video/mix with newer story or timing
        sp = os.path.join(P, src)
        if os.path.exists(sp) and os.path.getmtime(sp) > os.path.getmtime(v) + 1:
            raise SystemExit(f"STOP: {src} is newer than work/video.mp4. Re-run render (cached shots are reused) and audio before final.")
        if os.path.exists(sp) and os.path.getmtime(sp) > os.path.getmtime(a) + 1:
            raise SystemExit(f"STOP: {src} is newer than work/mix.wav. Re-run audio before final.")
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_") or "final"; os.makedirs(os.path.join(P, "out"), exist_ok=True)
    try:  # name the file after the video that was actually rendered, not after this command's flags
        wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", v],
                            capture_output=True, text=True, check=True).stdout.strip().split(",")
        vw, vh = int(wh[0]), int(wh[1])
    except Exception:
        vh = 1920 if os.environ.get("RM_FORMAT") == "portrait" else 1080; vw = 1080 if vh == 1920 else 1920
    fit = os.environ.get("RM_FIT") == "1" and vw > vh   # V13.5 portrait-fit: wrap the finished 16:9 video, uncropped, in a 9:16 frame
    if fit: safe += "_portrait_fit"
    elif vh > vw: safe += "_portrait"        # landscape keeps the original names (title.mp4 / title_720p.mp4)
    if min(vw, vh) != 1080: safe += f"_{min(vw, vh)}p"
    out = os.path.join(P, "out", f"{safe}.mp4")
    if fit:
        from .geometry import fit_filter
        flt, fw, fh = fit_filter(vh)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", a, "-filter_complex", flt, "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], check=True)
        print(f"final ({fw}x{fh}, full picture fitted into 9:16) ->", out); return out
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", a, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("final ->", out); return out
