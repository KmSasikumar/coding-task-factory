# Feature: unique-prefix abbreviations for `click.Choice`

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
