#!/usr/bin/env python3
"""Free-plan checkpoint helper. Saves progress so a cut-off chat can resume in a new one.

  python3 scripts/checkpoint.py <P> --stage "4 Script" --status DONE --next "write storyboard.md" [--note "..."]
  python3 scripts/checkpoint.py <P> --show
  python3 scripts/checkpoint.py <P> --zip        # <P>.zip without caches, work/ frames, or old renders
"""
import argparse, datetime, os, sys, zipfile

STATUSES = ("NOT STARTED", "IN PROGRESS", "DONE", "FAILED", "BLOCKED", "NEEDS VERIFICATION")
SKIP_DIRS = {"__pycache__", ".git"}
SKIP_UNDER_WORK = ("frames", "seg", "cache")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project")
    ap.add_argument("--stage"); ap.add_argument("--status", default="DONE", choices=STATUSES)
    ap.add_argument("--next"); ap.add_argument("--note", default="")
    ap.add_argument("--show", action="store_true"); ap.add_argument("--zip", action="store_true")
    a = ap.parse_args(); P = os.path.abspath(a.project); os.makedirs(P, exist_ok=True)
    f = os.path.join(P, "PROGRESS.md")
    if a.show:
        print(open(f, encoding="utf-8").read() if os.path.exists(f) else "no PROGRESS.md - new project"); return 0
    if a.stage:
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        files = sorted(x for x in os.listdir(P) if os.path.isfile(os.path.join(P, x)))
        new = not os.path.exists(f)
        with open(f, "a", encoding="utf-8") as h:
            if new: h.write("# PROGRESS (say RESUME in a new chat)\n\n")
            h.write(f"## {stamp} - {a.stage}: {a.status}\n- files: {', '.join(files)}\n")
            if a.note: h.write(f"- note: {a.note}\n")
            h.write(f"- next: {a.next or 'ask the user'}\n\n")
        print("checkpoint saved:", f)
    if a.zip:
        out = P.rstrip("/") + ".zip"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for root, dirs, fs in os.walk(P):
                rel = os.path.relpath(root, P).split(os.sep)
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (rel[0] == "work" and d in SKIP_UNDER_WORK)]
                for n in fs:
                    z.write(os.path.join(root, n), os.path.join(os.path.basename(P), os.path.relpath(os.path.join(root, n), P)))
        print("zip:", out, round(os.path.getsize(out) / 1024), "KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
