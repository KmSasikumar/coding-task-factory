# innodata/click-choice-abbrev

Choice(allow_abbrev=True): unique-prefix abbreviation

- **Starter repo:** [pallets/click](https://github.com/pallets/click) at release tag `8.5.1`
  (commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
- **Area:** types (Choice)
- **Feature tests (fail_to_pass):** 8 tests in `tests/test_factory_task_001.py` — they
  fail on the baseline and pass with the reference solution.
- **Regression checks (pass_to_pass):** `tests/test_types/`, `tests/test_options.py`, `tests/test_info_dict.py`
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
