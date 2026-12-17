#!/usr/bin/env python3
"""Build a clean, verified release zip (V12).

    python3 scripts/build_zip.py [--out DIR]

1. removes caches, 2. runs the package check, 3. writes <folder>-v<N>.zip with ONE top-level folder (the layout
skill uploads expect) and executable scripts, 4. unzips it again and re-runs the package check on the copy.
"""
from __future__ import annotations
import os, re, shutil, stat, subprocess, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import package_check  # noqa: E402


def clean(root):
    for p in list(root.rglob("__pycache__")): shutil.rmtree(p, ignore_errors=True)
    for p in list(root.rglob("*.pyc")): p.unlink()


def main():
    out_dir = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT.parent
    clean(ROOT)
    rep = package_check.run(ROOT)
    for level, name, detail in rep.rows:
        if level != "PASS": print(f"[{level}] {name}: {detail}")
    if rep.fails(): raise SystemExit("package check failed; no zip written")
    ver = re.search(r'VERSION = "v(\d+)-(\d+)\.(\d+)"', (ROOT / "engine" / "render.py").read_text(encoding="utf-8"))
    label = f"{ver.group(1)}.{ver.group(2)}"   # "v12-2.0" -> 12.2
    zpath = out_dir / f"{ROOT.name}-v{label}.zip"
    if zpath.exists(): zpath.unlink()
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(ROOT.rglob("*")):
            if p.is_dir(): continue
            info = zipfile.ZipInfo.from_file(p, Path(ROOT.name) / p.relative_to(ROOT))
            info.compress_type = zipfile.ZIP_DEFLATED
            exe = p.suffix == ".sh" or p.name == "setup.sh"
            info.external_attr = ((0o755 if exe else 0o644) | stat.S_IFREG) << 16
            z.writestr(info, p.read_bytes())
    with zipfile.ZipFile(zpath) as z:
        bad = z.testzip(); tops = {n.split("/")[0] for n in z.namelist()}
    if bad or tops != {ROOT.name}: raise SystemExit(f"zip verification failed (corrupt member {bad}, top-level {tops})")
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(zpath) as z: z.extractall(td)
        copy = Path(td) / ROOT.name
        rep2 = package_check.run(copy)
        if rep2.fails(): raise SystemExit("package check failed on the unzipped copy: " + "; ".join(f"{n}: {d}" for l, n, d in rep2.fails()))
    print(f"built {zpath} ({zpath.stat().st_size / 1024:.0f} KB); package check passed on the unzipped copy")


if __name__ == "__main__":
    main()
