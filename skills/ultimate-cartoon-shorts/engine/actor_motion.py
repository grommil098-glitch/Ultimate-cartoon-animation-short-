"""Cue-driven character action primitives. Pure Python so action logic can be tested offline."""
from __future__ import annotations
import math
import re

ACTION_TYPES = {
    "run", "walk_to", "move_to", "step_back", "jump", "tremble",
    "fade", "materialize", "merge_into",
    "sit", "stand", "turn",   # V13.7: seated crouch, back to standing, smooth turn toward a face value from -1 to 1
}


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, float(v)))


def _ease(v: float) -> float:
    u = _clamp01(v)
    return 0.5 - 0.5 * math.cos(math.pi * u)


def validate_actor_actions(story: dict, timing: dict | None = None) -> list[str]:
    """Return actionable schema errors for actor action tracks in a story."""
    errors: list[str] = []
    cast = set(story.get("cast", {}))
    for shot_i, shot in enumerate(story.get("shots", [])):
        actors = list(shot.get("chars", []))
        visible_actor_ids = {actor.get("id") for actor in actors if actor.get("id")}
        if shot.get("who"):
            visible_actor_ids.add(shot.get("who"))
            actor = {"id": shot.get("who"), "actions": shot.get("actions", [])}
            if actor["actions"]:
                actors.append(actor)
        for actor in actors:
            cid = actor.get("id", "(unknown)")
            if "alpha" in actor:
                try:
                    initial_alpha = float(actor["alpha"])
                    if not math.isfinite(initial_alpha) or not 0 <= initial_alpha <= 1:
                        raise ValueError
                except (TypeError, ValueError):
                    errors.append(f"shot {shot_i} actor {cid}: alpha must be between 0 and 1")
            actions = actor.get("actions", [])
            if not isinstance(actions, list):
                errors.append(f"shot {shot_i} actor {cid}: actions must be a list")
                continue
            for action_i, action in enumerate(actions):
                where = f"shot {shot_i} actor {cid} action {action_i}"
                if not isinstance(action, dict):
                    errors.append(f"{where}: action must be an object")
                    continue
                kind = action.get("type")
                if kind not in ACTION_TYPES:
                    errors.append(f"{where}: unsupported type {kind!r}; supported: {', '.join(sorted(ACTION_TYPES))}")
                    continue
                if "at" not in action:
                    errors.append(f"{where}: missing exact narration cue 'at'")
                try:
                    duration = float(action.get("duration", 0.9))
                    if not math.isfinite(duration) or duration <= 0:
                        raise ValueError
                except (TypeError, ValueError):
                    errors.append(f"{where}: duration must be a positive number")
                if kind in ("run", "walk_to", "move_to", "step_back") and not any(k in action for k in ("to_x", "to")):
                    errors.append(f"{where}: {kind} needs to_x or to={{x, y}} destination")
                if kind == "turn" and "to_face" not in action:
                    errors.append(f"{where}: turn needs to_face between -1 (looking left) and 1 (looking right)")
                if kind == "turn" and "to_face" in action:
                    try:
                        if not -1 <= float(action["to_face"]) <= 1: raise ValueError
                    except (TypeError, ValueError):
                        errors.append(f"{where}: to_face must be between -1 and 1")
                if kind == "merge_into":
                    target = action.get("target")
                    if not target:
                        errors.append(f"{where}: merge_into needs target character id")
                    elif target not in cast:
                        errors.append(f"{where}: merge target {target!r} is not in cast")
                    elif target not in visible_actor_ids:
                        errors.append(f"{where}: merge target {target!r} must also appear in this shot")
                if kind == "materialize" and "from_alpha" not in action and not action.get("start_hidden"):
                    try:
                        init_a = float(actor.get("alpha", 1.0)); to_a = float(action.get("to_alpha", 1.0))
                    except (TypeError, ValueError):
                        init_a, to_a = 1.0, 1.0
                    if init_a >= to_a:
                        errors.append(f"{where}: materialize would not change anything (the character is already fully visible). "
                                      "Set \"start_hidden\": true to appear from nothing, give the character a lower \"alpha\", or set \"from_alpha\".")
                for key in ("from_alpha", "to_alpha"):
                    if key in action:
                        try:
                            val = float(action[key])
                            if not math.isfinite(val) or not 0 <= val <= 1:
                                raise ValueError
                        except (TypeError, ValueError):
                            errors.append(f"{where}: {key} must be between 0 and 1")
                for key in ("to_x", "to_y", "height", "amount", "angle", "to_scale", "to_face"):
                    if key in action:
                        try:
                            if not math.isfinite(float(action[key])):
                                raise ValueError
                        except (TypeError, ValueError):
                            errors.append(f"{where}: {key} must be a finite number")
                if timing and isinstance(action.get("at"), str) and not action["at"].startswith("+"):
                    span = shot.get("s")
                    if isinstance(span, int):
                        sentence_ids = [span]
                    elif isinstance(span, (list, tuple)) and len(span) >= 2:
                        sentence_ids = list(range(int(span[0]), int(span[-1]) + 1))
                    elif isinstance(span, (list, tuple)) and len(span) == 1:
                        sentence_ids = [int(span[0])]
                    else:
                        sentence_ids = []
                    sentence_map = {int(item.get("i", -1)): item.get("text", "") for item in timing.get("sentences", [])}
                    spoken = " ".join(sentence_map.get(si, "") for si in sentence_ids).lower().replace("’", "'")
                    spoken_tokens = re.findall(r"[a-z0-9']+", spoken)
                    cue_tokens = re.findall(r"[a-z0-9']+", action["at"].lower().replace("’", "'"))
                    found = bool(cue_tokens) and any(spoken_tokens[j:j + len(cue_tokens)] == cue_tokens
                                                     for j in range(max(0, len(spoken_tokens) - len(cue_tokens) + 1)))
                    if not found:
                        errors.append(f"{where}: cue {action['at']!r} is not an exact phrase in the shot's assigned narration sentence(s)")
    return errors


def evaluate_actions(actions: list[dict], t: float, x: float, y: float,
                     alpha: float = 1.0, scale: float = 1.0,
                     target_position=None) -> dict:
    """Evaluate sorted actions at time t. Each action has absolute ``_t`` cue time."""
    state = {
        "x": float(x), "y": float(y), "alpha": _clamp01(alpha), "scale": float(scale),
        "walking": False, "running": False, "move_t0": t, "direction": 0,
        "tremble_x": 0.0, "tremble_y": 0.0, "tremble_angle": 0.0,
        "jump_bob": 0.0,
        # V13.7 (additive keys; V13.6 readers ignore them): progress/end of the latest move, seated amount, requested turn
        "move_u": 1.0, "move_end": None, "move_dir": 0, "sit": 0.0, "face_to": None, "face_from": None, "face_k": 1.0,
    }
    for action in sorted(actions, key=lambda a: a.get("_t", 0.0)):
        t0 = float(action.get("_t", 0.0))
        if t < t0:
            continue
        duration = max(0.001, float(action.get("duration", 0.9)))
        u = _clamp01((t - t0) / duration)
        e = _ease(u)
        kind = action["type"]
        if kind in ("run", "walk_to", "move_to", "step_back"):
            # The current state already includes completed earlier actions, so sequential
            # movements chain naturally without requiring manually repeated from_x values.
            sx, sy = state["x"], state["y"]
            dest = action.get("to") if isinstance(action.get("to"), dict) else {}
            ex = float(action.get("to_x", dest.get("x", sx)))
            ey = float(action.get("to_y", dest.get("y", sy)))
            if "from_x" in action:
                sx = float(action["from_x"])
            if "from_y" in action:
                sy = float(action["from_y"])
            state["x"] = sx + (ex - sx) * e
            state["y"] = sy + (ey - sy) * e
            state["direction"] = 1 if ex >= sx else -1
            active = u < 1.0
            state["running"] = active and kind == "run"
            state["walking"] = active and kind in ("walk_to", "move_to", "step_back")
            state["move_t0"] = t0
            state["move_u"] = u; state["move_end"] = t0 + duration; state["move_dir"] = state["direction"]
        elif kind in ("sit", "stand"):
            state["sit"] = state["sit"] + ((1.0 if kind == "sit" else 0.0) - state["sit"]) * e
        elif kind == "turn":
            state["face_from"] = state["face_to"]; state["face_to"] = float(action["to_face"]); state["face_k"] = e
        elif kind == "jump":
            state["jump_bob"] += math.sin(math.pi * u) * float(action.get("height", 110))
        elif kind == "tremble":
            if u < 1.0:
                envelope = math.sin(math.pi * u) if action.get("ease_edges", True) else 1.0
                rate = float(action.get("rate", 26))
                phase = (t - t0) * rate
                state["tremble_x"] += math.sin(phase) * float(action.get("amount", 7)) * envelope
                state["tremble_y"] += math.cos(phase * 1.17) * float(action.get("amount_y", 3)) * envelope
                state["tremble_angle"] += math.sin(phase * .83) * float(action.get("angle", 5)) * envelope
        elif kind in ("fade", "materialize"):
            # fade/materialize start from the character's CURRENT opacity, so restoring a translucent
            # character (alpha 0.22 -> materialize) is smooth. Only an explicit start_hidden materialize
            # appears from nothing; use from_alpha to override either default.
            default_from = 0.0 if (kind == "materialize" and action.get("start_hidden")) else state["alpha"]
            start_a = _clamp01(action.get("from_alpha", default_from))
            end_a = _clamp01(action.get("to_alpha", 1.0 if kind == "materialize" else 0.15))
            state["alpha"] = start_a + (end_a - start_a) * e
            start_s = float(action.get("from_scale", state["scale"]))
            end_s = float(action.get("to_scale", state["scale"]))
            state["scale"] = start_s + (end_s - start_s) * e
        elif kind == "merge_into":
            target = target_position(action.get("target")) if target_position else None
            if target is not None:
                sx, sy = state["x"], state["y"]
                state["x"] = sx + (float(target[0]) - sx) * e
                state["y"] = sy + (float(target[1]) - sy) * e
            state["alpha"] *= (1.0 - e)
            state["scale"] *= 1.0 - (1.0 - float(action.get("to_scale", 0.42))) * e
            state["direction"] = 1 if (target and target[0] >= state["x"]) else -1
    state["x"] += state["tremble_x"]
    state["y"] += state["tremble_y"] - state["jump_bob"]
    state["alpha"] = _clamp01(state["alpha"])
    state["scale"] = max(0.02, state["scale"])
    return state
