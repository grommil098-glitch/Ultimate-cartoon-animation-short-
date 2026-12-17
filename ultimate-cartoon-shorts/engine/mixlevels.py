"""Audio level policy (V12.2). Pure NumPy/SciPy: no Skia, no soundfile, no ffmpeg, so it can be tested anywhere.

The policy (taken from the reference skill and implemented here, not just documented):

* NARRATION is never touched. It is placed on the output clock at gain 1.0 (shifted only where a silent
  card inserts a pause) and keeps its original samples. No time-stretch, no normalising, no compression.
* MUSIC sits at MUSIC_DB (-6 dB = 50 %) of the narrator's GATED RMS, measured on the real samples over the
  sections where music is actually playing. There is NO speech-driven ducking. Intentional fades, stops and
  transitions are allowed; they are a deliberate envelope (see music_envelope), not a reaction to speech.
* SFX target SFX_DB (-6 dB = 50 %) or slightly less of the gated voice RMS, and their peak is capped at
  SFX_PEAK_RATIO (70 %) of the voice peak, so no effect can poke out over the narrator.
* The mix is summed, then ONE linear gain (to about -14 LUFS) and a peak limiter are applied downstream
  (engine/audio.py loudness()). Nothing else changes the music-to-voice relationship.
"""
from __future__ import annotations
import numpy as np
from scipy.signal import butter, lfilter

SR = 48000
MUSIC_DB = -6.0        # music gated RMS relative to the voice gated RMS (50 %)
SFX_DB = -6.0          # SFX RMS ceiling relative to the voice gated RMS (50 %; the peak cap usually trims it lower)
SFX_PEAK_RATIO = 0.7   # SFX peak may never exceed 70 % of the voice peak (about -3.1 dB)
FINAL_LUFS = -14.0
FADE_IN_S, FADE_OUT_S = 0.4, 1.2
SFX_ACTIVE_FLOOR = 0.02   # a sample is "active SFX" when its envelope is within about -34 dB of the SFX peak


def to_db(x): return 20.0 * np.log10(max(float(x), 1e-12))


def _lp(x, fc, order=1, sr=SR):
    b, a = butter(order, fc / (sr / 2), "low"); return lfilter(b, a, x)


def _mono_abs(x): return np.abs(x).mean(1) if x.ndim == 2 else np.abs(x)


def speech_gate(voice, sr=SR):
    """Boolean mask of the samples that carry speech (the same gate V12.1 used) and the smoothed envelope."""
    env = _lp(_mono_abs(voice), 6, 1, sr)
    pos = env > 0
    gate = env > np.percentile(env[pos], 40) * .5 if pos.any() else pos
    return gate, env


def rms(x, mask=None):
    sel = x[mask] if mask is not None else x
    return float(np.sqrt(np.mean(sel ** 2))) if sel.size else 0.0


def voice_reference(voice, sr=SR):
    """-> (gated RMS of the voice, gate mask, voice peak). The gated RMS is the reference every other level is locked to."""
    gate, _ = speech_gate(voice, sr)
    v = rms(voice, gate) if gate.any() else 0.1
    return v, gate, float(np.abs(voice).max()) + 1e-9


def assemble_voice(vx, segments, n, sr=SR):
    """Place the decoded voice on the output clock. `segments` = [(voice_a_s, voice_b_s, out_start_s)]. Samples are copied
    unchanged (gain 1.0, no resampling, no filtering): this is the 'voice is never modified' guarantee."""
    voice = np.zeros((n, 2))
    for (a, b, o) in segments:
        seg = vx[int(a * sr):int(b * sr)]; i = int(o * sr)
        if i < 0: seg = seg[-i:]; i = 0
        j = min(i + len(seg), n)
        if i < n: voice[i:j] += seg[:j - i]
    return voice


def music_envelope(n, duration_s, stops=(), sr=SR, fade_in=FADE_IN_S, fade_out=FADE_OUT_S):
    """Deterministic gain envelope for the music (0..1): fade in, fade out at the end, and any INTENTIONAL stops.
    stops: [(t_stop_s, fade_s, t_resume_s | None, resume_fade_s)]. After t_stop the music fades to silence over
    fade_s; if t_resume is given it fades back in over resume_fade_s. This is the only place music level changes."""
    t = np.arange(n) / sr
    env = np.minimum(1.0, t / max(fade_in, 1e-3)) * np.clip((duration_s - .2 - t) / max(fade_out, 1e-3), 0, 1)
    for (t0, fade, t1, fade_up) in stops:
        g = 1.0 - np.clip((t - t0) / max(fade, 1e-3), 0, 1)
        if t1 is not None: g = np.maximum(g, np.clip((t - t1) / max(fade_up, 1e-3), 0, 1))
        env = env * g
    return env


def lock_levels(voice, music, sfx, music_db=MUSIC_DB, sfx_db=SFX_DB, sfx_peak_ratio=SFX_PEAK_RATIO, music_env=None, sr=SR):
    """Scale music and SFX against the voice. The voice array is returned untouched (same object, same samples).

    Returns (voice, music, sfx, report). `report` holds levels measured from the final samples, not from the targets:
      music_rms_db_vs_voice   music RMS over its steady (full-level, active) samples minus the gated voice RMS
      sfx_rms_db_vs_voice     SFX RMS over its active samples minus the gated voice RMS
      sfx_peak_db_vs_voice_peak, sfx_peak_limit_db, sfx_peak_capped, ducking ('none')."""
    vref, gate, vpk = voice_reference(voice, sr)
    n = len(voice)
    music = music[:n]; sfx = sfx[:n]
    if len(music) < n: music = np.pad(music, ((0, n - len(music)), (0, 0)))
    if len(sfx) < n: sfx = np.pad(sfx, ((0, n - len(sfx)), (0, 0)))
    m_act = _mono_abs(music) > 1e-5
    mref = rms(music, m_act) + 1e-9
    music = music * (vref * 10 ** (music_db / 20) / mref)          # ONE static gain; nothing follows the speech
    steady = m_act.copy()
    if music_env is not None:
        music = music * music_env[:n, None]; steady &= music_env[:n] >= .999
    s_env = _mono_abs(sfx); s_pk = float(s_env.max()) if s_env.size else 0.0
    s_act = s_env > SFX_ACTIVE_FLOOR * s_pk if s_pk > 0 else s_env > 0
    sref = rms(sfx, s_act) + 1e-9 if s_pk > 0 else 1.0
    sfx = sfx * (vref * 10 ** (sfx_db / 20) / sref)
    spk = float(np.abs(sfx).max()); capped = False
    if spk > sfx_peak_ratio * vpk: sfx = sfx * (sfx_peak_ratio * vpk / spk); capped = True
    spk = float(np.abs(sfx).max())
    rep = dict(
        voice_gated_rms_dbfs=round(to_db(vref), 2), voice_peak_dbfs=round(to_db(vpk), 2),
        music_target_db=float(music_db), music_rms_db_vs_voice=round(to_db(rms(music, steady)) - to_db(vref), 2) if steady.any() else None,
        music_steady_seconds=round(float(steady.sum()) / sr, 2),
        sfx_target_db=float(sfx_db), sfx_rms_db_vs_voice=round(to_db(rms(sfx, s_act)) - to_db(vref), 2) if s_pk > 0 else None,
        sfx_peak_db_vs_voice_peak=round(to_db(spk) - to_db(vpk), 2) if s_pk > 0 else None,
        sfx_peak_limit_db=round(to_db(sfx_peak_ratio), 2), sfx_peak_capped=capped, ducking="none")
    return voice, music, sfx, rep


def format_report(rep):
    f = lambda k, u="dB": "n/a" if rep.get(k) is None else f"{rep[k]:+.1f} {u}"
    return ("levels measured from the mixed samples (before encoding): "
            f"voice gated RMS {rep['voice_gated_rms_dbfs']:.1f} dBFS (voice untouched) | "
            f"music {f('music_rms_db_vs_voice')} vs voice (target {rep['music_target_db']:+.1f}, steady sections, {rep['music_steady_seconds']:.1f} s) | "
            f"sfx RMS {f('sfx_rms_db_vs_voice')} vs voice (ceiling {rep['sfx_target_db']:+.1f}) | "
            f"sfx peak {f('sfx_peak_db_vs_voice_peak')} vs voice peak (limit {rep['sfx_peak_limit_db']:+.1f}{', capped' if rep['sfx_peak_capped'] else ''}) | "
            f"ducking: {rep['ducking']}")
