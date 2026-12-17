#!/usr/bin/env python3
"""Package integrity check (V12). Fails when the docs promise something the package does not contain.

    python3 scripts/package_check.py [--root DIR]

Checks: SKILL.md frontmatter and size; every file path named in the docs exists; every `engine <command>`
named in the docs is a real command; all Python compiles; example JSON parses; third-party imports are listed
in requirements.txt; version strings agree; no stray caches or empty files. Exit code 1 on any FAIL.
No Skia or network needed.
"""
from __future__ import annotations
import ast, json, os, re, sys
from pathlib import Path

DOC_GLOBS = ["SKILL.md", "README.md", "references/*.md", "examples/*/README.md", "V*_CHANGELOG.md", "V*_TEST_REPORT.md"]
# files that exist only inside a user's project folder at run time, or are written by the engine
RUNTIME_OK = {"script.txt", "story.json", "timing.json", "storyboard.md", "PROJECT_NOTES.md", "mix.wav", "mix_raw.wav", "mouth.json",
              "prop_request.md", "prop_request_auto.md", "PROP_REQUEST_TEMPLATE.md", "FREE_PASTE_1_START.md", "FREE_PASTE_2_GUIDE.md", "story_part1.json", "story_part2.json", "story_part3.json", "video.mp4", "voice.wav", "voice.mp3", "voice.m4a", "timing.json", "parts.txt", "gap.wav"}
RUNTIME_PREFIX = ("out/", "work/", "<", "~", "/", "part", "sheet_", "storyboard", "segs")
STDLIB = set(getattr(sys, "stdlib_module_names", ())) | {"__future__"}
IMPORT_TO_PIP = {"skia": "skia-python", "soundfile": "soundfile", "numpy": "numpy", "scipy": "scipy", "sherpa_onnx": "sherpa-onnx"}
OPTIONAL_IMPORTS = {"sherpa_onnx"}  # optional ASR, installed on request only


class Report:
    def __init__(self): self.rows = []
    def add(self, level, name, detail=""): self.rows.append((level, name, detail))
    def fails(self): return [r for r in self.rows if r[0] == "FAIL"]


def commands_in_main(root):
    src = (root / "engine" / "__main__.py").read_text(encoding="utf-8")
    doc = ast.get_docstring(ast.parse(src), clean=False) or ""
    return {m.group(1) for m in re.finditer(r"^\s{2}([a-z]+)\s", doc, re.M)}


SKILL_ID = "ultimate-cartoon-shorts-engine"


def check_frontmatter(root, rep):
    p = root / "SKILL.md"
    if not p.exists(): rep.add("FAIL", "SKILL.md", "missing"); return
    t = p.read_text(encoding="utf-8")
    m = re.match(r"---\nname:\s*(.+)\ndescription:\s*(.+)\n---", t)
    if not m: rep.add("FAIL", "SKILL.md frontmatter", "needs 'name:' and 'description:' between --- lines"); return
    name, desc = m.group(1).strip(), m.group(2).strip()
    if not re.fullmatch(r"[a-z0-9-]{1,64}", name):
        rep.add("FAIL", "skill name", f"{name!r} must be lowercase letters, digits and hyphens (max 64)")
    elif name != SKILL_ID:
        rep.add("FAIL", "skill name", f"frontmatter name {name!r} differs from the documented V13 skill id '{SKILL_ID}'")
    elif name != root.name:
        rep.add("WARN", "skill name", f"skill id '{name}' differs from folder '{root.name}' (expected: the V13 ZIP ships it as its own folder)")
    else:
        rep.add("PASS", "skill name", name)
    rep.add("PASS" if len(desc) <= 1024 else "FAIL", "description length", f"{len(desc)} characters (max 1024)")
    kb = len(t.encode("utf-8")) / 1024
    rep.add("PASS" if kb <= 20 else "WARN" if kb <= 32 else "FAIL", "SKILL.md size", f"{kb:.1f} KB (keep under 20 KB; move detail into references/)")


def doc_files(root):
    seen = []
    for g in DOC_GLOBS: seen += sorted(root.glob(g))
    return seen


def check_paths(root, rep):
    pat = re.compile(r"`([^`\n]+)`")
    path_like = re.compile(r"^(?:\.?/)?(?:engine|scripts|references|examples|fonts)/[A-Za-z0-9_./-]+$|^[A-Za-z0-9_-]+\.(?:py|md|sh|txt|json)$")
    bad = []
    for doc in doc_files(root):
        if doc.name.startswith("V") and ("CHANGELOG" in doc.name or "TEST_REPORT" in doc.name): continue  # historical notes may name removed files
        for tok in pat.findall(doc.read_text(encoding="utf-8")):
            tok = tok.strip().rstrip(".,;:")
            if not path_like.match(tok): continue
            if any(c in tok for c in "*<>{}") or tok.endswith("/") or "..." in tok: continue
            if tok in RUNTIME_OK or tok.startswith(RUNTIME_PREFIX): continue
            candidates = [root / tok, doc.parent / tok, root / "references" / tok, root / "scripts" / tok, root / "engine" / tok]
            if not any(c.exists() for c in candidates): bad.append(f"{doc.relative_to(root)}: `{tok}`")
    rep.add("FAIL" if bad else "PASS", "paths named in the docs exist", "; ".join(sorted(set(bad))[:12]) if bad else f"checked {len(doc_files(root))} docs")


def check_commands(root, rep):
    real = commands_in_main(root)
    if not real: rep.add("FAIL", "CLI commands", "could not read the command list from engine/__main__.py"); return
    bad = []
    for doc in doc_files(root):
        if "CHANGELOG" in doc.name or "TEST_REPORT" in doc.name: continue
        text = doc.read_text(encoding="utf-8")
        used = [m.group(1) for m in re.finditer(r"python3 -m engine ([a-z]+)\b", text)]
        used += [m.group(1) for span in re.findall(r"`([^`\n]+)`", text) for m in [re.match(r"engine ([a-z]+)\b", span.strip())] if m]
        bad += [f"{doc.relative_to(root)}: engine {c}" for c in used if c not in real]
    rep.add("FAIL" if bad else "PASS", "engine commands named in the docs exist", "; ".join(sorted(set(bad))[:10]) if bad else f"commands: {', '.join(sorted(real))}")


def check_python(root, rep):
    bad = []; imports = set()
    for p in sorted(list((root / "engine").glob("*.py")) + list((root / "scripts").glob("*.py"))):
        try: tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p)); compile(tree, str(p), "exec")
        except SyntaxError as e: bad.append(f"{p.relative_to(root)}:{e.lineno}"); continue
        if p.parent.name == "engine":
            for n in ast.walk(tree):
                if isinstance(n, ast.Import): imports |= {a.name.split(".")[0] for a in n.names}
                elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module: imports.add(n.module.split(".")[0])
    rep.add("FAIL" if bad else "PASS", "python files compile", ", ".join(bad) if bad else "all engine/ and scripts/ files")
    req = root / "requirements.txt"
    if not req.exists(): rep.add("FAIL", "requirements.txt", "missing"); return
    listed = {re.split(r"[<>=!~\[ ;]", l.strip(), 1)[0].lower().replace("_", "-") for l in req.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")}
    third = {i for i in imports if i not in STDLIB and i != "engine" and i not in OPTIONAL_IMPORTS}
    missing = [f"{i} (pip: {IMPORT_TO_PIP.get(i, i)})" for i in sorted(third) if IMPORT_TO_PIP.get(i, i).lower() not in listed]
    rep.add("FAIL" if missing else "PASS", "third-party imports are in requirements.txt", ", ".join(missing) if missing else ", ".join(sorted(third)))


def check_examples(root, rep):
    bad = []; n = 0
    for d in sorted((root / "examples").glob("*/")):
        if not d.is_dir(): continue
        n += 1
        for need in ("script.txt", "story.json"):
            if not (d / need).exists(): bad.append(f"{d.name}/{need} missing")
        try: json.loads((d / "story.json").read_text(encoding="utf-8"))
        except Exception as e: bad.append(f"{d.name}/story.json invalid: {e}")
    rep.add("FAIL" if bad or n == 0 else "PASS", "examples are complete and valid JSON", "; ".join(bad) if bad else f"{n} examples")


def check_versions(root, rep):
    src = (root / "engine" / "render.py").read_text(encoding="utf-8")
    m = re.search(r'VERSION = "v(\d+)-[\d.]+"', src)
    if not m: rep.add("FAIL", "engine version", "VERSION not found in engine/render.py"); return
    engine_major = m.group(1); engine_ver = re.search(r'VERSION = "([^"]+)"', src).group(1)
    skill = (root / "SKILL.md").read_text(encoding="utf-8")
    v13 = re.search(r"Version\s*13\b", skill) is not None or "V13" in skill
    rep.add("PASS" if v13 else "FAIL", "project version", f"SKILL.md title must state V13; engine frame version stays '{engine_ver}' (no renderer change yet)")
    rep.add("PASS" if (root / "V13_CHANGELOG.md").exists() else "FAIL", "changelog for this version", "V13_CHANGELOG.md")


def check_hygiene(root, rep):
    bad = []
    for p in root.rglob("*"):
        rel = p.relative_to(root)
        if "__pycache__" in rel.parts or p.suffix == ".pyc" or p.name in (".DS_Store", "Thumbs.db"): bad.append(f"stray {rel}")
        elif p.is_file() and p.stat().st_size == 0 and p.name != "__init__.py": bad.append(f"empty {rel}")
    rep.add("FAIL" if bad else "PASS", "no caches or empty files", "; ".join(bad[:8]) if bad else "clean")
    sh = root / "scripts" / "setup.sh"
    if sh.exists(): rep.add("PASS" if os.access(sh, os.X_OK) or os.name == "nt" else "WARN", "setup.sh executable", "run it with 'bash scripts/setup.sh' either way")


def run(root):
    root = Path(root).resolve(); rep = Report()
    for fn in (check_frontmatter, check_paths, check_commands, check_python, check_examples, check_versions, check_hygiene): fn(root, rep)
    return rep


def main():
    root = Path(__file__).resolve().parents[1]
    if "--root" in sys.argv: root = Path(sys.argv[sys.argv.index("--root") + 1])
    rep = run(root)
    for level, name, detail in rep.rows: print(f"[{level:4s}] {name}" + (f": {detail}" if detail else ""))
    n = len(rep.fails()); print(f"\npackage check: {'FAILED (' + str(n) + ')' if n else 'OK'}")
    sys.exit(1 if n else 0)


if __name__ == "__main__":
    main()
