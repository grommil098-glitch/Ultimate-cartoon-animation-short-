"""ULTIMATE CARTOON SHORTS ENGINE V13 — YouTube publishing package (Phase 6).

Pure Python (no Skia, no ffmpeg): the reusable, honest assembly of everything a
finished V13 project needs before upload — title, description, tags, chapter
guidance, thumbnail brief, sources/disclosures and a publish checklist.

Design rules (Phase 6):
  - The package is ASSEMBLED and VALIDATED, never invented. Titles and
    descriptions are user-supplied drafts; the module checks their honesty
    bounds, synthesizes nothing (it cannot know what the video is about better
    than the agent that wrote the story), and refuses to claim readiness that
    the evidence does not carry.
  - Nothing here publishes, uploads or syncs anything. There is no YouTube
    account access in this engine by design.
  - Factual stories carry their VERIFIED sources only (as validated by
    engine/research.py) — never fake URLs, never invented numbers.
  - "ready" is an evidence statement, not an aspiration: PASS is earned by
    render + QA artifacts, never by metadata alone.

API:
  package_slug(title)                     -> kebab-case filename slug (<= 40 chars)
  suggest_tags(category_id, mode_id, title)  -> deterministic tag suggestions
  thumbnail_brief(title, category_id, mode_id) -> thumbnail guidance (no pixels)
  chapter_markers(timing, story=None, duration=None) -> {markers, recommended, honest}
  build_package(title, description, tags=None, *, category, mode, timing=None,
                story=None, qa=None, research=None, rendered=None, qa_passed=None,
                storyboard_present=None) -> dict
  write_package(package, P)               -> path to <P>/youtube.package.json
  render_honesty_note()                   -> the honesty disclaimer, verbatim
"""
from __future__ import annotations

import json, os, re

TITLE_MAX = 100
TITLE_MIN = 5
DESCRIPTION_MIN = 30
TAG_LEN_MAX = 30
TAGS_TOTAL_MAX = 500       # YouTube's total tag length budget
CHAPTER_MIN_DURATION_S = 60   # chapters are only meaningful past this
MIN_CHAPTER_MARKERS = 3

STATUS_OK = "ok"


def package_slug(title):
    s = str(title or "").strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    s = re.sub(r"-{2,}", "-", s)
    return s[:40].rstrip("-") or "untitled-video"


def suggest_tags(category_id, mode_id, title):
    """Deterministic tag suggestions — derived from the catalogue, not invented.

    The agent may override them; the result is labelled a suggestion in the
    package. Returned tags are deliberately broad (cat/animation/style) plus
    the category slug. Never presented as research or fact-verified."""
    try:
        from . import categories as CAT
        cat_name = CAT.get(category_id)["name"] if category_id else ""
        modes = CAT.mode_by_id(mode_id)["name"] if mode_id else ""
    except Exception:
        cat_name, modes = "", ""
    def _slug(t):
        return re.sub(r"[^a-z0-9]+", "-", str(t).lower()).strip("-")
    tags = ["cartoon", "animated", "shorts"]
    if cat_name:
        tags.append(_slug(cat_name))
    if modes:
        tags.append(_slug(modes))
    tslug = package_slug(title)
    tags.append(tslug)
    out, seen = [], set()
    for t in tags:
        k = t.lower()
        if k and k not in seen and len(t) <= TAG_LEN_MAX:
            out.append(t)
            seen.add(k)
    return out


def thumbnail_brief(title, category_id=None, mode_id=None):
    """The honest thumbnail brief: what the image must show, in prose.

    The engine/agent renders the image (with Skia). Nothing here is a rendered
    image, and no thumbnail is claimed to exist."""
    cat_note = ""
    try:
        from . import categories as CAT
        if category_id and CAT.is_factual(category_id):
            cat_note = " This is a factual story — the thumbnail must not claim a stat, figure or source that is not verified in the description."
    except Exception:
        pass
    return {
        "headline_rule": "One line, curiosity hook or promise of the mystery — 3-6 words max, drawn from the story, not from outside statistics.",
        "required_elements": [
            "The protagonist or subject, large and recognisable",
            "One concrete visual hook (place, object or action from the story)",
            "A single short headline or question",
            "Strong contrast and a clear focal subject (a dark-inked cartoon poster in the engine style)",
            "Thumbnail text stays out of the center 70% safe area",
        ],
        "must_not_show": [
            "Unverified numbers, percentages or 'verified' claims",
            "No real people's names or likenesses",
            "No brand logos, mascots or franchise marks",
        ],
        "renderverified": False,
        "note": "Guide only — the image is rendered by the agent with the Skia renderer; it is not produced or verified by this module." + cat_note,
    }


# -- chapters --------------------------------------------------------------------

def _shot_chapter_start(shot, timing):
    """-> seconds: the first sentence in this shot starts (timing.json aligned)."""
    rr = shot.get("s")
    if rr is None:
        # silent shot: no chapter
        return None
    lo = rr[0] if isinstance(rr, list) else rr
    hi = rr[-1] if isinstance(rr, list) else rr
    try:
        items = {s.get("i"): s for s in timing.get("sentences", []) or []}
        starts = [items[n].get("start") for n in range(lo, hi + 1) if n in items]
        starts = [s for s in starts if isinstance(s, (int, float)) and s >= 0]
        return min(starts) if starts else None
    except Exception:
        return None


def chapter_markers(timing=None, story=None, duration=None):
    """Chapter markers from the story/timing, honestly.

    Returns {"markers": [{"t": seconds, "label": str}], "recommended": bool, "honest": str}.
    Silent shots never yield chapters; unsorted/overlapping markers are flagged in the
    honesty note; chapters are recommended only when meaningful."""
    markers = []
    if timing and timing.get("sentences") and story and story.get("shots"):
        for idx, sh in enumerate(story.get("shots", []) or []):
            t = _shot_chapter_start(sh, timing)
            if t is None:
                continue
            label = str(sh.get("tag") or sh.get("kind", "shot") or "shot").strip()
            markers.append({"t": round(float(t), 2), "label": label.upper()})
        markers = sorted(markers, key=lambda m: m["t"])
    if not markers or not duration:
        return {"markers": markers, "recommended": False,
                "honest": "No timing.json or story data — chapters could not be derived; recommended marker list shown only when timing is known."}
    overlaps = any(markers[i + 1]["t"] <= markers[i]["t"] for i in range(len(markers) - 1))
    duration_ok = duration >= CHAPTER_MIN_DURATION_S
    recommended = duration_ok and len(markers) >= MIN_CHAPTER_MARKERS and not overlaps
    honest = (
        "Chapters are optional; the V13 shorts format uses no chapters for < 3 min videos. "
        "Marks are derived from timing.json (aligned); not from render inspection."
        + (" WARNING: markers overlap — check the story." if overlaps else "")
        + (" Recommended: a ≥3-marker chapter list is useful for ≥1 min videos." if recommended else " Not recommended: too short or too few clear sections.")
    )
    markers = [m for m in markers if 0 <= m["t"] <= duration]
    return {"markers": markers, "recommended": recommended, "honest": honest}


# -- the package -----------------------------------------------------------------

def build_package(title, description, tags=None, *, category=None, mode=None,
                   timing=None, story=None, qa=None, research=None,
                   rendered=None, qa_passed=None, storyboard_present=None):
    """Assemble and validate a YouTube publishing package.

    `research` is a dict with verified sources (as validated by engine/research.py —
    only VERIFIED sources are embedded). No title/description is ever invented; the
    module checks their shape and honesty bounds and reports readiness from evidence.
    """
    def _is_truthy(v): return v is True or (isinstance(v, str) and v.strip().lower() in ("true", "yes", "1", "pass"))

    title = str(title or "").strip()
    description = str(description or "").strip()
    title_status = STATUS_OK if TITLE_MIN <= len(title) <= TITLE_MAX else (
        "too-short" if len(title) < TITLE_MIN else "too-long")
    desc_status = STATUS_OK if len(description) >= DESCRIPTION_MIN else "too-short"

    from . import categories as CAT
    is_factual = CAT.is_factual(category) if category else False
    cat_name = CAT.get(category)["name"] if category else None
    mode_label = CAT.mode_by_id(mode)["name"] if mode else None
    pair_ok = not CAT.validate_pair(category, mode) if category and mode else None

    # -- tags --
    provided = [str(t).strip() for t in (tags or []) if str(t).strip()]
    tags = provided if provided else suggest_tags(category, mode, title)
    tag_warnings, tag_errors = [], []
    for t in tags:
        if len(t) > TAG_LEN_MAX:
            tag_errors.append(f"tag '{t}' is {len(t)} chars (max {TAG_LEN_MAX})")
    total = sum(len(t) + 2 for t in tags)
    if total > TAGS_TOTAL_MAX:
        tag_errors.append(f"total tag length {total} exceeds the {TAGS_TOTAL_MAX}-char budget")
    if not tags:
        tag_warnings.append("no tags provided; run with tags=[...] or accept suggestions")
    tags_status = STATUS_OK if not tag_errors else ("invalid" if tag_errors else "ok")

    # -- chapters --
    duration = None
    if timing and isinstance(timing.get("duration"), (int, float)) and timing["duration"] > 0:
        duration = float(timing["duration"])
    elif story and isinstance(story.get("duration"), (int, float)) and story["duration"] > 0:
        duration = float(story["duration"])
    chapters = chapter_markers(timing, story, duration)

    # -- sources --
    sources = []
    if is_factual:
        for src in (research or []):
            if isinstance(src, dict) and src.get("status") == "VERIFIED":
                sources.append({
                    "id": src.get("id"),
                    "title": src.get("title"),
                    "url": src.get("url"),
                    "accessed_at": src.get("accessed_at"),
                    "supports": list(src.get("supports") or []),
                })
    sources_status = STATUS_OK if (not is_factual or sources) else "missing"

    # -- thumbnail --
    thumb = thumbnail_brief(title, category, mode)

    # -- description honesty warnings --
    desc_warnings = []
    if re.search(r"\b(?:%|\d+\s*(?:million|billion|percent|times))\b", description):
        desc_warnings.append("description contains statistics or numbers — cite them to the VERIFIED sources in the sources block.")
    if is_factual and "source" not in description.lower():
        desc_warnings.append("factual story: the description should name at least one verified source for the claims it makes.")

    # -- checklist --
    checklist = []
    def add(key, label, ok, evidence, required=True):
        checklist.append({"id": key, "label": label, "ok": bool(ok),
                          "required": bool(required), "evidence": evidence})

    add("title", "Title within bounds", title_status == STATUS_OK,
        f"{len(title)}/{TITLE_MAX} chars")
    add("description", "Description long enough to carry the hook and the story", desc_status == STATUS_OK,
        f"{len(description)} chars")
    add("tags", "Tags within bounds", tags_status == STATUS_OK,
        f"{len(tags)} tag(s)")
    add("timing", "Aligned timing evidence", duration is not None,
        f"{duration:.1f} s" if duration else "no timing evidence (timing.json or story.json)")
    add("qa", "QA evidence (render + qa)", _is_truthy(qa_passed),
        "qa passed" if _is_truthy(qa_passed) else "no QA pass evidence")
    add("render", "Render evidence", _is_truthy(rendered),
        "rendered" if _is_truthy(rendered) else "no render evidence")
    add("storyboard", "Storyboard present", _is_truthy(storyboard_present),
        "storyboard present" if _is_truthy(storyboard_present) else "no storyboard evidence",
        required=False)
    if is_factual:
        add("sources", "VERIFIED sources embedded (factual)", sources_status == STATUS_OK,
            f"{len(sources)} verified source(s)" if sources else "no VERIFIED sources supplied")
    add("chapters", "Chapters meaningful (optional)", True,
        chapters["honest"], required=False)

    ready = all(item["ok"] for item in checklist if item["required"])
    status_line = (
        "READY for upload" if ready else
        "NOT READY — missing: " + "; ".join(i["label"] for i in checklist if i["required"] and not i["ok"])
    )

    return {
        "type": "youtube-publishing-package",
        "version": "v13",
        "title": title,
        "title_status": title_status,
        "description": description,
        "description_status": desc_status,
        "is_factual": bool(is_factual),
        "category": category,
        "category_name": cat_name,
        "mode": mode,
        "mode_name": mode_label,
        "pair_ok": pair_ok,
        "tags": tags,
        "tags_status": tags_status,
        "tags_suggested": not provided,
        "chapters": chapters,
        "thumbnail_brief": thumb,
        "sources": sources,
        "sources_status": sources_status,
        "disclosures": [d for d in (
            "no external captions — V12.2 removed narration captions",
            "no music or sound effects in the narration; the voice is never modified",
            "render evidence must be checked before upload; package is not a publication",
        )],
        "checklist": checklist,
        "ready": ready,
        "ready_line": status_line,
        "warnings": tag_warnings + desc_warnings,
        "honesty": render_honesty_note(),
    }


def write_package(package, P):
    """-> path: writes <P>/youtube.package.json (machine-readable, evidence-driven)."""
    out = os.path.join(P, "youtube.package.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(package, fh, indent=2, ensure_ascii=False)
    return out


def render_honesty_note():
    return ("This is a publishing package, not a publication. Nothing in it is uploaded, verified, or "
            "published by the engine — the agent must still: render the video, inspect it, pass QA, "
            "and only then publish. Metadata claims (title, description, tags) are agent-supplied "
            "drafts; this module checks their bounds and honesty, never their truth.")
