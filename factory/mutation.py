"""Mutation variants: deliberately broken implementations.

Each variant is a small string replacement applied *on top of* the
reference solution in a scratch copy. The feature tests must FAIL against
the mutant (that is the point: it proves the tests actually exercise the
new behaviour and would catch a wrong implementation). The regression set
must still PASS against the mutant, proving the mutant is a targeted
break of the new feature, not a wholesale breakage.

``old`` strings were verified verbatim against the captured
``solution.patch`` files in ``work/`` (3 Dec 2026). The applier replaces
exactly one occurrence and errors otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Mutation:
    task_id: str
    name: str
    description: str
    path: str  # path inside the repo, e.g. "src/click/types.py"
    old: str
    new: str


MUTATIONS: list[Mutation] = [
    Mutation(
        task_id="task_001",
        name="prefix-match-becomes-equality",
        description=(
            "The unique-prefix check is replaced by an equality check, "
            "so abbreviations no longer resolve and the invalid-choice "
            "error is raised instead."
        ),
        path="src/click/types.py",
        old="if normalized.startswith(normed_value)",
        new="if normalized == normed_value",
    ),
    Mutation(
        task_id="task_002",
        name="alias-lookup-skipped",
        description=(
            "The alias-map lookup in get_command is neutralised, so "
            "aliases stop resolving and the unknown-command error is "
            "raised instead."
        ),
        path="src/click/core.py",
        old="canonical = self._aliases.get(cmd_name)",
        new="canonical = None",
    ),
    Mutation(
        task_id="task_003",
        name="cap-off-by-one",
        description=(
            "The cap comparison is loosened by one, so one extra "
            "occurrence is silently accepted and the usage error never "
            "fires at the documented limit."
        ),
        path="src/click/core.py",
        old="and value > self.max_count",
        new="and value > self.max_count + 1",
    ),
    Mutation(
        task_id="task_004",
        name="sections-ignored",
        description=(
            "format_commands ignores the section map and renders every "
            "command under the default Commands heading."
        ),
        path="src/click/core.py",
        old="section = self._command_sections.get(subcommand)",
        new="section = None",
    ),
    Mutation(
        task_id="task_005",
        name="option-sections-ignored",
        description=(
            "format_options ignores the section attribute and renders "
            "every option under the default Options heading."
        ),
        path="src/click/core.py",
        old='section = getattr(param, "section", None)',
        new="section = None",
    ),
]

BY_TASK: dict[str, Mutation] = {m.task_id: m for m in MUTATIONS}


def apply_mutation(tree_root, mutation: Mutation) -> None:
    """Apply one mutation to a solved tree in place.

    Raises ValueError unless ``old`` occurs exactly once in the file.
    """
    from pathlib import Path

    path = Path(tree_root) / mutation.path
    text = path.read_text(encoding="utf-8")
    if text.count(mutation.old) != 1:
        raise ValueError(
            f"mutation {mutation.name}: expected exactly 1 occurrence of "
            f"{mutation.old!r} in {mutation.path}, "
            f"found {text.count(mutation.old)}"
        )
    path.write_text(text.replace(mutation.old, mutation.new), encoding="utf-8")
