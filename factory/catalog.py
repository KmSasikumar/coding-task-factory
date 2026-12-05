"""Feature catalog for the Coding Task Factory.

Each entry is one feature-development task derived from pallets/click at
release tag 8.5.1 (commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1).

A catalog entry is a *declarative specification*: the requirement text the
evaluated agent sees (``instruction``), the reference solution and feature
tests as captured patches (``solution_patch`` / ``test_patch`` — files under
``work/``), and the regression set that must keep passing (``pass_to_pass``).

No LLM is used at runtime. The specs, reference implementations and tests
were authored by the factory author and are checked in as data; the factory
automates the lifecycle around them: baseline check, patch application,
test execution, Harbor package assembly, validation and mutation testing.

Leakage rule enforced by :mod:`factory.leakage`: no line of the reference
solution longer than 30 characters may appear in ``instruction``. Public
API names (e.g. ``allow_abbrev``) are part of the requirement itself and are
supposed to be named — the agent cannot implement a requested keyword
argument it is never told about.
"""

from __future__ import annotations

from dataclasses import dataclass, field

BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
BASE_TAG = "8.5.1"
REPO_URL = "https://github.com/pallets/click"
LICENSE = "MIT"


@dataclass(frozen=True)
class FeatureSpec:
    """One factory task."""

    task_id: str  # e.g. "task_001"
    slug: str  # e.g. "choice-abbrev"
    title: str
    area: str  # click subsystem touched
    instruction: str  # requirement text shown to the evaluated agent
    fail_to_pass: list[str]  # feature-test node IDs, tests/test_factory_task_*.py
    pass_to_pass: list[str]  # regression files/dirs that must keep passing
    work_dir: str = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "work_dir", f"work/{self.task_id}")

    @property
    def name(self) -> str:
        return f"innodata/click-{self.slug}"

    @property
    def test_file(self) -> str:
        return f"tests/test_factory_{self.task_id}.py"


SPECS: list[FeatureSpec] = [
    FeatureSpec(
        task_id="task_001",
        slug="choice-abbrev",
        title="Choice(allow_abbrev=True): unique-prefix abbreviation",
        area="types (Choice)",
        instruction="""# Feature: unique-prefix abbreviations for `click.Choice`

## Background

`click.Choice` restricts an option or argument value to a fixed set of
choices. Today a value must match a choice exactly (modulo the
`case_sensitive` setting); typing a full value is the only way to select it.

## Requirement

Add an `allow_abbrev` keyword argument to `click.Choice`.

- `Choice(choices, allow_abbrev=True)` accepts a value that is a **unique
  prefix** of exactly one choice and resolves it to that choice.
- An **exact match always wins**, even if it is also a prefix of another
  choice.
- If the value is a prefix of **more than one** choice, reject it with an
  error that lists every matching choice, so the user can disambiguate.
- If the value matches **no** choice, even as a prefix, reject it with the
  usual invalid-choice error.
- The default is `allow_abbrev=False`: with the flag off, behaviour is
  exactly as before and prefixes are rejected.
- The flag must compose with `case_sensitive=False`: prefix matching is
  done after the same normalisation the exact match uses.
- The flag must compose with `enum.Enum` choices: prefixes are matched
  against the member names, as the existing exact match does.
- The setting must be visible in the parameter's info dictionary
  (`to_info_dict()`), under the key `allow_abbrev`.

## Constraints

- Do not change the behaviour of any other parameter type.
- Do not change the wording of the existing invalid-choice error for
  values that match nothing.
- The feature must be usable from both `@click.option(..., type=...)`
  and `@click.argument(..., type=...)`.
""",
        fail_to_pass=[
            "tests/test_factory_task_001.py::test_abbrev_unique_prefix_resolves",
            "tests/test_factory_task_001.py::test_abbrev_exact_match_wins_over_prefix",
            "tests/test_factory_task_001.py::test_abbrev_ambiguous_prefix_errors",
            "tests/test_factory_task_001.py::test_abbrev_invalid_value_still_errors",
            "tests/test_factory_task_001.py::test_abbrev_disabled_by_default",
            "tests/test_factory_task_001.py::test_abbrev_composes_with_case_insensitive",
            "tests/test_factory_task_001.py::test_abbrev_works_with_enum_choices",
            "tests/test_factory_task_001.py::test_abbrev_reported_in_info_dict",
        ],
        pass_to_pass=[
            "tests/test_types/",
            "tests/test_options.py",
            "tests/test_info_dict.py",
        ],
    ),
    FeatureSpec(
        task_id="task_002",
        slug="command-aliases",
        title="Command aliases for groups",
        area="core (MultiCommand)",
        instruction="""# Feature: aliases for commands in a group

## Background

A `click.Group` maps command names to commands. Today a command can only
be invoked under the single name it was registered with; there is no way
to offer a short or legacy spelling for the same command.

## Requirement

Add support for command aliases.

- `@group.command(aliases=["ls"])` registers the command so it can be
  invoked as `ls` as well as under its real name.
- `group.add_command(cmd, aliases=["ls"])` does the same for the
  programmatic route.
- Invoking the group with an alias runs the command exactly as if its
  real name had been typed, including argument and option parsing.
- Aliases must **not** appear in the group's help listing: `list_commands`
  is unchanged and help shows only the real command names.
- Aliases must **not** be offered by shell completion.
- Registering an alias that is already the name of a command in the same
  group, or already an alias of a different command in the same group,
  must be rejected with a `ValueError`.
- An alias equal to the command's own name, or an alias already
  registered for the same command, is silently ignored.
- Aliases must keep working when the group is a chained group
  (`chain=True`) and when the command is reached through a
  `CommandCollection` that aggregates several groups.

## Constraints

- Do not change the behaviour of `resolve_command` for unknown names:
  an unknown name must still produce the usual "no such command" error.
- Do not change help output for groups that define no aliases.
""",
        fail_to_pass=[
            "tests/test_factory_task_002.py::test_alias_invokes_command",
            "tests/test_factory_task_002.py::test_alias_not_listed_in_help",
            "tests/test_factory_task_002.py::test_alias_unknown_name_still_errors",
            "tests/test_factory_task_002.py::test_alias_colliding_with_command_name_rejected",
            "tests/test_factory_task_002.py::test_alias_colliding_with_other_alias_rejected",
            "tests/test_factory_task_002.py::test_alias_via_add_command",
            "tests/test_factory_task_002.py::test_alias_resolves_through_command_collection",
            "tests/test_factory_task_002.py::test_alias_works_with_chained_group",
        ],
        pass_to_pass=[
            "tests/test_commands.py",
            "tests/test_command_decorators.py",
        ],
    ),
    FeatureSpec(
        task_id="task_003",
        slug="count-max",
        title="Cap for count options (max_count)",
        area="core (Option)",
        instruction="""# Feature: cap how many times a `count` option may be given

## Background

`@click.option("--verbose", "-v", count=True)` counts how many times a
flag was passed. Today there is no way to bound that count; a user can
pass the flag arbitrarily often and the program must check the value
itself.

## Requirement

Add a `max_count` keyword argument to `click.Option`.

- `@click.option("--verbose", "-v", count=True, max_count=3)` accepts
  the flag up to 3 times and rejects a 4th (or further) occurrence with
  a usage error that names the option and the limit.
- `max_count=1` allows the flag exactly once.
- Without `max_count`, a `count` option stays unlimited, exactly as
  before.
- The cap must apply to the option's default value of 0 as well: a
  command run without the flag still works and reports 0.
- Passing `max_count` without `count=True` must be rejected at
  definition time with a `TypeError`.
- `max_count` must be a positive integer: zero, a negative number, a
  non-integer, or a boolean must be rejected at definition time with a
  `ValueError`.
- The setting must be visible in the option's info dictionary
  (`to_info_dict()`), under the key `max_count`.

## Constraints

- Do not change the behaviour of any non-`count` option.
- Do not change the value reported for a `count` option that stays
  within its cap.
""",
        fail_to_pass=[
            "tests/test_factory_task_003.py::test_count_up_to_max_is_accepted",
            "tests/test_factory_task_003.py::test_count_above_max_is_an_error",
            "tests/test_factory_task_003.py::test_count_max_one_allows_a_single_flag",
            "tests/test_factory_task_003.py::test_count_without_max_is_unlimited",
            "tests/test_factory_task_003.py::test_count_default_zero_still_works",
            "tests/test_factory_task_003.py::test_max_count_without_count_rejected",
            "tests/test_factory_task_003.py::test_max_count_must_be_positive",
            "tests/test_factory_task_003.py::test_max_count_reported_in_info_dict",
        ],
        pass_to_pass=[
            "tests/test_options.py",
            "tests/test_info_dict.py",
            "tests/test_basic.py",
        ],
    ),
    FeatureSpec(
        task_id="task_004",
        slug="help-sections-commands",
        title="Help sections for commands",
        area="core (MultiCommand help)",
        instruction="""# Feature: group commands into named sections in help

## Background

A `click.Group`'s help lists all commands under a single "Commands:"
heading. For a group with many commands there is no way to organise them
into labelled sections.

## Requirement

Add a `section` keyword argument for registering commands in a group.

- `@group.command(section="Admin")` places the command under an "Admin:"
  heading in the group's help output.
- `@group.group(section="Admin")` does the same for a subgroup.
- `group.add_command(cmd, section="Admin")` does the same for the
  programmatic route.
- Commands with no section stay under the existing "Commands:" heading,
  which is always shown first.
- Named sections appear after it, in the order the sections were first
  used.
- Within every section, commands keep the group's existing ordering.
- A section literally named `"Commands"` folds into the default group:
  it must not produce a second "Commands:" heading.
- Hidden commands (`hidden=True`) must stay hidden: they appear in no
  section.
- Command behaviour is unchanged: invoking a sectioned command works
  exactly as before, and help for a group with no sections is identical
  to today's output.

## Constraints

- Do not change the help layout of any other heading (options,
  arguments, epilogue).
- The same section name used on several commands groups them together
  under one heading.
""",
        fail_to_pass=[
            "tests/test_factory_task_004.py::test_sections_group_commands_in_help",
            "tests/test_factory_task_004.py::test_sections_preserve_command_behaviour",
            "tests/test_factory_task_004.py::test_no_sections_behaves_as_before",
            "tests/test_factory_task_004.py::test_section_via_add_command",
            "tests/test_factory_task_004.py::test_section_named_commands_folds_into_default",
            "tests/test_factory_task_004.py::test_hidden_commands_stay_hidden_in_sections",
        ],
        pass_to_pass=[
            "tests/test_commands.py",
            "tests/test_formatting.py",
        ],
    ),
    FeatureSpec(
        task_id="task_005",
        slug="help-sections-options",
        title="Help sections for options",
        area="core (Command help)",
        instruction="""# Feature: group options into named sections in help

## Background

A `click.Command`'s help lists all options under a single "Options:"
heading. For a command with many options there is no way to separate,
say, basic options from advanced ones.

## Requirement

Add a `section` keyword argument to `click.Option`.

- `@click.option("--debug", section="Advanced")` places the option under
  an "Advanced:" heading in the command's help output.
- Options with no section stay under the existing "Options:" heading,
  which is always shown first.
- Named sections appear after it, in the order the sections were first
  used.
- Within every section, options keep their existing ordering.
- A section literally named `"Options"` folds into the default group:
  it must not produce a second "Options:" heading.
- Option behaviour is unchanged: parsing, defaults, required checks
  and help text all work exactly as before, and help for a command with
  no sectioned options is identical to today's output.
- The setting must be visible in the option's info dictionary
  (`to_info_dict()`), under the key `section`.

## Constraints

- Do not change the help layout of any other heading (commands,
  arguments, epilogue).
- The same section name used on several options groups them together
  under one heading.
""",
        fail_to_pass=[
            "tests/test_factory_task_005.py::test_sections_group_options_in_help",
            "tests/test_factory_task_005.py::test_sections_preserve_option_behaviour",
            "tests/test_factory_task_005.py::test_no_sections_behaves_as_before",
            "tests/test_factory_task_005.py::test_section_named_options_folds_into_default",
            "tests/test_factory_task_005.py::test_section_reported_in_info_dict",
            "tests/test_factory_task_005.py::test_multiple_sections_in_first_appearance_order",
        ],
        pass_to_pass=[
            "tests/test_options.py",
            "tests/test_info_dict.py",
            "tests/test_formatting.py",
        ],
    ),
]

BY_ID: dict[str, FeatureSpec] = {s.task_id: s for s in SPECS}
