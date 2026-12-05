# Feature: cap how many times a `count` option may be given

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
