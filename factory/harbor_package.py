"""Assemble Harbor 0.25.x task packages from a catalog spec.

Layout (Harbor 0.25 template, verified against ``harbor init --task``):

    <task_dir>/
      task.toml                  schema_version 1.4, base_commit in [metadata]
      instruction.md             the requirement text (only file the agent sees)
      README.md                  task summary + validation summary
      environment/Dockerfile     builds /app from pallets/click at base_commit
      tests/Dockerfile           verifier image (pytest)
      tests/test.sh              verifier entry: applies test patch, runs
                                 fail_to_pass + pass_to_pass, writes reward
      tests/run_script.sh        thin wrapper over test.sh (guide's name)
      tests/compute_reward.py    JUnit-XML -> reward per the guide's rules
      tests/test_patch.diff      the feature tests (SWE-bench style)
      tests/fail_to_pass.json    feature-test node IDs
      tests/pass_to_pass.json    regression files/dirs that must keep passing
      solution/solve.sh          oracle entry: applies solution.patch
      solution/apply_patch.sh    same step under the guide's name
      solution/solution.patch    the reference implementation

Reward rules (participant guide):
  * 0.0 if any regression (pass_to_pass) test fails;
  * 1.0 if every feature (fail_to_pass) test passes;
  * otherwise the share of passing feature tests;
  * a crash / no JUnit output is reported as reward null in the JSON
    summary (environmental failure, not a 0.0);
  * null also when the regression set is empty or matches no test in
    the report: a task with no regression checks is not scored.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .catalog import BASE_COMMIT, BASE_TAG, LICENSE, REPO_URL, FeatureSpec

TASK_TOML = """schema_version = "1.4"
artifacts = []

[task]
name = "{name}"
version = "1.0.0"
description = "{description}"
authors = [{{name = "K. Sasikumar Yadav", email = "kommamani012@gmail.com"}}]
keywords = ["click", "python", "cli", "feature-development", "innodata"]

[metadata]
base_commit = "{base_commit}"
base_tag = "{base_tag}"
repository = "{repo_url}"
license = "{license}"
task_id = "{task_id}"

[verifier]
timeout_sec = 600.0
environment_mode = "separate"
collect = []

[verifier.env]

[agent]
timeout_sec = 600.0

[environment]
network_mode = "public"
build_timeout_sec = 600.0
os = "linux"
mcp_servers = []

[environment.env]

[solution.env]
"""

ENV_DOCKERFILE = """# Environment image: pallets/click at release tag {tag}
# (commit {commit}). The commit is pinned twice: the checkout below
# verifies HEAD equals the recorded base_commit, and task.toml records
# the same hash under [metadata] base_commit.
FROM python:3.12-slim

RUN apt-get update \\
    && apt-get install -y --no-install-recommends git \\
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN git clone {repo_url}.git . \\
    && git checkout {commit} \\
    && test "$(git rev-parse HEAD)" = "{commit}"

# flit_core is click's build backend (pyproject [build-system]); install
# it explicitly so the editable install is deterministic.
RUN pip install --no-cache-dir "flit_core==3.12.0" \\
    && pip install --no-cache-dir -e . "pytest==9.2.0"
"""

TESTS_DOCKERFILE = """# Verifier image: only the test runner. The task's tests/ directory is
# copied to /tests; /app (the agent environment) is mounted at run time.
FROM python:3.12-slim

RUN pip install --no-cache-dir "pytest==9.2.0"

WORKDIR /app

COPY . /tests/
"""

SOLVE_SH = """#!/bin/bash
# Oracle: apply the reference solution to the repo at /app.
set -e
cd /app
git apply /solution/solution.patch
"""

APPLY_PATCH_SH = """#!/bin/bash
# Apply the reference solution patch (same step as solve.sh, under the
# participant guide's file name).
set -e
cd /app
git apply /solution/solution.patch
"""

TEST_SH = """#!/bin/bash
# Verifier entry (Harbor runs this from the working directory /app with
# /tests and /solution mounted). Applies the feature-test patch, runs the
# fail_to_pass and pass_to_pass sets, and writes the reward.
set -u
cd /app
git apply /tests/test_patch.diff
mkdir -p /logs/verifier
FTP=$(python3 -c "import json; print(' '.join(json.load(open('/tests/fail_to_pass.json'))))")
PTP=$(python3 -c "import json; print(' '.join(json.load(open('/tests/pass_to_pass.json'))))")
python3 -m pytest $FTP $PTP -q -p no:cacheprovider \\
    --junitxml=/logs/verifier/junit.xml > /logs/verifier/pytest.log 2>&1 || true
python3 /tests/compute_reward.py \\
    /logs/verifier/junit.xml \\
    /tests/fail_to_pass.json \\
    /tests/pass_to_pass.json \\
    /logs/verifier/reward.txt \\
    /logs/verifier/summary.json
cat /logs/verifier/reward.txt
"""

RUN_SCRIPT_SH = """#!/bin/bash
# Participant-guide name for the verifier entry; delegates to test.sh
# (the entry Harbor 0.25 actually executes).
set -e
exec /tests/test.sh
"""

COMPUTE_REWARD_PY = '''#!/usr/bin/env python3
"""Compute the Harbor reward from a pytest JUnit-XML report.

Usage: compute_reward.py <junit.xml> <fail_to_pass.json> <pass_to_pass.json>
                         <reward.txt> <summary.json>

Reward rules (participant guide):
  * 0.0  if any pass_to_pass test fails (or errors / is skipped unexpectedly);
  * 1.0  if every fail_to_pass test passes;
  * else the share of passing fail_to_pass tests.
A missing or unparsable JUnit file means the run crashed: reward.txt gets
"null" and the summary records the environmental failure.
An empty pass_to_pass set, or one that matches no test in the report,
is also scored "null": a task with no regression checks is not scored,
so a reference solution can never earn 1.0 on feature tests alone.
"""

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def node_id(case: ET.Element) -> str:
    """Reconstruct a pytest node id from a JUnit testcase element."""
    file = case.get("file", "")
    name = case.get("name", "")
    classname = case.get("classname", "")
    if file:
        return f"{file}::{name}"
    return f"{classname}::{name}"


def load_set(path: Path) -> list[str]:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str]) -> int:
    junit_path, ftp_path, ptp_path, reward_path, summary_path = (
        Path(a) for a in argv[1:6]
    )
    fail_to_pass = load_set(ftp_path)
    pass_to_pass = load_set(ptp_path)
    summary: dict = {
        "fail_to_pass": {"total": len(fail_to_pass), "passed": 0, "failed": []},
        "pass_to_pass": {"total": 0, "passed": 0, "failed": []},
        "reward": None,
        "error": None,
    }

    if not junit_path.exists():
        summary["error"] = "junit xml missing: test run crashed before reporting"
        Path(reward_path).write_text("null", encoding="utf-8")
        Path(summary_path).write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return 0

    try:
        root = ET.parse(junit_path).getroot()
    except ET.ParseError as exc:
        summary["error"] = f"junit xml unparsable: {exc}"
        Path(reward_path).write_text("null", encoding="utf-8")
        Path(summary_path).write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return 0

    results: dict[str, str] = {}
    for case in root.iter("testcase"):
        status = "passed"
        if case.find("failure") is not None or case.find("error") is not None:
            status = "failed"
        elif case.find("skipped") is not None:
            status = "skipped"
        results[node_id(case)] = status

    def matches(entry: str, nid: str) -> bool:
        # pass_to_pass entries are files, directories, or exact node ids.
        if entry.endswith(".py"):
            return nid.startswith(entry + "::")
        if entry.endswith("/"):
            return nid.startswith(entry)
        return nid == entry

    ftp_status = {}
    for nid in fail_to_pass:
        st = results.get(nid, "missing")
        ftp_status[nid] = st
        if st == "passed":
            summary["fail_to_pass"]["passed"] += 1
        else:
            summary["fail_to_pass"]["failed"].append({"nodeid": nid, "status": st})

    ptp_failed: list[dict] = []
    ptp_total = 0
    ptp_passed = 0
    for nid, st in results.items():
        if any(matches(entry, nid) for entry in pass_to_pass):
            ptp_total += 1
            if st == "passed":
                ptp_passed += 1
            else:
                ptp_failed.append({"nodeid": nid, "status": st})
    summary["pass_to_pass"] = {
        "total": ptp_total,
        "passed": ptp_passed,
        "failed": ptp_failed,
    }

    if not pass_to_pass or ptp_total == 0:
        summary["error"] = (
            "no regression tests found or matched: pass_to_pass is empty "
            "or matches nothing in the report; task not scored"
        )
        Path(reward_path).write_text("null", encoding="utf-8")
        Path(summary_path).write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return 0

    if ptp_failed:
        reward = 0.0
    elif summary["fail_to_pass"]["passed"] == len(fail_to_pass):
        reward = 1.0
    elif len(fail_to_pass) == 0:
        reward = 0.0
    else:
        reward = summary["fail_to_pass"]["passed"] / len(fail_to_pass)
    summary["reward"] = reward
    Path(reward_path).write_text(str(reward), encoding="utf-8")
    Path(summary_path).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
'''

README_MD = """# {name}

{title}

- **Starter repo:** [{repo}]({repo_url}) at release tag `{tag}`
  (commit `{commit}`).
- **Area:** {area}
- **Feature tests (fail_to_pass):** {n_ftp} tests in `{test_file}` — they
  fail on the baseline and pass with the reference solution.
- **Regression checks (pass_to_pass):** {ptp}
- **Validation:** `harbor run -p . -a nop` must yield reward `0.0`
  (feature tests fail, regressions pass); `harbor run -p . -a oracle`
  must yield reward `1.0` (everything passes). See `../../validation/`
  in the factory repo for the recorded runs.

## Files

- `instruction.md` — the requirement text shown to the evaluated agent.
- `solution/solution.patch` — the reference implementation (applied by
  `solution/solve.sh` for the oracle run).
- `tests/test_patch.diff` — the feature tests (applied by `tests/test.sh`).
- `tests/fail_to_pass.json`, `tests/pass_to_pass.json` — the two test sets.
- `environment/Dockerfile` — builds `/app` from the recorded commit.
- `tests/Dockerfile` — the verifier image (pytest only).
"""


def write_package(spec: FeatureSpec, work_root: Path, out_root: Path) -> Path:
    """Write one Harbor task package. Returns the task directory."""
    # Validate the factory inputs BEFORE touching the existing package:
    # a missing patch used to be discovered only after the old package
    # had already been deleted.
    work_dir = work_root / spec.task_id
    for needed in ("solution.patch", "test_patch.diff"):
        if not (work_dir / needed).is_file():
            raise FileNotFoundError(
                f"missing factory input: {work_dir / needed} "
                f"(run from a checkout that includes work/)"
            )
    task_dir = out_root / f"{spec.task_id}_{spec.slug}"
    if task_dir.exists():
        shutil.rmtree(task_dir)
    (task_dir / "environment").mkdir(parents=True)
    (task_dir / "tests").mkdir(parents=True)
    (task_dir / "solution").mkdir(parents=True)

    (task_dir / "task.toml").write_text(
        TASK_TOML.format(
            name=spec.name,
            description=spec.title,
            base_commit=BASE_COMMIT,
            base_tag=BASE_TAG,
            repo_url=REPO_URL,
            license=LICENSE,
            task_id=spec.task_id,
        ),
        encoding="utf-8",
    )
    (task_dir / "instruction.md").write_text(spec.instruction, encoding="utf-8")
    (task_dir / "README.md").write_text(
        README_MD.format(
            name=spec.name,
            title=spec.title,
            repo="pallets/click",
            repo_url=REPO_URL,
            tag=BASE_TAG,
            commit=BASE_COMMIT,
            area=spec.area,
            n_ftp=len(spec.fail_to_pass),
            test_file=spec.test_file,
            ptp=", ".join(f"`{p}`" for p in spec.pass_to_pass),
        ),
        encoding="utf-8",
    )
    (task_dir / "environment" / "Dockerfile").write_text(
        ENV_DOCKERFILE.format(tag=BASE_TAG, commit=BASE_COMMIT, repo_url=REPO_URL),
        encoding="utf-8",
    )
    (task_dir / "tests" / "Dockerfile").write_text(TESTS_DOCKERFILE, encoding="utf-8")
    (task_dir / "tests" / "test.sh").write_text(TEST_SH, encoding="utf-8")
    (task_dir / "tests" / "run_script.sh").write_text(RUN_SCRIPT_SH, encoding="utf-8")
    (task_dir / "tests" / "compute_reward.py").write_text(
        COMPUTE_REWARD_PY, encoding="utf-8"
    )
    (task_dir / "tests" / "fail_to_pass.json").write_text(
        json.dumps(spec.fail_to_pass, indent=2) + "\n", encoding="utf-8"
    )
    (task_dir / "tests" / "pass_to_pass.json").write_text(
        json.dumps(spec.pass_to_pass, indent=2) + "\n", encoding="utf-8"
    )
    (task_dir / "solution" / "solve.sh").write_text(SOLVE_SH, encoding="utf-8")
    (task_dir / "solution" / "apply_patch.sh").write_text(
        APPLY_PATCH_SH, encoding="utf-8"
    )

    work_dir = work_root / spec.task_id
    shutil.copyfile(work_dir / "solution.patch", task_dir / "solution" / "solution.patch")
    shutil.copyfile(work_dir / "test_patch.diff", task_dir / "tests" / "test_patch.diff")

    for script in (
        task_dir / "solution" / "solve.sh",
        task_dir / "solution" / "apply_patch.sh",
        task_dir / "tests" / "test.sh",
        task_dir / "tests" / "run_script.sh",
    ):
        script.chmod(0o755)
    return task_dir


def generate_all(work_root: Path, out_root: Path, specs) -> list[Path]:
    """Generate every package. Returns the list of task directories."""
    return [write_package(spec, work_root, out_root) for spec in specs]
