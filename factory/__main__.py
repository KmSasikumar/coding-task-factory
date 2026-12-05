"""CLI entry point for the Coding Task Factory.

Usage (from the repo root):

    python -m factory generate            # write all 5 Harbor packages
    python -m factory leakage             # leakage check only
    python -m factory run                 # full lifecycle (needs a baseline
                                          # clone at ../click-baseline and a
                                          # pytest in ../.venv-baseline)

``generate`` and ``leakage`` need no Docker, no Harbor, no network: they
only read the catalog and the captured patches under ``work/`` and write
files. ``run`` additionally executes pytest and Harbor.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import harbor_package, leakage
from .catalog import BY_ID, SPECS
from .pipeline import Pipeline, run_all

REPO_ROOT = Path(__file__).resolve().parent.parent
# The captured patches ship inside the repo (work/); a sibling ../work
# from the original build layout is still honoured as a fallback, so
# older checkouts keep working.
WORK_ROOT = REPO_ROOT / "work" if (REPO_ROOT / "work").is_dir() else REPO_ROOT.parent / "work"
OUT_ROOT = REPO_ROOT / "tasks"


def cmd_generate() -> int:
    dirs = harbor_package.generate_all(WORK_ROOT, OUT_ROOT, SPECS)
    for d in dirs:
        print(f"wrote {d}")
    return 0


def cmd_leakage() -> int:
    failed = 0
    for spec in SPECS:
        leaked = leakage.check_spec(spec, WORK_ROOT)
        status = "FAIL" if leaked else "pass"
        if leaked:
            failed += 1
        print(f"{spec.task_id}: {status} ({len(leaked)} leaked lines)")
        for line in leaked:
            print(f"  leaked: {line}")
    return 1 if failed else 0


def cmd_run() -> int:
    baseline_clone = REPO_ROOT.parent / "click-baseline"
    pytest_bin = str(REPO_ROOT.parent / ".venv-baseline" / "bin" / "pytest")
    harbor_bin = str(REPO_ROOT.parent / ".venv-factory" / "bin" / "harbor")
    summary = run_all(REPO_ROOT, baseline_clone, WORK_ROOT, OUT_ROOT,
                      pytest_bin, harbor_bin)
    print(json.dumps(summary, indent=2))
    failed = any(
        stage["status"] == "fail"
        for stages in summary.values() for stage in stages
    )
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "generate":
        return cmd_generate()
    if cmd == "leakage":
        return cmd_leakage()
    if cmd == "run":
        return cmd_run()
    print(f"unknown command: {cmd}\n{__doc__}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
