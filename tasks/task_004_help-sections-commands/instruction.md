# Feature: group commands into named sections in help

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
