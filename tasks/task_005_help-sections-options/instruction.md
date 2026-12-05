# Feature: group options into named sections in help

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
