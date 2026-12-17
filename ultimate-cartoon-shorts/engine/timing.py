"""Script -> sentences, and voiceover -> per-word / per-sentence timing.
Primary: sherpa-onnx Parakeet word timestamps aligned to the script text.
Fallback (no model): energy-based speech detection + syllable-proportional placement snapped to pauses."""
import json, os, re, subprocess, difflib
import numpy as np

# Split after . ! ? … (optionally followed by a closing quote/bracket) and whitespace. The closing
# quote stays with the sentence it closes, so  "Go home." Then she left.  ->  "Go home." / Then she left.
SPLIT = re.compile(r"(?<=[.!?…][\"”’)])\s+|(?<=[.!?…])\s+")
# Title/unit abbreviations that are (almost) always followed by the rest of the same sentence.
ABBR_ALWAYS = re.compile(r"\b(Mr|Mrs|Ms|Dr|St|vs|e\.g|i\.e|Mt)\.$", re.I)
# Abbreviations that only continue the sentence when the next word is lowercase or a number
# ("Martin Luther King Jr. spoke", "in the U.S. last year" vs. "in the U.S. Mia lived").
ABBR_CONTEXT = re.compile(r"\b(U\.S|Jr|Sr|Inc|Co)\.$")
# "No." is the abbreviation of "number" ONLY before a digit ("No. 5 bus"); "...was no." ends a sentence.
ABBR_NUMBER = re.compile(r"\bNo\.$")
# Speech tag that directly follows a closed quote:  he shouted. / Mia whispered softly. / she said quietly.
# (case-insensitive only for the verb; a capitalised subject is required for names)
# V12.1: the subject may also be a determiner phrase ("the boy", "her mother", "a tall man") or a two-word
# capitalised name, and the tag may carry a short trailing clause ("... yelled, and he ran.").
_SUBJ = (r"(?:(?:[Hh]e|[Ss]he|[Tt]hey|[Ii]|[Ww]e|[Ii]t)"
         r"|(?:[Tt]he|[Aa]n?|[Hh]is|[Hh]er|[Tt]heir|[Mm]y|[Oo]ur|[Ii]ts)(?:\s+[\w'’-]+){1,2}"
         r"|[A-Z][\w-]*['’]s\s+[\w'’-]+(?:\s+[\w'’-]+)?"
         r"|[A-Z][\w'’-]*(?:\s+[A-Z][\w'’-]*)?)")
TAG = re.compile(
    r"^" + _SUBJ + r"\s+"
    r"(?i:said|shouted|whispered|asked|cried|yelled|replied|answered|muttered|added|gasped|begged|exclaimed|"
    r"called(?!\s+(?:him|her|them|me|us|it|you)\b))"
    r"(?:,?\s+[\w'’-]+){0,6}[.!?…]*[\"”’)]*$")
CLOSED_QUOTE = re.compile(r"[.!?…,][\"”’']$")


def sentences(text):
    text = text.replace('\r', '')
    out = []
    for para in re.split(r"\n", text):
        para = para.strip()
        if not para or para.startswith('#'): continue
        parts = [s.strip() for s in SPLIT.split(para) if s.strip()]
        merged = []
        for p in parts:
            prev = merged[-1] if merged else ""
            trailing_ellipsis = bool(prev) and re.search(r"(?:\.\.\.|…)[\"”’)]*$", prev) and p[:1].islower()
            abbr = bool(prev) and (ABBR_ALWAYS.search(prev)
                                   or (ABBR_CONTEXT.search(prev) and (p[:1].islower() or p[:1].isdigit()))
                                   or (ABBR_NUMBER.search(prev) and p[:1].isdigit()))
            # Keep a quote and its speech tag together as ONE narration sentence, including quotes that
            # span several sentences:  "Wait. Stop!" he shouted.  ->  "Wait. / Stop!" he shouted.
            quoted_attribution = bool(prev) and CLOSED_QUOTE.search(prev) and TAG.match(p)
            if abbr or trailing_ellipsis or quoted_attribution: merged[-1] += " " + p
            else: merged.append(p)
        out += merged
    return out


def source_fingerprint(script_text, voice_path):
    """md5 of the narration text and the voice file. Stored in timing.json so a changed script or re-recorded voice
    can never be rendered against stale timing (V12.1)."""
    import hashlib
    h = hashlib.md5()
    with open(voice_path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    return dict(script=hashlib.md5(script_text.replace("\r", "").strip().encode("utf-8")).hexdigest(), voice=h.hexdigest())


def engine_version():
    """The render cache/engine version string (VERSION in engine/render.py), read without importing Skia."""
    src = open(os.path.join(os.path.dirname(__file__), "render.py"), encoding="utf-8").read()
    return re.search(r'VERSION = "([^"]+)"', src).group(1)


def find_voice(P):
    """The project's voice file (voice.* or voiceover.*). Lives here (not in render.py) so checks run without Skia."""
    for f in sorted(os.listdir(P)):
        if f.lower().startswith("voice.") or f.lower().startswith("voiceover."): return os.path.join(P, f)
    raise SystemExit("no voice.* file in project folder")


def timing_staleness(P):
    """None if timing.json matches script.txt + the voice file, else a short reason string."""
    tj = os.path.join(P, "timing.json")
    if not os.path.exists(tj): return "timing.json is missing"
    try: T = json.load(open(tj, encoding="utf-8"))
    except (OSError, ValueError): return "timing.json cannot be read"
    src = T.get("source")
    if not src: return "timing.json has no source fingerprint (made by an older engine)"
    try:
        now = source_fingerprint(open(os.path.join(P, "script.txt"), encoding="utf-8").read(), find_voice(P))
    except (OSError, SystemExit): return "script.txt or the voice file is missing"
    if now["script"] != src.get("script"): return "script.txt changed after align"
    if now["voice"] != src.get("voice"): return "the voice file changed after align"
    return None


def norm(w):
    w = w.lower().replace("’", "'")
    w = re.sub(r"[^a-z0-9']+", "", w)
    return w.strip("'")


def words_of(s): return [w for w in (norm(x) for x in s.split()) if w]


def syllables(w):
    w = norm(w)
    if not w: return 1
    if w.isdigit(): return max(1, len(w) * 2)
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith('e') and n > 1 and not w.endswith('le'): n -= 1
    return max(1, n)


def load_audio(path, sr=16000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def speech_mask(x, sr=16000, hop=0.01):
    n = int(sr * hop); m = len(x) // n
    e = np.sqrt(np.mean(x[:m * n].reshape(m, n) ** 2, axis=1) + 1e-12); db = 20 * np.log10(e)
    ref = np.percentile(db, 95); thr = max(ref - 32, np.percentile(db, 10) + 6)
    on = db > thr
    k = int(0.12 / hop)  # close short gaps < 120 ms
    idx = np.where(on)[0]
    if len(idx):
        gaps = np.diff(idx)
        for a, g in zip(idx[:-1], gaps):
            if 1 < g <= k: on[a:a + g] = True
    return on, hop


def find_model():
    cands = [os.environ.get("RM_ASR", ""), os.path.expanduser("~/models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"),
             os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8")]
    for c in cands:
        if c and os.path.exists(os.path.join(c, "encoder.int8.onnx")): return c
    return None


def asr_words(x, sr, model):
    import sherpa_onnx
    rec = sherpa_onnx.OfflineRecognizer.from_transducer(encoder=f"{model}/encoder.int8.onnx", decoder=f"{model}/decoder.int8.onnx",
                                                        joiner=f"{model}/joiner.int8.onnx", tokens=f"{model}/tokens.txt",
                                                        num_threads=max(1, min(8, os.cpu_count() or 2)), model_type="nemo_transducer")
    on, hop = speech_mask(x, sr)
    # chunk at silences, ~20 s per chunk
    cuts = [0]; L = len(x) / sr; t = 0.0
    while t + 24 < L:
        lo, hi = int((t + 16) / hop), int(min(t + 24, L) / hop)
        seg = on[lo:hi]; off = np.where(~seg)[0]
        c_ = (lo + off[len(off) // 2]) * hop if len(off) else (t + 20)
        cuts.append(c_); t = c_
    cuts.append(L); words = []
    for a, b in zip(cuts, cuts[1:]):
        st = rec.create_stream(); st.accept_waveform(sr, x[int(a * sr):int(b * sr)]); rec.decode_stream(st); r = st.result
        cur = None
        for tok, ts in zip(r.tokens, r.timestamps):
            new = tok.startswith(" ") or tok.startswith("▁") or cur is None
            piece = tok.replace("▁", " ").strip()
            if not piece: continue
            if new:
                cur = [piece, a + ts]; words.append(cur)
            else:
                cur[0] += piece
    return [(norm(w), t) for w, t in words if norm(w)]



def fallback_word_times(script_sents, sw, on, hop):
    """Estimate word cues sentence-by-sentence, preferring real pauses at sentence boundaries.

    Speech-active frames are compressed into a continuous index. Expected sentence boundaries
    are based on syllable weight, then moved to nearby detected pauses where possible. Words
    are distributed within their own sentence span, limiting drift across long narrations.
    """
    active = np.where(on)[0]
    if len(active) == 0:
        # Last-resort uniform estimate when audio activity cannot be detected.
        out = [None] * len(sw); total = sum(syllables(w) for _, w in sw) or 1
        cur = 0.0
        for k, (_, w) in enumerate(sw):
            out[k] = cur; cur += max(.12, syllables(w) / total * 1.0)
        return out

    sent_words = [[] for _ in script_sents]
    sent_syl = [0] * len(script_sents)
    for k, (si, word) in enumerate(sw):
        if 0 <= si < len(sent_words):
            sent_words[si].append(k); sent_syl[si] += syllables(word)
    nonempty = [i for i, w in enumerate(sent_words) if w]
    if not nonempty: return [float(active[0] * hop)] * len(sw)

    # Candidate cut positions are beginnings of speech runs after pauses >= 180 ms.
    gap_frames = np.diff(active)
    starts = (np.where(gap_frames >= max(2, int(.18 / hop)))[0] + 1).tolist()
    candidates = [0] + starts + [len(active)]
    pause_bonus = {}
    for ix in starts:
        pause_bonus[ix] = min(.50, (active[ix] - active[ix - 1] - 1) * hop)

    weights = [max(1, sent_syl[i]) for i in nonempty]
    total_weight = sum(weights)
    cuts = [0]
    cumulative = 0
    n = len(nonempty)
    for j in range(1, n):
        cumulative += weights[j - 1]
        target = cumulative / total_weight * len(active)
        remaining = n - j
        lo = cuts[-1] + 1
        hi = len(active) - remaining
        options = [c for c in candidates if lo <= c <= hi]
        if not options:
            cut = int(np.clip(round(target), lo, hi))
        else:
            # A nearby genuine pause wins over a similarly close point inside speech.
            cut = min(options, key=lambda c: abs(c - target) - pause_bonus.get(c, 0.0) * 18.0)
            if abs(cut - target) > max(90, len(active) * .12):
                cut = int(np.clip(round(target), lo, hi))
        cuts.append(cut)
    cuts.append(len(active))

    times = [None] * len(sw)
    for j, si in enumerate(nonempty):
        a, b = cuts[j], cuts[j + 1]
        if b <= a: b = min(len(active), a + 1)
        idxs = sent_words[si]
        sy = [syllables(sw[k][1]) for k in idxs]
        tsum = max(1, sum(sy)); acc = 0
        for k, amount in zip(idxs, sy):
            pos = a + (acc / tsum) * max(0, b - a - 1)
            pos = min(len(active) - 1, max(0, int(round(pos))))
            times[k] = float(active[pos] * hop)
            acc += amount
    # Fill any empty sentence slots defensively, preserving a monotonic word timeline.
    prev = float(active[0] * hop)
    for k in range(len(times)):
        if times[k] is None: times[k] = prev
        else: prev = max(prev, times[k])
    return times

def align(script_sents, audio_path):
    x = load_audio(audio_path); sr = 16000; L = len(x) / sr
    on, hop = speech_mask(x, sr)
    sw = []  # (sentence idx, word)
    for i, s in enumerate(script_sents):
        for w in s.split():
            if norm(w): sw.append((i, w))
    model = find_model(); method = "asr"; times = [None] * len(sw)
    aw = None
    if model:
        try: aw = asr_words(x, sr, model)
        except Exception as e:  # missing/broken sherpa-onnx or model: fall back instead of crashing
            print(f"WARNING: ASR failed ({type(e).__name__}: {e}); using pause-based fallback timing.")
    if aw is not None:
        sm = difflib.SequenceMatcher(a=[norm(w) for _, w in sw], b=[w for w, _ in aw], autojunk=False)
        for blk in sm.get_matching_blocks():
            for k in range(blk.size): times[blk.a + k] = aw[blk.b + k][1]
        matched = sum(t is not None for t in times) / max(1, len(times))
        if matched < 0.35: method = "fallback"; times = [None] * len(sw)
    else:
        method = "fallback"; matched = 0.0
    if method == "fallback":
        # Sentence-level pause anchors reduce cumulative timing drift; word positions remain approximate.
        times = fallback_word_times(script_sents, sw, on, hop)
    # interpolate gaps
    known = [k for k, t in enumerate(times) if t is not None]
    if not known: raise SystemExit("alignment failed: no words found")
    for k in range(len(times)):
        if times[k] is None:
            prev = max([j for j in known if j < k], default=None); nxt = min([j for j in known if j > k], default=None)
            if prev is None: times[k] = max(0.0, times[nxt] - .3 * (nxt - k))
            elif nxt is None: times[k] = times[prev] + .3 * (k - prev)
            else: times[k] = times[prev] + (times[nxt] - times[prev]) * (k - prev) / (nxt - prev)
    for k in range(1, len(times)): times[k] = max(times[k], times[k - 1])
    # sentence spans; end = end of speech run after the last word
    out = []
    for i, s in enumerate(script_sents):
        ks = [k for k, (si, _) in enumerate(sw) if si == i]
        if not ks: continue
        t0 = times[ks[0]]; tl = times[ks[-1]]
        j = int(tl / hop) + 5
        while j < len(on) and on[j]: j += 1
        t1 = min(L, j * hop + .05)
        nxt = times[ks[-1] + 1] if ks[-1] + 1 < len(times) else L
        t1 = max(tl + .15, min(t1, nxt - .02))
        out.append(dict(i=i, text=s, start=round(max(0, t0 - .06), 3), end=round(t1, 3),
                        words=[dict(w=sw[k][1], n=norm(sw[k][1]), t=round(times[k], 3)) for k in ks]))
    if method == "fallback":  # snap sentence starts to speech onsets near the estimate
        # V12.1: an onset may only be used if it keeps the sentence in order and leaves it a sensible length
        # (otherwise a short sentence could snap onto the NEXT sentence's onset and collapse to a few frames).
        prev_start = -1.0
        for s in out:
            j = int(s["start"] / hop); lo = prev_start + .3; hi = s["end"] - .2; best = None
            for d in range(0, 60):
                for jj in (j - d, j + d):
                    cand = jj * hop - .04
                    if 0 < jj < len(on) and on[jj] and not on[jj - 1] and lo <= cand <= hi:
                        best = round(cand, 3); break
                if best is not None: break
            if best is not None: s["start"] = best
            prev_start = s["start"]
    return dict(duration=round(L, 3), method=method, matched=round(matched, 3), sentences=out)
