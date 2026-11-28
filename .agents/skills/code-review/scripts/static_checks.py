#!/usr/bin/env python
"""Run available project static checks for the selected applications."""

import argparse
import ast
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def check_backend():
    """Parse Python sources without creating bytecode files."""
    if sys.version_info < (3, 12):
        print("UNAVAILABLE backend: Python 3.12+ is required; invoke this script with that interpreter.", flush=True)
        return False
    paths = [ROOT / "backend" / name for name in ("src", "tests", "migrations")]
    files = sorted(path for directory in paths if directory.exists() for path in directory.rglob("*.py"))
    failures = 0
    for path in files:
        try:
            ast.parse(path.read_bytes(), filename=str(path))
        except (SyntaxError, OSError, ValueError) as exc:
            print(f"FAIL {path.relative_to(ROOT)}: {exc}", flush=True)
            failures += 1
    if not files:
        print("UNAVAILABLE backend: no Python files found.", flush=True)
        return False
    print(f"{'FAIL' if failures else 'PASS'} backend: Python syntax ({len(files)} files, {failures} errors).", flush=True)
    return failures == 0


def check_frontend():
    """Run the configured ESLint and TypeScript checks without installing packages."""
    frontend = ROOT / "frontend"
    npm = shutil.which("npm.cmd" if sys.platform == "win32" else "npm")
    if not npm or not (frontend / "node_modules" / ".bin").is_dir():
        print("UNAVAILABLE frontend: npm or local dependencies are missing.", flush=True)
        return False
    results = []
    for label, args in (
        ("ESLint", [npm, "run", "lint"]),
        ("TypeScript", [npm, "exec", "--", "tsc", "--noEmit", "--incremental", "false"]),
    ):
        print(f"RUN frontend {label}: {' '.join(args[1:])}", flush=True)
        try:
            result = subprocess.run(args, cwd=frontend, check=False)
            passed = result.returncode == 0
        except OSError as exc:
            print(f"UNAVAILABLE frontend {label}: {exc}", flush=True)
            passed = False
        print(f"{'PASS' if passed else 'FAIL'} frontend {label}", flush=True)
        results.append(passed)
    return all(results)


def main():
    """Select checks explicitly and return nonzero for failure or unavailable checks."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", action="store_true", help="check backend Python syntax")
    parser.add_argument("--frontend", action="store_true", help="run frontend lint and TypeScript checks")
    args = parser.parse_args()
    if not (args.backend or args.frontend):
        parser.error("select --backend, --frontend, or both")
    results = []
    if args.backend:
        results.append(check_backend())
    if args.frontend:
        results.append(check_frontend())
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
