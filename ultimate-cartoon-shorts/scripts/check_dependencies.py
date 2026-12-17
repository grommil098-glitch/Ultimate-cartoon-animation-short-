#!/usr/bin/env python3
"""Check whether the renderer's Python packages and FFmpeg are available."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.dependencies import dependency_problems  # noqa: E402

problems = dependency_problems()
if problems:
    print("FAIL: renderer dependencies are not ready:")
    for problem in problems:
        print(f" - {problem}")
    print("\nRun: bash scripts/setup.sh")
    raise SystemExit(1)

print("PASS: Skia-Python (import skia), NumPy, SciPy, SoundFile and FFmpeg are available.")
