"""ULTIMATE CARTOON SHORTS ENGINE V13 — research and fact-checking management.

Pure Python (no network, no Skia). This module manages the evidence behind a factual story:

  - sources (title, URL, publication date, access date, claims supported) — the user supplies
    URLs; this module NEVER fetches them or invents them.
  - claims (the specific factual statements the narration relies on), each labelled with an
    evidence label: VERIFIED, DISPUTED, UNCERTAIN, FICTIONAL RECONSTRUCTION, LEGEND.
  - the connection between claims and the narration/storyboard scenes they support.

The module does not fetch URLs or search the web. It validates structure, reports weak or
unverified claims, and marks anything that needs a source as needing one. If the user supplies
no sources, the honest behaviour is UNCERTAIN/DISPUTED and an explicit "needs verification"
report — never a fabricated "VERIFIED".
"""
from __future__ import annotations

from typing import Iterable

EVIDENCE_LABELS = ("VERIFIED", "DISPUTED", "UNCERTAIN", "FICTIONAL RECONSTRUCTION", "LEGEND")

LABEL_MEANINGS = {
    "VERIFIED": "Documented by an accessible source (cited in the project folder).",
    "DISPUTED": "Real-world claims that different sources disagree on; say what is disputed.",
    "UNCERTAIN": "Not confirmed; no adequate source supplied. Never hide this behind a confident sentence.",
    "FICTIONAL RECONSTRUCTION": "A visual reconstruction of an undocumented moment — labelled as such, never presented as a known exact appearance.",
    "LEGEND": "A story/tale with no verified factual basis. Cleared for fiction, never presented as history.",
}

REQUIRED_SOURCE_FIELDS = ("id", "title", "url", "accessed_at")
OPTIONAL_SOURCE_FIELDS = ("publisher", "published_at", "supports", "uncertainties")

REQUIRED_CLAIM_FIELDS = ("id", "text", "status", "source_ids", "scene")


def make_source(id, title, url, accessed_at, *, publisher=None, published_at=None, supports=None, uncertainties=None):
    return {
        "id": id,
        "title": title,
        "url": url,
        "accessed_at": accessed_at,
        "publisher": publisher or "",
        "published_at": published_at or "",
        "supports": list(supports or []),
        "uncertainties": list(uncertainties or []),
    }


def make_claim(id, text, status, source_ids, scene, *, note=""):
    return {
        "id": id,
        "text": text,
        "status": status.strip().upper(),
        "source_ids": list(source_ids or []),
        "scene": scene,           # sentence index or storyboard row index the claim belongs to
        "note": note,
    }


def validate_source(source):
    """-> list of actionable errors (empty = valid)."""
    errs = []
    if not isinstance(source, dict):
        return ["source must be a dict"]
    for f in REQUIRED_SOURCE_FIELDS:
        v = source.get(f)
        if v is None or (isinstance(v, str) and not v.strip()):
            errs.append(f"source '{source.get('id', '?')}': missing required field '{f}'")
    url = source.get("url") or ""
    if url and not url.startswith(("http://", "https://", "file://")):
        errs.append(f"source '{source.get('id', '?')}': url '{url}' is not a verifiable URL (http/https/file)")
    return errs


def validate_claim(claim, source_ids_known=None):
    """-> list of actionable errors (empty = valid)."""
    errs = []
    if not isinstance(claim, dict):
        return ["claim must be a dict"]
    for f in REQUIRED_CLAIM_FIELDS:
        v = claim.get(f)
        if v is None or (isinstance(v, str) and not v.strip()):
            errs.append(f"claim '{claim.get('id', '?')}': missing required field '{f}'")
    status = claim.get("status")
    if status and status not in EVIDENCE_LABELS:
        errs.append(f"claim '{claim.get('id', '?')}': unknown evidence label '{status}'. Allowed: {', '.join(EVIDENCE_LABELS)}")
    ids = claim.get("source_ids") or []
    if not isinstance(ids, list):
        errs.append(f"claim '{claim.get('id', '?')}': source_ids must be a list")
        ids = []
    if status == "VERIFIED" and not ids:
        errs.append(f"claim '{claim.get('id', '?')}': VERIFIED claims need at least one source id")
    if status == "VERIFIED":
        if source_ids_known is not None:
            unknown = [i for i in ids if i not in source_ids_known]
            if unknown:
                errs.append(f"claim '{claim.get('id', '?')}': unknown source ids {unknown} (not in the source list)")
    if status == "LEGEND" and ids:
        pass  # a legend may cite a source about the legend; that is fine
    if status == "FICTIONAL RECONSTRUCTION" and ids:
        pass  # a reconstruction marks what the picture shows; sources prove nothing about appearance
    if claim.get("scene") is None:
        errs.append(f"claim '{claim.get('id', '?')}': scene is required (connect each claim to a storyboard row)")
    return errs


def validate_sources(sources):
    errs = []
    known = set()
    for s in sources or []:
        errs.extend(validate_source(s))
        if isinstance(s, dict) and s.get("id"):
            if s["id"] in known:
                errs.append(f"duplicate source id '{s['id']}'")
            known.add(s["id"])
    return errs, known


def validate_claims(claims, known_source_ids=None):
    errs = []
    for c in claims or []:
        errs.extend(validate_claim(c, known_source_ids))
    return errs


def unverified_report(claims):
    """-> [claim dicts] that are NOT verified with a source (UNCERTAIN, DISPUTED, LEGEND or FICTIONAL RECONSTRUCTION).

    Used by the skill/report so a 'needs verification' honest report is generated.
    """
    return [c for c in (claims or [])
            if c.get("status") != "VERIFIED"
            or not c.get("source_ids")]


def scene_map(claims):
    """-> {scene: [claims]} — the connection between claims and storyboard scenes/narration."""
    out = {}
    for c in claims or []:
        if isinstance(c, dict) and c.get("scene") is not None:
            out.setdefault(c["scene"], []).append(c)
    return dict(sorted(out.items()))


def claims_for_scene(claims, scene):
    return [c for c in (claims or []) if isinstance(c, dict) and c.get("scene") == scene]


def scene_claim_summary(claims, scene):
    """One-line honest status for a scene, for the storyboard audit."""
    mine = claims_for_scene(claims, scene)
    if not mine:
        return "no claims recorded for this scene; no evidence attached"
    lines = []
    for c in mine:
        src = f" ({len(c.get('source_ids', []))} source(s))" if c.get("source_ids") else ""
        lines.append(f"{c['id']} [{c['status']}]{src}: {c.get('text', '')[:80]}")
    return "; ".join(lines)


def narrative_evidence_report(claims, scene_texts=None):
    """-> list of one-line statuses, one per claim."""
    lines = []
    for c in claims or []:
        label = c.get("status", "?")
        if label == "VERIFIED":
            lines.append(f"CLAIM {c.get('id')}: VERIFIED ({len(c.get('source_ids', []))} source(s)) — {c.get('text', '')[:120]}")
        elif label == "FICTIONAL RECONSTRUCTION":
            lines.append(f"CLAIM {c.get('id')}: FICTIONAL RECONSTRUCTION — {c.get('text', '')[:120]}")
        elif label == "LEGEND":
            lines.append(f"CLAIM {c.get('id')}: LEGEND — {c.get('text', '')[:120]} (never present as history)")
        elif label == "DISPUTED":
            lines.append(f"CLAIM {c.get('id')}: DISPUTED — {c.get('text', '')[:120]}")
        else:
            lines.append(f"CLAIM {c.get('id')}: UNVERIFIED (needs a source) — {c.get('text', '')[:120]}")
    return lines
