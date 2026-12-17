#!/usr/bin/env bash
# ReachMora 2D: install core renderer/audio dependencies from requirements.txt.
# Skia-Python is the PyPI package "skia-python" and its import name is "skia".
# ASR is optional; without its model the engine uses its built-in pause/syllable fallback.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PY=${PYTHON:-python3}

if ! "$PY" -m pip --version >/dev/null 2>&1; then
  echo "ERROR: pip is not available for $PY." >&2
  echo "Try: $PY -m ensurepip --upgrade" >&2
  exit 2
fi

command -v ffmpeg >/dev/null 2>&1 || {
  echo "ERROR: ffmpeg is missing. The MP4 finalization step cannot run without it." >&2
  exit 1
}

# Skip package installation if all core imports already work.
if ! "$PY" -c 'import numpy, scipy, soundfile, skia' >/dev/null 2>&1; then
  echo "Installing the required renderer/audio packages (including skia-python)..."
  if ! "$PY" -m pip install -r requirements.txt; then
    echo "Standard pip install failed; retrying with --break-system-packages..." >&2
    "$PY" -m pip install --break-system-packages -r requirements.txt || {
      echo "ERROR: Required packages, including skia-python, could not be installed." >&2
      echo "Check that this Python environment has pip and network access to PyPI." >&2
      echo "If network access is unavailable, the renderer cannot install its compiled Skia dependency here." >&2
      exit 2
    }
  fi
fi

# Verify imports after installation; do not continue with a partially installed renderer.
if ! "$PY" -c 'import numpy, scipy, soundfile, skia' >/dev/null 2>&1; then
  echo "ERROR: One or more renderer packages still cannot be imported." >&2
  echo "Run: python3 scripts/check_dependencies.py" >&2
  exit 3
fi

"$PY" - <<'PYTEST'
import numpy, scipy, soundfile, skia
print('Core dependencies OK: numpy', numpy.__version__, '| scipy', scipy.__version__, '| soundfile', soundfile.__version__)
print('Skia-Python OK: import name =', skia.__name__)
PYTEST

# Optional ASR model. Do not download the ~460 MB model by default for short videos.
# The engine automatically falls back to pause/syllable alignment when no model exists.
if [ "${RM_INSTALL_ASR:-0}" = "1" ]; then
  "$PY" -m pip install sherpa-onnx || "$PY" -m pip install --break-system-packages sherpa-onnx
  M=${RM_MODELS:-$HOME/models}
  mkdir -p "$M"
  cd "$M"
  NAME=sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8
  if [ ! -f "$NAME/encoder.int8.onnx" ]; then
    echo "Downloading optional ASR model (~460 MB)..."
    curl -fLsS -O "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$NAME.tar.bz2"
    tar xjf "$NAME.tar.bz2"
    rm -f "$NAME.tar.bz2"
  fi
  echo "ASR model ready: $M/$NAME"
else
  echo "Optional ASR not installed. The engine will use its built-in pause/syllable timing fallback."
fi

echo "Setup complete. CPU cores: $(nproc 2>/dev/null || echo unknown)"
