"""Dependency checks for commands that use the Skia-based video renderer."""
from __future__ import annotations

import importlib
import shutil
from typing import List


REQUIRED_MODULES = ("skia", "numpy", "scipy", "soundfile")


def dependency_problems() -> List[str]:
    """Return actionable problems without raising an import traceback."""
    problems: List[str] = []
    for module_name in REQUIRED_MODULES:
        try:
            importlib.import_module(module_name)
        except Exception as exc:  # includes broken native-extension/shared-library imports
            detail = str(exc).strip() or exc.__class__.__name__
            problems.append(f"Python module '{module_name}' could not be imported: {detail}")
    if shutil.which("ffmpeg") is None:
        problems.append("FFmpeg was not found on PATH.")
    return problems


def require_render_dependencies() -> None:
    """Stop rendering commands early with setup instructions if dependencies are missing."""
    problems = dependency_problems()
    if not problems:
        return
    lines = [
        "ERROR: The cartoon renderer is not ready. Missing or broken dependencies:",
        *(f"  - {problem}" for problem in problems),
        "",
        "From the project folder, run:",
        "  bash scripts/setup.sh",
        "",
        "Or install the Python packages directly:",
        "  python3 -m pip install -r requirements.txt",
        "",
        "Then verify the installation with:",
        "  python3 scripts/check_dependencies.py",
        "",
        "Skia-Python is installed from the 'skia-python' package, but imported in Python as 'skia'.",
    ]
    raise SystemExit("\n".join(lines))
