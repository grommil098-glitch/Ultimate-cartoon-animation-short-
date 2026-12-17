#!/usr/bin/env bash
# Render a project on your own computer (free, no Claude needed).
#   bash scripts/render_local.sh <project_folder> [--res 720] [--format portrait|landscape]
# The folder needs script.txt, voice.mp3|wav|m4a and story.json (see PROGRESS.md).
set -e
P="${1:?usage: bash scripts/render_local.sh <project_folder> [--res 720] [--format portrait]}"; shift || true
[ $# -eq 0 ] && set -- --res 720 --format portrait
cd "$(dirname "$0")/.."
python3 scripts/check_dependencies.py || bash scripts/setup.sh
python3 -m engine all "$P" "$@"
echo "Done. Your MP4 is in $P/out/"
