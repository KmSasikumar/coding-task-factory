# Feature: aliases for commands in a group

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
