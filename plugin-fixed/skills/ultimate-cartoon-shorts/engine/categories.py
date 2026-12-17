"""ULTIMATE CARTOON SHORTS ENGINE V13 — unified category and storytelling-mode catalogue.

Pure Python (no Skia, no ffmpeg, no network): read by the agent workflow and by offline tests.
This module is the single source of truth for the 21 content categories and the 12 storytelling
modes of the V13 unified engine. The What-If Moral Story category is preserved as a first-class
mode, never siloed.

Sections:
  CATEGORIES — the 21 content categories (id, name, summary, structure, suitable modes, factual flag)
  MODES      — the 12 storytelling modes (id, name, summary)
  IDEA_FIELDS — the exact fields an idea must carry (title, hook, subject, concept, visuals,
                reveal, duration, category, mode, fact_status)

Nothing in this module runs at render time. It is validated by scripts/selftest_v13.py.
"""
from __future__ import annotations

WHAT_IF_ID = "what-if"          # preserved first-class category (V12.3 workflow)

CATEGORIES = (
    {"id": "ancient-civilizations", "name": "Ancient Civilizations",
     "summary": "Ancient Egypt, Mesopotamia, Greece, Rome and other early urban societies.",
     "structure": ["Event", "Background", "Conflict", "Turning Point", "Consequence"],
     "modes": ["mini-documentary", "historical-adventure", "timeline-story", "versus-comparison", "myth-vs-fact", "top-5-countdown"],
     "factual": True},
    {"id": "hidden-philippine-history", "name": "Hidden Philippine History",
     "summary": "Less-told stories of the Philippines: resistance, local heros, forgotten events.",
     "structure": ["Event", "Background", "Conflict", "Turning Point", "Consequence"],
     "modes": ["mini-documentary", "historical-adventure", "timeline-story", "myth-vs-fact", "mystery-reveal"],
     "factual": True},
    {"id": "space-discoveries", "name": "Space Discoveries",
     "summary": "Planets, missions, telescopes, space travel and the discoveries behind them.",
     "structure": ["Question", "Explanation", "Demonstration", "Discovery"],
     "modes": ["mini-documentary", "how-it-works", "mystery-reveal", "versus-comparison", "myth-vs-fact", "top-5-countdown"],
     "factual": True},
    {"id": "dinosaurs-prehistory", "name": "Dinosaurs and Prehistory",
     "summary": "Dinosaurs, ancient life, early humans and the deep past.",
     "structure": ["Question", "Explanation", "Demonstration", "Discovery"],
     "modes": ["mini-documentary", "top-5-countdown", "mystery-reveal", "versus-comparison", "myth-vs-fact"],
     "factual": True},
    {"id": "technology-ai", "name": "Technology and Artificial Intelligence",
     "summary": "Computing, AI, machines and the inventions that changed how we live.",
     "structure": ["Question", "Explanation", "Demonstration", "Discovery"],
     "modes": ["how-it-works", "funny-explainer", "versus-comparison", "mini-documentary"],
     "factual": True},
    {"id": "sports-history", "name": "Sports Stories and History",
     "summary": "The origin, rise and influence of sports and famous moments in them.",
     "structure": ["Origin", "Development", "Important Moments", "Influence"],
     "modes": ["timeline-story", "mini-documentary", "versus-comparison", "top-5-countdown", "historical-adventure"],
     "factual": True},
    {"id": "inventions-that-changed-the-world", "name": "Inventions That Changed the World",
     "summary": "The invention, its inventor and the impact it had on the world.",
     "structure": ["Problem", "Inventor", "Idea", "How It Works", "Impact"],
     "modes": ["how-it-works", "mini-documentary", "funny-explainer", "timeline-story", "versus-comparison"],
     "factual": True},
    {"id": "food-origins", "name": "Food Origins",
     "summary": "Where our foods come from, how they travelled, what changed when.",
     "structure": ["Question", "Origin", "Adaptation", "Impact"],
     "modes": ["mini-documentary", "how-it-works", "funny-explainer", "timeline-story", "myth-vs-fact"],
     "factual": True},
    {"id": "company-origin-stories", "name": "Company Origin Stories",
     "summary": "How companies began: the problem, the early idea, the growth, the impact.",
     "structure": ["Beginning", "Problem", "Early Idea", "Growth", "Impact"],
     "modes": ["mini-documentary", "funny-explainer", "historical-adventure", "timeline-story"],
     "factual": True},
    {"id": "weird-history", "name": "Weird History",
     "summary": "Strange, odd and misunderstood historical events.",
     "structure": ["Event", "Background", "Twist", "Consequence"],
     "modes": ["mystery-reveal", "myth-vs-fact", "mini-documentary", "top-5-countdown"],
     "factual": True},
    {"id": "human-body-biology", "name": "Human Body and Biology",
     "summary": "How the body works: systems, organs and the science behind everyday biology.",
     "structure": ["Question", "Explanation", "Demonstration", "Discovery"],
     "modes": ["how-it-works", "funny-explainer", "mini-documentary", "survival-scenario"],
     "factual": True},
    {"id": "animals-wildlife", "name": "Animals and Wildlife",
     "summary": "Animal behaviour, adaptation and the wonders of the living world.",
     "structure": ["Question", "Explanation", "Demonstration", "Discovery"],
     "modes": ["funny-explainer", "mystery-reveal", "top-5-countdown", "survival-scenario", "mini-documentary"],
     "factual": True},
    {"id": "oceans-underwater", "name": "Oceans and Underwater Discoveries",
     "summary": "The ocean world: depths, creatures, currents and discoveries below.",
     "structure": ["Question", "Evidence", "Investigation", "What Is Known", "Remaining Uncertainty"],
     "modes": ["mystery-reveal", "mini-documentary", "survival-scenario", "versus-comparison"],
     "factual": True},
    {"id": "natural-disasters-earth-science", "name": "Natural Disasters and Earth Science",
     "summary": "Earth's forces: earthquakes, typhoons, hurricanes, volcanoes, climate, weather.",
     "structure": ["Question", "Cause", "Demonstration", "What Is Known"],
     "modes": ["how-it-works", "mystery-reveal", "survival-scenario", "mini-documentary", "top-5-countdown"],
     "factual": True},
    {"id": "famous-explorers-adventures", "name": "Famous Explorers and Adventures",
     "summary": "The explorers, expeditions and adventures that reshaped the world.",
     "structure": ["Origin", "Adventure", "Discovery", "Consequence"],
     "modes": ["historical-adventure", "timeline-story", "mini-documentary"],
     "factual": True},
    {"id": "transportation-history", "name": "Transportation History",
     "summary": "From carts to planes and trains — how movement changed the world.",
     "structure": ["Origin", "Development", "Important Moments", "Influence"],
     "modes": ["timeline-story", "how-it-works", "mini-documentary", "versus-comparison"],
     "factual": True},
    {"id": "architecture-engineering", "name": "Architecture and Engineering",
     "summary": "Buildings, bridges, machines and the engineering that made them possible.",
     "structure": ["Problem", "Designer", "Idea", "How It Works", "Impact"],
     "modes": ["how-it-works", "mini-documentary", "timeline-story"],
     "factual": True},
    {"id": "video-game-history", "name": "Video Game History",
     "summary": "The rise of games, their history and the moments that shaped them.",
     "structure": ["Origin", "Development", "Important Moments", "Influence"],
     "modes": ["timeline-story", "mini-documentary", "funny-explainer", "versus-comparison", "myth-vs-fact"],
     "factual": True},
    {"id": "mysteries-archaeological", "name": "Mysteries and Archaeological Discoveries",
     "summary": "Unsolved questions, lost civilizations and what we actually know.",
     "structure": ["Question", "Evidence", "Investigation", "What Is Known", "Remaining Uncertainty"],
     "modes": ["mystery-reveal", "mini-documentary", "myth-vs-fact", "top-5-countdown"],
     "factual": True},
    {"id": "everyday-science", "name": "Everyday Science",
     "summary": "Big science in small, ordinary things.",
     "structure": ["Question", "Explanation", "Demonstration", "Discovery"],
     "modes": ["how-it-works", "funny-explainer", "mini-documentary", "survival-scenario"],
     "factual": True},
    {"id": WHAT_IF_ID, "name": "What-If and Moral Stories",
     "summary": "What-if scenarios and moral stories — the original V12.3 workflow, preserved.",
     "structure": ["Unusual Rule", "Consequences", "Escalation", "Twist", "Payoff"],
     "moral_structure": ["Flaw or Dilemma", "Choices", "Consequences", "Earned Lesson"],
     "modes": ["what-if-scenario", "emotional-moral-story"],
     "factual": False},
)

MODES = (
    {"id": "funny-explainer", "name": "Funny Explainer",
     "summary": "Lively, joke-driven explainer; humour must never mislead."},
    {"id": "mystery-reveal", "name": "Mystery Reveal",
     "summary": "Curiosity → evidence → investigation → reveal (or honest remaining uncertainty)."},
    {"id": "mini-documentary", "name": "Mini Documentary",
     "summary": "Straight, well-evidenced explainer with a visual arc."},
    {"id": "historical-adventure", "name": "Historical Adventure",
     "summary": "Dramatic, character-driven history with real stakes."},
    {"id": "timeline-story", "name": "Timeline Story",
     "summary": "Chronological rise of a subject across eras."},
    {"id": "versus-comparison", "name": "Versus Comparison",
     "summary": "Side-by-side comparison of two ideas, people, machines or events."},
    {"id": "top-5-countdown", "name": "Top 5 Countdown",
     "summary": "Countdown of five examples with one surprise each."},
    {"id": "how-it-works", "name": "How It Works",
     "summary": "Mechanism-first explanation of a machine, process or system."},
    {"id": "myth-vs-fact", "name": "Myth vs Fact",
     "summary": "Myth or claim first, then the verified correction — clearly shown."},
    {"id": "survival-scenario", "name": "Survival Scenario",
     "summary": "Informative and safe survival framing; never graphic or dangerous."},
    {"id": "what-if-scenario", "name": "What-If Scenario",
     "summary": "A creative unusual rule whose consequences escalate to a twist and payoff."},
    {"id": "emotional-moral-story", "name": "Emotional Moral Story",
     "summary": "Character flaw/dilemma → choice → consequence → earned lesson, shown not told."},
)

IDEA_FIELDS = (
    "title", "hook", "subject", "concept", "visuals", "reveal",
    "duration", "category", "mode", "fact_status",
)

FACT_STATUS_VALUES = ("Fiction", "Based on real history/science", "Legend/disputed")

_CAT = {c["id"]: c for c in CATEGORIES}
_MODE = {m["id"]: m for m in MODES}


def categories():
    """-> [category dicts] (every one valid, ordered as listed)."""
    return list(CATEGORIES)


def modes():
    """-> [mode dicts]."""
    return list(MODES)


def by_id(cat_id):
    return _CAT.get(cat_id)


def mode_by_id(mode_id):
    return _MODE.get(mode_id)


def get(category_id):
    c = _CAT.get(category_id)
    if c is None:
        raise ValueError(f"unknown category '{category_id}' (ids: {', '.join(_CAT)})")
    return c


def suitable_modes(category_id):
    """-> ordered mode ids suitable for a category."""
    return list(get(category_id)["modes"])


def mode_categories(mode_id):
    """-> ordered category ids for which a mode is suitable."""
    if mode_id not in _MODE:
        raise ValueError(f"unknown mode '{mode_id}' (ids: {', '.join(_MODE)})")
    return [c["id"] for c in CATEGORIES if mode_id in c["modes"]]


def story_structure(category_id):
    """-> (structure list, moral structure for the What-If category)."""
    c = get(category_id)
    return list(c["structure"]), (list(c.get("moral_structure")) if c.get("moral_structure") else None)


def is_factual(category_id):
    return bool(get(category_id)["factual"])


def validate_pair(category_id, mode_id):
    """-> None (valid) or an actionable error message."""
    if category_id not in _CAT:
        return f"unknown category '{category_id}'. Known ids: {', '.join(_CAT)}."
    if mode_id not in _MODE:
        return f"unknown mode '{mode_id}'. Known ids: {', '.join(_MODE)}."
    c = _CAT[category_id]
    if mode_id not in c["modes"]:
        return (f"mode '{mode_id}' is not suitable for category '{c['name']}'. "
                f"Suitable modes: {', '.join(c['modes'])}.")
    return None


def idea_fields():
    return list(IDEA_FIELDS)


def validate_idea(idea):
    """-> (errors, warnings). errors: missing required fields or facts that break rules.

    An idea is never 'done' until it carries all 10 fields and a valid category/mode/fact status.
    """
    errs = []; warns = []
    if not isinstance(idea, dict):
        return ["idea must be a dict"], warns
    for f in IDEA_FIELDS:
        v = idea.get(f)
        if v is None or (isinstance(v, str) and not v.strip()):
            errs.append(f"idea missing required field '{f}'")
    if idea.get("category") and idea.get("category") not in _CAT:
        errs.append(f"idea category '{idea.get('category')}' is unknown")
    if idea.get("mode") and idea.get("mode") not in _MODE:
        errs.append(f"idea mode '{idea.get('mode')}' is unknown")
    if idea.get("category") in _CAT and idea.get("mode") in _MODE:
        problem = validate_pair(idea["category"], idea["mode"])
        if problem:
            errs.append(problem)
    if idea.get("fact_status") and idea["fact_status"] not in FACT_STATUS_VALUES:
        errs.append(f"idea fact_status '{idea.get('fact_status')}' must be one of: {', '.join(FACT_STATUS_VALUES)}")
    if is_factual(idea.get("category", "")) if idea.get("category") in _CAT else False:
        if idea.get("mode") == "emotional-moral-story":
            errs.append("factual categories must not end with a moral lesson; they are Factual explainers.")
    return errs, warns
