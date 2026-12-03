#!/usr/bin/env python3
"""The judge, played by hand, for the time before fig could judge itself.

It applies the two gates the spec gives the judge (rules R-401 and R-402), with
the working tree in place of a checked-out commit:

    python bootstrap/manual_judge.py test C-101 C-102     # test gate
    python bootstrap/manual_judge.py build C-102 --verified C-101   # build gate
    python bootstrap/manual_judge.py lock                 # write the lock file

Locks are kept in bootstrap/locks.json as {path: git content fingerprint}.
This file is a record of the bootstrap; fig's own judge replaces it.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCKS = ROOT / "bootstrap" / "locks.json"
TEST_DIR = ROOT / "tests" / "spec"


def examples_by_item() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for path in sorted((ROOT / "spec").rglob("*.md")):
        current = None
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^## +(E-\d+) ", line)
            if m:
                current = m.group(1)
                continue
            if line.startswith("## "):
                current = None
            m = re.match(r"^Checks: *(\S+)", line)
            if current and m:
                out.setdefault(m.group(1), []).append(current)
    return out


def slug(item: str) -> str:
    return item.lower().replace("-", "_")


def test_files(item: str) -> list[Path]:
    s = f"test_{slug(item)}"
    return sorted(p for p in TEST_DIR.iterdir()
                  if p.is_file() and (p.stem == s or p.stem.startswith(s + "_")))


def fingerprint(path: Path) -> str:
    return subprocess.run(["git", "hash-object", str(path)], cwd=ROOT,
                          capture_output=True, text=True, check=True).stdout.strip()


def run(cmd: list[str]) -> tuple[int, str]:
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr)[-4000:]


def gate_test(item: str, examples: list[str]) -> tuple[str, str]:
    files = test_files(item)
    if not files:
        return "NO_TESTS", ""
    text = "\n".join(p.read_text(encoding="utf-8") for p in files)
    missing = [e for e in examples if not re.search(re.escape(e) + r"(?!\d)", text)]
    if missing:
        return "UNTRACED_EXAMPLE", " ".join(missing)
    code, out = run([sys.executable, "-m", "pytest", "--collect-only", "-q", *map(str, files)])
    if code != 0:
        return "COLLECT_FAILED", out
    return "PASS", f"{len(files)} file(s), {len(examples)} example(s)"


def gate_build(item: str, locks: dict[str, str], verified: list[str]) -> tuple[str, str]:
    own = [str(p.relative_to(ROOT)) for p in test_files(item)]
    if not own:
        return "NO_TESTS", ""
    regression = [p for v in verified if v != item for p in
                  (str(f.relative_to(ROOT)) for f in test_files(v))]
    broken = [p for p in own + regression
              if p not in locks or not (ROOT / p).exists() or fingerprint(ROOT / p) != locks[p]]
    if broken:
        return "LOCK_BROKEN", " ".join(broken)
    code, out = run([sys.executable, "-m", "pytest", "-q", "tests/unit"])
    if code != 0:
        return "CHECK_FAILED", out
    code, out = run([sys.executable, "-m", "pytest", "-q", *own])
    if code != 0:
        return "TESTS_FAILED", out
    if regression:
        code, out = run([sys.executable, "-m", "pytest", "-q", *regression])
        if code != 0:
            return "REGRESSION_FAILED", out
    return "PASS", out.strip().splitlines()[-1] if out.strip() else ""


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    mode, items = argv[0], argv[1:]
    locks = json.loads(LOCKS.read_text()) if LOCKS.exists() else {}
    if mode == "lock":
        locks = {str(p.relative_to(ROOT)): fingerprint(p)
                 for p in sorted(TEST_DIR.glob("test_*.py"))}
        LOCKS.write_text(json.dumps(locks, indent=1, sort_keys=True) + "\n")
        print(f"locked {len(locks)} files")
        return 0
    verified: list[str] = []
    if "--verified" in items:
        i = items.index("--verified")
        verified = [v for v in items[i + 1].split(",") if v]
        items = items[:i]
    examples = examples_by_item()
    failed = 0
    for item in items:
        if mode == "test":
            code, detail = gate_test(item, examples.get(item, []))
        else:
            code, detail = gate_build(item, locks, verified)
        print(f"{item}.{mode} {'PASS' if code == 'PASS' else 'FAIL ' + code}  {detail if code == 'PASS' or mode == 'test' else ''}")
        if code != "PASS":
            failed += 1
            if mode == "build":
                print(detail)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
