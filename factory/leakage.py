"""Leakage check: the instruction must not contain the solution.

Rule: no added source line from the reference solution patch longer than
30 characters may appear in the task's ``instruction.md``. Short fragments
(public API names, keywords) are part of the requirement itself and are
allowed; a whole implementation line leaking into the prompt is not.

The check reads the added (``+``) lines of ``solution.patch``, strips the
leading ``+``, ignores blank lines, docstrings-only lines and lines of
30 characters or fewer, and searches for each remaining line verbatim in
the instruction text.
"""

from __future__ import annotations

from pathlib import Path

MIN_LEAK_LEN = 30


def solution_added_lines(patch_path: Path) -> list[str]:
    """Added source lines of a unified diff, excluding diff headers."""
    lines: list[str] = []
    for raw in patch_path.read_text(encoding="utf-8").splitlines():
        if raw.startswith("+++") or raw.startswith("---"):
            continue
        if raw.startswith("+"):
            line = raw[1:]
            if line.strip():
                lines.append(line)
    return lines


def check_leakage(instruction: str, patch_path: Path) -> list[str]:
    """Return the list of leaked solution lines found in ``instruction``."""
    leaked: list[str] = []
    for line in solution_added_lines(patch_path):
        stripped = line.strip()
        if len(stripped) <= MIN_LEAK_LEN:
            continue
        if stripped in instruction:
            leaked.append(stripped)
    return leaked


def check_spec(spec, work_root: Path) -> list[str]:
    """Leakage check for one catalog spec. Returns leaked lines (empty = pass)."""
    patch = work_root / spec.task_id / "solution.patch"
    return check_leakage(spec.instruction, patch)
