#!/usr/bin/env python3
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
