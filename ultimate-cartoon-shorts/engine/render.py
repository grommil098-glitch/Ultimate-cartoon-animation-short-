"""Frame rendering: per-shot MP4 segments in parallel (resumable), contact sheets, concat."""
import hashlib, json, math, os, random, re, subprocess, sys, time
import numpy as np
try:
    import skia
except Exception as exc:
    raise SystemExit(
        "ERROR: Skia-Python is required by the cartoon renderer but could not be imported.\n"
        "Run 'bash scripts/setup.sh' from the project folder, then 'python3 scripts/check_dependencies.py'.\n"
        f"Import detail: {exc}"
    ) from None
from .kit import *
from .timeline import Timeline, srange
from .timing import load_audio
from . import shots as SH
from .sets import SETS

_G = {}


class Env:
    """Voice loudness on the output clock -> mouth shapes (open/mid/closed held 3 frames).

    The cached track (work/mouth.json) is keyed on the voice file's contents, the timeline's voice
    layout and the frame count, so a re-recorded voice or an edited timeline can never reuse a stale
    lip-sync track. Old list-format caches from V10 are ignored and rebuilt."""
    @staticmethod
    def cache_key(tl, voice_path):
        h = hashlib.md5()
        with open(voice_path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
        h.update(json.dumps([[round(a, 4), round(b, 4), round(o, 4)] for (a, b, o) in tl.voice_segments()] + [tl.total_frames, FPS]).encode())
        return h.hexdigest()

    def __init__(self, tl, voice_path, cache=None):
        key = self.cache_key(tl, voice_path) if cache else None
        if cache and os.path.exists(cache):
            try: data = json.load(open(cache))
            except (OSError, ValueError): data = None
            if isinstance(data, dict) and data.get("key") == key and isinstance(data.get("track"), list) and len(data["track"]) == tl.total_frames:
                self.track = data["track"]; return
        x = load_audio(voice_path, 16000); sr = 16000; N = tl.total_frames; hop = sr / FPS
        rms = np.zeros(N)
        for (a, b, o) in tl.voice_segments():
            seg = x[int(a * sr):int(b * sr)]; f0 = int(round(o * FPS)); n = int(len(seg) / hop)
            for i in range(n):
                f = f0 + i
                if 0 <= f < N: rms[f] = np.sqrt(np.mean(seg[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-12)
        m = np.percentile(rms[rms > 0], 97) if (rms > 0).any() else 1.0; out = []; cur = 'closed'; held = 3
        for v in rms:
            tgt = 'open' if v > .45 * m else 'mid' if v > .14 * m else 'closed'
            if tgt != cur and held >= 3: cur = tgt; held = 0
            held += 1; out.append(cur)
        self.track = out
        if cache:
            json.dump({"key": key, "track": out}, open(cache + ".tmp", "w")); os.replace(cache + ".tmp", cache)

    def mouth(self, t):
        f = int(round(t * FPS)); return self.track[f] if 0 <= f < len(self.track) else 'closed'



_NEG = re.compile(r"\b(?:no|not|never|without|avoid|exclude|excluding|instead of|rather than|must not|do not|don't)\b[^.;\n]*", re.I)
_IDIOM = re.compile(r"\b(?:brought|bring|took|take|came|come|went|go|going|coming|heading|headed|walked|ran|raced|hurried|drove|flew)\s+(?:back\s+)?home\b|\bhouse of cards\b|\bhome run\b|\bhomeland\b|\bhouse (?:rules|party|band)\b", re.I)


def _range(sh):
    raw = sh.get("s")
    if raw is None: return None
    return (raw, raw) if isinstance(raw, int) else (raw[0], raw[-1])


def check_location_against_narration(shots, timing):
    """Return (errors, warnings). Errors are only the unambiguous school/cafe mismatches; fuzzier
    home/office/idiom heuristics are warnings. A shot may set "location_ok": true to silence all of them
    (use it when you have checked the narration and the chosen set really is right)."""
    by_id = {item.get("i"): item.get("text", "") for item in timing.get("sentences", [])}
    errors, warns = [], []
    for i, sh in enumerate(shots):
        kind = sh.get("kind", "wide")
        if kind not in ("wide", "dialogue", "walk", "closeup") or sh.get("location_ok"): continue
        r = _range(sh)
        if r is None: continue
        spoken = " ".join(by_id.get(n, "") for n in range(r[0], r[1] + 1)).lower()
        place = sh.get("set", "")
        # Negated clauses ("no classroom desks") describe what must NOT appear; do not read them as the scene.
        visual = _NEG.sub(" ", str(sh.get("visual_intent", "")).lower())
        outside_school = re.search(r"\b(?:outside|in front of|at the (?:front )?gate of|leaving|left|exited|out of)\s+(?:(?:the|a|her|his|their)\s+)?(?:school|classroom)\b|\bschool gate\b|\bschoolyard\b|\bplayground\b", spoken)
        classroom = re.search(r"\b(?:classroom|schoolroom|school hall|school hallway|school corridor|his desk|her desk|chalkboard|blackboard)\b", spoken)
        school_any = re.search(r"\bschool\b", spoken)
        ok_school = ("classroom", "school", "school_exterior")
        if outside_school and place != "school_exterior":
            errors.append(f"shot {i} narration puts the action outside the school but set='{place}'. Use school_exterior.")
        elif classroom and not outside_school and place not in ("classroom", "school"):
            errors.append(f"shot {i} narration names a classroom but set='{place}'. Use classroom/school.")
        elif school_any and not classroom and not outside_school and place not in ok_school:
            warns.append(f"shot {i} narration mentions 'school' but set='{place}'. Check it; add \"location_ok\": true if intended (e.g. a metaphor or school bus on a street).")
        if re.search(r"\b(?:school|classroom|schoolyard)\b", visual) and place not in (*ok_school, "bedroom_window", "bedroom"):
            errors.append(f"shot {i} visual_intent describes a school but set='{place}'.")
        if re.search(r"\b(?:at|in|inside|into|to)\s+(?:(?:the|a)\s+)?(?:cafe|café|coffee shop|diner)\b", spoken) and (place != "street" or str(sh.get("shop", "")).upper() != "CAFE"):
            errors.append(f"shot {i} narration names a cafe but set/shop is not a cafe storefront. Use set='street' and shop='CAFE'.")
        new_places = [
            (r"\b(?:bedroom window|from (?:his|her|their) bedroom window)\b", ("bedroom_window", "bedroom", "home"), "bedroom_window"),
            (r"\b(?:space station|orbital station|inside (?:the )?spacecraft|inside (?:the )?spaceship)\b", ("space_station", "space", "orbital_station"), "space_station"),
            (r"\b(?:farmhouse|farmyard|on the farm|at the farm|in the barn|inside the barn)\b", ("farm", "barn"), "farm"),
            (r"\b(?:at|in|inside|to) (?:the )?(?:hospital|clinic|ward|patient room)\b", ("hospital", "clinic"), "hospital"),
            (r"\b(?:at|in|inside|down) (?:the )?(?:supermarket|grocery store|supermarket aisle)\b", ("supermarket", "grocery_store"), "supermarket"),
        ]
        for pattern, valid_sets, expected in new_places:
            if re.search(pattern, spoken) and place not in valid_sets:
                errors.append(f"shot {i} narration names a {expected.replace('_', ' ')} location but set='{place}'. Use set='{expected}'.")
        clean = _IDIOM.sub(" ", spoken)
        if re.search(r"\b(?:at|in|inside|into|to|from)\s+(?:(?:the|a|her|his|their|my|our)\s+)?(?:home|house|living room|bedroom|kitchen)\b", clean) and place not in ("home", "bedroom", "bedroom_window"):
            warns.append(f"shot {i} narration seems to be at a home but set='{place}'. Use home/bedroom, split the sentence, or add \"location_ok\": true.")
        if re.search(r"\b(?:at|in|inside|into|to)\s+(?:(?:the|a|her|his|their|my|our)\s+)?office\b(?!\s+(?:building|tower|block|park))", clean) and place != "office":
            warns.append(f"shot {i} narration seems to be in an office but set='{place}'. Use office, split the sentence, or add \"location_ok\": true.")
    return errors, warns


def validate_location_against_narration(shots, timing):
    """Catch obvious narration/location mismatches before a costly render; raises on errors, returns warnings."""
    errors, warns = check_location_against_narration(shots, timing)
    if errors: raise SystemExit("\n".join(errors))
    return warns


def apply_portrait_overrides(story):
    """A shot may carry  "portrait": {...}  with keys that replace the same keys of the shot ONLY in
    --format portrait (typically "chars", "cam", "props"); in landscape the block is ignored. Use it when
    a landscape composition cannot fit the 9:16 crop, e.g. a set whose key object sits at the far right."""
    for i, sh in enumerate(story.get("shots", [])):
        ov = sh.pop("portrait", None)
        if ov is None: continue
        if not isinstance(ov, dict): raise SystemExit(f"shot {i}: \"portrait\" must be an object of keys to override.")
        if RM_FORMAT == "portrait": sh.update(ov)


def portrait_staging_warnings(story):
    """In portrait the camera shows only x = VIEW_LEFT..VIEW_LEFT+VIEW_W of the 1920-wide design canvas
    (about 656-1264). Explicit landscape positions are NOT re-staged automatically, so a character at
    x=420 or an action ending at x=1390 is cut off or invisible. Warn before an expensive render."""
    if RM_FORMAT != "portrait": return []
    warns = []
    def crop_for(sh):
        """Design-x interval that stays visible for the whole shot given its camera (focus/zoom keyframes)."""
        base = (VIEW_LEFT, VIEW_LEFT + VIEW_W); cam = sh.get("cam") or {}
        try:
            fo = cam.get("focus") or [[960, 545], [960, 545]]; zo = cam.get("zoom") or [1.0, 1.0]
            fo = [fo, fo] if fo and not isinstance(fo[0], (list, tuple)) else fo
            zo = [zo, zo] if isinstance(zo, (int, float)) else zo
            los = [float(f[0]) - VIEW_W / (2 * float(z)) for f, z in zip(fo, zo)]; his = [float(f[0]) + VIEW_W / (2 * float(z)) for f, z in zip(fo, zo)]
            lo_, hi_ = max(los), min(his)
            return (lo_, hi_) if hi_ > lo_ else base
        except (TypeError, ValueError, IndexError, KeyError): return base
    lo, hi = VIEW_LEFT, VIEW_LEFT + VIEW_W
    def check(where, x, half, what):
        if x + half < lo or x - half > hi:
            warns.append(f"{where}: {what} x={x:g} is completely outside the 9:16 crop (visible x {lo:.0f}-{hi:.0f}). Use x between {lo + half:.0f} and {hi - half:.0f}, or omit x for portrait auto-staging.")
        elif x - half < lo or x + half > hi:
            warns.append(f"{where}: {what} x={x:g} is partly cut off by the 9:16 crop (visible x {lo:.0f}-{hi:.0f}). Use x between {lo + half:.0f} and {hi - half:.0f}.")
    for i, sh in enumerate(story.get("shots", [])):
        lo, hi = crop_for(sh)
        for d in sh.get("chars", []):
            half = 70 * float(d.get("s", 1.0)); cid = d.get("id", "?"); where = f"shot {i} actor '{cid}'"
            moves_in = False
            for a in d.get("actions", []):
                dest = a.get("to") if isinstance(a.get("to"), dict) else {}
                ex = a.get("to_x", dest.get("x"))
                if ex is not None and a.get("type") in ("run", "walk_to", "move_to", "step_back") and lo <= float(ex) <= hi: moves_in = True
            if d.get("x") is not None:
                x0 = float(d["x"])
                # an actor that starts completely off-screen and moves into the crop is a deliberate entrance
                if not (moves_in and (x0 + half < lo or x0 - half > hi)): check(where, x0, half, "position")
            for a in d.get("actions", []):
                dest = a.get("to") if isinstance(a.get("to"), dict) else {}
                ex = a.get("to_x", dest.get("x"))
                if ex is not None and a.get("type") in ("run", "walk_to", "move_to", "step_back"): check(where, float(ex), half, f"{a['type']} destination")
            w = d.get("walk")
            if w and (min(w) < lo or max(w) > hi):
                warns.append(f"{where}: walk range {w[0]:g}->{w[1]:g} extends outside the 9:16 crop (visible x {lo:.0f}-{hi:.0f}); the character will only be on screen for part of the shot. Set walk to a range inside the crop.")
    return warns


def load_project(P):
    from .props import load_project_props; load_project_props(P)   # project-local props (props_custom.py), also in spawn workers
    from .sets import load_project_sets; load_project_sets(P)       # V13.5: project-local sets (sets_custom.py), also in spawn workers
    story = json.load(open(os.path.join(P, "story.json"), encoding="utf-8"))
    timing = json.load(open(os.path.join(P, "timing.json"), encoding="utf-8"))
    apply_portrait_overrides(story)
    # V12.2: removed/renamed keys and the new ambient / sfx / music_cues keys fail early, with a message that says how to fix them.
    from . import workflow as WF
    from .audio import resolve_sfx
    v122_errors = WF.validate_removed_features(story) + WF.validate_ambient(story) + WF.validate_audio_cues(story, lambda n: bool(resolve_sfx(n)))
    if v122_errors: raise SystemExit("\n".join(v122_errors))
    # Fail early if any line is missing, duplicated or placed out of order.
    cursor = 0
    for i, sh in enumerate(story.get("shots", [])):
        rr = srange(sh)
        if rr is None: continue
        if rr[0] != cursor or rr[1] < rr[0]:
            raise SystemExit(f"shot {i} covers sentence range {rr}, expected to begin at sentence {cursor}. Fix story.json so every narration sentence is covered exactly once, in order.")
        cursor = rr[1] + 1
    expected_count = len(timing.get("sentences", []))
    if cursor != expected_count:
        raise SystemExit(f"story.json covers {cursor} narration sentences, but timing.json contains {expected_count}. Add or correct the missing shot ranges before rendering.")
    tl = Timeline(story, timing)
    cast = {k: make_look(v) for k, v in story.get("cast", {}).items()}
    from .props import ICONS, canonical_prop
    from .actor_motion import validate_actor_actions
    action_errors = validate_actor_actions(story, timing)
    from .camera import validate_camera
    action_errors += validate_camera(story, timing)
    from .carry import validate_carry
    action_errors += validate_carry(story, timing)   # V13.7: optional prop carry field
    if action_errors: raise SystemExit("\n".join(action_errors))
    by_id = {item.get("i"): item.get("text", "") for item in timing.get("sentences", [])}
    for i, sh in enumerate(story["shots"]):  # validate cast ids, locations, props and visual intent before drawing
        if sh.get("s") is not None and not str(sh.get("visual_intent", "")).strip():
            raise SystemExit(f"shot {i} is missing visual_intent. Describe the exact setting, action, must-show details and must-not-show details before rendering.")
        ids = [d.get("id") for d in sh.get("chars", [])] + [sh.get("who")] + [sh.get(s, {}).get("who") for s in ("left", "right")]
        for cid in ids:
            if cid and cid not in cast: raise SystemExit(f"shot {i} uses unknown cast id '{cid}'. Cast: {', '.join(cast)}")
        # Validate every explicitly named world prop before rendering; misspellings are reported early.
        named_props = [(f"prop {pi}", prop.get("icon", "")) for pi, prop in enumerate(sh.get("props", []))]
        named_props += [(f"icon {pi}", item.get("name", "")) for pi, item in enumerate(sh.get("icons", []))]
        if sh.get("icon"): named_props.append(("main icon", sh.get("icon")))
        if isinstance(sh.get("compare"), dict) and sh["compare"].get("icon"):
            named_props.append(("comparison icon", sh["compare"]["icon"]))
        actual_props = set()
        for label_, name_ in named_props:
            icon = canonical_prop(name_)
            if icon not in ICONS:
                raise SystemExit(f"shot {i} {label_}: unknown object '{name_}'. V9 supports: {', '.join(sorted(ICONS))}. Add a real prop drawing instead of substituting an unrelated object.")
            actual_props.add(icon)
        built_in_props = {"hospital_bed"} if sh.get("set") in ("hospital", "clinic") else set()
        required = {canonical_prop(x) for x in sh.get("required_props", [])}
        for required_icon in sorted(required - actual_props - built_in_props):
            raise SystemExit(f"shot {i}: required_props includes '{required_icon}', but that object is not drawn in this shot. Add it to props/icons; V9 will not silently replace a required object.")
        # Literal lock for the newly added high-value objects. This catches a narration mentioning a
        # rocket while the storyboard only contains a generic icon or an unrelated vehicle.
        object_terms = {
            "rocket": (r"\brocket(?:ship)?s?\b",),
            "spaceship": (r"\bspace ?ship(?:s)?\b", r"\bspacecraft\b", r"\bufo\b"),
            "chicken": (r"\bchickens?\b", r"\bhens?\b"),
            "water_bottle": (r"\bwater bottles?\b",),
            "backpack": (r"\bbackpacks?\b",),
            "school_bus": (r"\bschool buses\b", r"\bschool bus\b"),
            "hospital_bed": (r"\bhospital beds?\b",),
            "pig": (r"\bpigs?\b", r"\bpiglets?\b", r"\bhogs?\b"),
        }
        from .props import CUSTOM_PATTERNS as _custom_patterns; object_terms.update(_custom_patterns)
        if story.get("strict_object_match", True):
            rr = _range(sh)
            spoken = " ".join(by_id.get(n, "") for n in range(rr[0], rr[1] + 1)).lower() if rr else ""
            overrides = {canonical_prop(x) for x in story.get("object_match_overrides", [])}
            visible_props = actual_props | built_in_props
            for obj, patterns in object_terms.items():
                if obj not in overrides and any(re.search(pattern, spoken) for pattern in patterns) and obj not in visible_props:
                    raise SystemExit(f"shot {i}: narration explicitly mentions '{obj.replace('_', ' ')}' but this shot does not draw that exact object. Add props with icon='{obj}' (or an equivalent icon entry). Do not substitute another object.")
        kind = sh.get("kind", "wide")
        if kind in ("wide", "dialogue", "walk", "closeup"):
            place = sh.get("set")
            if not place:
                raise SystemExit(f"shot {i} ({kind}) has no explicit 'set'. Add the exact location; implicit office/street defaults are disabled to prevent wrong backgrounds.")
            if place not in SETS:
                raise SystemExit(f"shot {i} uses unsupported set '{place}'. Available sets: {', '.join(sorted(SETS))}. Add a matching set instead of substituting an unrelated location.")
        elif kind == "crowd" and sh.get("set") and sh["set"] not in SETS:
            raise SystemExit(f"shot {i} uses unsupported crowd set '{sh['set']}'. Available sets: {', '.join(sorted(SETS))}")
    tl.warn.extend(validate_location_against_narration(story["shots"], timing))
    tl.warn.extend(portrait_staging_warnings(story))
    tl.warn.extend(WF.narration_text_warnings(story, timing))
    tl.warn.extend(WF.hook_warnings(story))
    tl.warn.extend(WF.cast_warnings(story, POSES, EMOTIONS))
    tl.warn.extend(WF.look_similarity_warnings(story.get("cast", {})))   # V12.3: near-identical outfits are flagged in the plan
    return story, tl, cast


def voice_path(P):
    from .timing import find_voice
    return find_voice(P)


def setup(P):
    if _G.get("P") == P: return
    story, tl, cast = load_project(P); os.makedirs(os.path.join(P, "work"), exist_ok=True)
    env = Env(tl, voice_path(P), os.path.join(P, "work", "mouth.json"))
    _G.update(P=P, story=story, tl=tl, cast=cast, env=env)


WORLD = ("wide", "dialogue", "walk", "closeup", "skyline", "crowd", "map")
DEFAULT_SET = dict(wide="office", dialogue="office", walk="street", closeup="office", skyline="skyline", crowd="void", map="map")


def whip_flags(tl):
    """Whip pans only on a change of place between two world shots (or into/out of a map or skyline).
    Graphics shots (icon, list, counter, chart, versus, table, title) hard-cut. "whip": true/false overrides."""
    out = []
    for i, s in enumerate(tl.shots):
        sp = s["spec"]; n = tl.shots[i + 1]["spec"] if i + 1 < len(tl.shots) else None; auto = False
        if n and sp.get("kind", "wide") in WORLD and n.get("kind", "wide") in WORLD:
            a = sp.get("set", DEFAULT_SET[sp.get("kind", "wide")]); b = n.get("set", DEFAULT_SET[n.get("kind", "wide")])
            auto = a != b or "map" in (sp.get("kind"), n.get("kind")) or "skyline" in (sp.get("kind"), n.get("kind"))
        out.append(bool(sp.get("whip", auto)) and not sp.get("polaroid"))
    return out


class Frame:
    """Per-shot frame buffers: the main frame plus scratch buffers for the light and glow maps."""
    def __init__(self):
        self.buf, self.surf = np_surface(); self.mbuf, self.msurf = np_surface(); self.gbuf, self.gsurf = np_surface()
        self.frozen = None; self.hero = None

    def image(self): return np_image(self.buf.copy())


def _cam(c, z, fx, fy, rot, dx=0.0, dy=0.0):
    c.save(); c.scale(OS, OS); c.translate(VIEW_W / 2 + dx, H / 2 + dy); c.scale(z, z); c.rotate(rot); c.translate(-fx, -fy)


def draw_frame(shot, fr_, f, whip_in, whip_out):
    """Draw frame f of a shot into fr_.buf (HxWx4 uint8, native skia order)."""
    c = fr_.surf.getCanvas(); t = f / FPS; u = (f - shot.f0) / max(shot.f1 - shot.f0 - 1, 1)
    z, fx, fy, rot = shot.camera(u); wx = sig = 0
    shot.cur_t, shot.cur_u = t, u
    ex, ey, er = shot.camera_extra(t); rot += er
    if whip_out and shot.f1 - f <= 5: wx = -((6 - (shot.f1 - f)) ** 2) * 34; sig = (6 - (shot.f1 - f)) * 16
    if whip_in and f - shot.f0 < 4: wx = (4 - (f - shot.f0)) ** 2 * 52; sig = (4 - (f - shot.f0)) * 18
    shx = shy = 0
    for st in shot.shakes:
        if st <= t < st + .35: d = 1 - (t - st) / .35; shx += 16 * d * math.sin(t * 90); shy += 12 * d * math.cos(t * 77)
    pol = shot.pol
    if pol and t >= pol["t"] and fr_.frozen is not None:
        img = fr_.frozen
    else:
        dx, dy = wx + shx + ex, shy + ey
        c.clear(C((0, 0, 0))); _cam(c, z, fx, fy, rot, dx, dy); shot.world(c, t); c.restore()
        if shot.mask is not None:
            mc = fr_.msurf.getCanvas(); mc.clear(C((255, 255, 255))); _cam(mc, z, fx, fy, rot, dx, dy); mc.drawImage(shot.mask, -SH.PADX, -SH.PADY, LINEAR); mc.restore()
            multiply_into(fr_.buf, fr_.mbuf)
        if shot.glow is not None:
            gc = fr_.gsurf.getCanvas(); gc.clear(C((0, 0, 0))); _cam(gc, z, fx, fy, rot, dx, dy); gc.drawImage(shot.glow, -SH.PADX, -SH.PADY, LINEAR); gc.restore()
            add_into(fr_.buf, fr_.gbuf)
        _cam(c, z, fx, fy, rot, dx, dy); shot.over(c, t); c.restore()
        if not shot.card: finish(fr_.buf, bloom=.4, vig=shot.vig)
        c.save(); c.scale(OS, OS); c.translate(-VIEW_LEFT, 0); shot.screen(c, t); c.restore(); img = None
        if pol and t >= pol["t"]:
            fr_.frozen = fr_.image(); a = shot.actor(pol.get("who"))
            fr_.hero = ((a.head[0] - fx) * z + W / 2, (a.head[1] + 60 - fy) * z + H / 2) if a else (W / 2, H / 2)
            img = fr_.frozen
    if img is not None:
        c.clear(C((12, 12, 22))); k = ease_out((t - pol["t"]) / .32)
        c.save(); c.scale(OS, OS); c.translate(VIEW_W / 2, H / 2 - 56 * k); c.rotate(-4.0 * k); sc = 1 - .33 * k; c.scale(sc, sc)
        half_w = VIEW_W / 2 if RM_FORMAT == "portrait" else W / 2
        # Preserve the entire already-rendered frame inside the final payoff card.
        for i, a_ in enumerate((40, 30, 22)):
            o = 14 + i * 10; c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-half_w - 44 + o, -H / 2 - 44 + o, half_w + 44 + o, H / 2 + 170 + o), 12, 12), fp((0, 0, 0), a_))
        c.drawRect(skia.Rect(-half_w - 44, -H / 2 - 44, half_w + 44, H / 2 + 170), fp('#F7F2E6'))
        c.drawImageRect(img, skia.Rect(-half_w, -H / 2, half_w, H / 2), LINEAR)
        c.drawRect(skia.Rect(-half_w, -H / 2, half_w, H / 2), ink(4, INK, 160))
        hx_, hy_ = fr_.hero; hx_ -= W / 2; hy_ -= H / 2
        # V13.5: the red circle that used to be drawn around the hero here was removed on request; the polaroid picture effect is unchanged.
        c.restore(); fl = max(0, 1 - (t - pol["t"]) / .22)
        if fl > 0: c.drawRect(skia.Rect(0, 0, OW, OH), fp('#FFFFFF', 255 * fl))
    if sig > 0: hblur(fr_.buf, sig)
    fr_.buf[..., 3] = 255


def seg_hash(tl, i, whips, env=None):
    """Cache key of one rendered segment. It must cover EVERYTHING that changes the shot's pixels:
    the shot spec, its frame/time span, the cast looks, the story-level ambient setting, the word timings of its
    sentences (they place cues) and the lip-sync track slice. VERSION is part of the key and of the cache folder
    name, so frames rendered by an older engine (V12.1 and earlier, which could carry burned-in narration
    captions) can never be reused. (V10 only hashed the spec and frame span, so editing the cast silently reused stale frames.)"""
    s = tl.shots[i]; prev = whips[i - 1] if i else False
    words = [[tl.S[n].get("text", ""), [(w.get("w"), w.get("t")) for w in tl.S[n].get("words", [])]] for n in s["sents"] if n in tl.S]
    mouth = hashlib.md5("".join(m[0] for m in env.track[s["f0"]:s["f1"]]).encode()).hexdigest() if env is not None else ""
    h = json.dumps(["pol-noring" if (s["spec"] or {}).get("polaroid") else "", s["spec"], s["f0"], s["f1"], round(s["t0"], 4), round(s["t1"], 4), whips[i], prev, VERSION, RM_FORMAT, RES,
                    tl.story.get("cast", {}), tl.story.get("ambient"), tl.lead, words, mouth], sort_keys=True, default=str)
    return hashlib.md5(h.encode()).hexdigest()[:12]


VERSION = "v13-7.0"
SEGS = ("segs_v12_2_portrait" if RES == 1080 else f"segs_v12_2_portrait{RES}") if RM_FORMAT == "portrait" else ("segs_v12_2" if RES == 1080 else f"segs_v12_2_{RES}")


def render_shot(args):
    P, i = args; setup(P); tl = _G["tl"]; whips = whip_flags(tl); out = os.path.join(P, "work", SEGS, f"{i:04d}.mp4")
    h = seg_hash(tl, i, whips, _G["env"]); stamp_f = out + ".ok"
    if os.path.exists(out) and os.path.exists(stamp_f) and open(stamp_f).read() == h: return i, "cached", 0.0
    t_start = time.time(); shot = SH.build(tl.shots[i], tl, _G["cast"], _G["env"]); fr_ = Frame()
    tmp = out + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", PIX_FMT, "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-threads", "2", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for f in range(shot.f0, shot.f1):
        draw_frame(shot, fr_, f, i > 0 and whips[i - 1], whips[i])
        p.stdin.write(fr_.buf.data)
    p.stdin.close()
    if p.wait() != 0: raise RuntimeError(f"ffmpeg failed on shot {i}")
    os.replace(tmp, out); open(stamp_f, "w").write(h)
    return i, "rendered", time.time() - t_start


def default_jobs():
    """Worker count that respects the real CPU quota (cgroup / affinity) and memory (about 0.7 GB per worker),
    so a small free sandbox is never flooded with processes (V12.1; os.cpu_count() reports the host's cores)."""
    try: n = len(os.sched_getaffinity(0))
    except AttributeError: n = os.cpu_count() or 1
    try:
        q, p = open("/sys/fs/cgroup/cpu.max").read().split()[:2]
        if q != "max": n = min(n, max(1, int(int(q) / int(p))))
    except (OSError, ValueError): pass
    try:
        avail = next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemAvailable:")) / 1048576.0
        n = min(n, max(1, int(avail / 0.7)))
    except (OSError, ValueError, StopIteration): pass
    return max(1, n - (0 if n <= 2 else 1))


def stale_cache_dirs(P):
    """Cached segment folders written by an older engine (V12.1 and earlier). They are never reused: V12.2 caches live in segs_v12_2*."""
    w = os.path.join(P, "work")
    if not os.path.isdir(w): return []
    return sorted(d for d in os.listdir(w) if d.startswith("segs") and not d.startswith("segs_v12_2") and os.path.isdir(os.path.join(w, d)))


def render_all(P, jobs=None, only=None):
    setup(P); tl = _G["tl"]; os.makedirs(os.path.join(P, "work", SEGS), exist_ok=True)
    old_ = stale_cache_dirs(P)
    if old_: print(f"note: ignoring cached segments from an older engine ({', '.join(old_)}); V12.2 renders into {SEGS}. Delete the old folders to free disk space.")
    idx = list(range(len(tl.shots))) if only is None else only
    idx.sort(key=lambda i: -(tl.shots[i]["f1"] - tl.shots[i]["f0"]))  # longest first balances the pool
    jobs = jobs or default_jobs()
    t0 = time.time(); done = 0; frames = sum(tl.shots[i]["f1"] - tl.shots[i]["f0"] for i in idx); fdone = 0
    if jobs == 1:
        it = (render_shot((P, i)) for i in idx)
    else:
        import multiprocessing as mp
        pool = mp.get_context("spawn").Pool(jobs); it = pool.imap_unordered(render_shot, [(P, i) for i in idx])
    for i, st, dt in it:
        done += 1; fdone += tl.shots[i]["f1"] - tl.shots[i]["f0"]; el = time.time() - t0
        eta = el / max(fdone, 1) * (frames - fdone)
        print(f"[{done}/{len(idx)}] shot {i} {st} {dt:.0f}s | {fdone / FPS:.0f}/{frames / FPS:.0f}s of video | ETA {eta / 60:.1f} min", flush=True)
    if jobs != 1: pool.close(); pool.join()
    return concat(P)


def concat(P):
    setup(P); tl = _G["tl"]; segs = os.path.join(P, "work", SEGS)
    missing = [i for i in range(len(tl.shots)) if not os.path.exists(os.path.join(segs, f"{i:04d}.mp4"))]
    stale_video = os.path.join(P, "work", "video.mp4")
    if missing:
        if os.path.exists(stale_video): os.remove(stale_video)  # V12.1: never leave an old video that 'final' could mux with new audio
        print("not rendered yet:", missing, "(run render without --shots to build the video)"); return False
    lst = os.path.join(P, "work", "list.txt")
    with open(lst, "w") as fh:
        for i in range(len(tl.shots)): fh.write(f"file '{SEGS}/{i:04d}.mp4'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(P, "work", "video.mp4")], check=True)
    with open(os.path.join(P, "work", "video.version"), "w") as fh: fh.write(VERSION)   # 'final' refuses a video from another engine version
    print("video ->", os.path.join(P, "work", "video.mp4")); return True


def stills(P, which=None, fracs=(.5,), per_sheet=24, out_name="sheet", frame0=True):
    """Contact sheet(s). which: list of shot indices (default all). V12.2: the first tile is FRAME 0 (what the viewer sees at time 0),
    checked for a blank/black opening; an audit table (narration vs what each shot must show) is printed and saved to work/sheet_manifest.json."""
    setup(P); tl = _G["tl"]; whips = whip_flags(tl); idx = which if which is not None else list(range(len(tl.shots)))
    tiles = []; warns = []
    for n_, i in enumerate(idx):
        shot = SH.build(tl.shots[i], tl, _G["cast"], _G["env"])
        jobs = [(q, "") for q in fracs]
        if frame0 and n_ == 0 and i == 0: jobs = [(None, "FRAME 0 ")] + jobs
        for q, tag_ in jobs:
            f = shot.f0 if q is None else shot.f0 + int((shot.f1 - shot.f0 - 1) * q); fr_ = Frame()
            if shot.pol and f / FPS >= shot.pol["t"]: draw_frame(shot, fr_, int(shot.pol["t"] * FPS + 1), False, False)
            draw_frame(shot, fr_, f, False, False)
            if q is None:
                from .qa import frame_stats, opening_verdict
                lvl, detail = opening_verdict(*frame_stats(fr_.buf[..., :3] @ LUM))
                if lvl != "PASS": warns.append(f"{lvl}: {detail}")
            tiles.append((i, tag_ + shot.kind, f, fr_.image()))
    tw, th, cols = (270, 480, 4) if RM_FORMAT == "portrait" else (480, 270, 4); paths = []
    for s0 in range(0, len(tiles), per_sheet):
        chunk = tiles[s0:s0 + per_sheet]; rows = math.ceil(len(chunk) / cols)
        sheet = skia.Surface(cols * tw, rows * (th + 34)); c = sheet.getCanvas(); c.clear(C((20, 20, 26)))
        for j, (i, kind, f, img) in enumerate(chunk):
            x, y = (j % cols) * tw, (j // cols) * (th + 34)
            c.drawImageRect(img, skia.Rect(x + 2, y + 2, x + tw - 2, y + th - 2), skia.SamplingOptions(skia.FilterMode.kLinear))
            spec = tl.shots[i]["spec"]; place = spec.get("set", "")
            rr = srange(spec); sr = f"S{rr[0]}" if rr and rr[0] == rr[1] else (f"S{rr[0]}-{rr[1]}" if rr else "silent")
            tile_label = f"#{i} {kind} {place} {sr} {f / FPS:.1f}s".strip()  # contact-sheet metadata only; never part of the video
            c.drawString(tile_label[:52], x + 8, y + th + 25, skia.Font(KALAM, 18), fp('#FFFFFF'))
        pth = os.path.join(P, "work", f"{out_name}_{s0 // per_sheet + 1}.jpg"); sheet.makeImageSnapshot().save(pth, skia.kJPEG); paths.append(pth)
    from .workflow import audit_rows, format_audit
    rows_ = audit_rows(_G["story"], tl.T, [tl.shots[i] for i in idx])
    for r_, i in zip(rows_, idx): r_["shot"] = i
    with open(os.path.join(P, "work", "sheet_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(sheets=[os.path.basename(p_) for p_ in paths], tiles=[dict(shot=i, label=k, frame=f, seconds=round(f / FPS, 2)) for (i, k, f, _) in tiles], audit=rows_, warnings=warns), fh, indent=1, ensure_ascii=False)
    print("\n".join(paths)); print(format_audit(rows_))
    for w_ in warns: print(w_)
    return paths
