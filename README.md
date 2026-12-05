# Coding Task Factory

An autonomous pipeline that converts a real open-source repository into
containerized, verifiable coding tasks — Innodata AI Hackathon, Track 1
(Coding Task Factory).

Starting repo: **pallets/click** at release tag **8.5.1**
(commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`). The factory produces
**5 distinct feature-development tasks** from that one repository, each
as a complete [Harbor](https://github.com/laude-institute/harbor) 0.25.x
task package with a reference solution, feature tests, regression checks,
and a deterministic reward (0.0 baseline / 1.0 oracle).

## The 5 tasks

| ID | Task | Area |
|----|------|------|
| task_001 | `Choice(allow_abbrev=True)` — unique-prefix abbreviation | types |
| task_002 | Command aliases for groups | core routing |
| task_003 | `max_count` cap for `count` options | core validation |
| task_004 | Help sections for commands | help rendering |
| task_005 | Help sections for options | help rendering |

## Quick start

```bash
# 1. Generate all 5 Harbor packages (no Docker, no network needed)
./run.sh generate

# 2. Leakage check: no solution line may appear in the instructions
./run.sh leakage

# 3. Full lifecycle: baseline check, reference tests, package assembly,
#    Harbor lint + containerised nop/oracle runs, mutation test
./run.sh run
```

Requirements: Python 3.10+, `pip install -r requirements.txt`
(Harbor 0.25.x, pytest). Container validation needs Docker Engine
(v27.4+) or, on hosts where Docker cannot start containers, Podman —
see `docs/TECHNICAL.md` and `harbor-podman.yaml`.

## Layout

```
factory/            the pipeline (catalog, generator, leakage, mutation, runner)
tasks/              the 5 generated Harbor task packages (sample outputs)
docs/TECHNICAL.md   design decisions, assumptions, tool/model declaration
validation/         evidence: test logs, metrics, failure cases, manual fixes
```

## Validation status (3 Dec 2026)

- Baseline suite green: **2434 passed, 24 skipped, 1 xfailed** (45.48 s).
- All 5 reference solutions green with their regression sets (see
  `validation/evidence.json` for the per-task counts).
- Leakage check: **0 leaked lines** on all 5 tasks.
- `harbor lint`: **clean** on all 5 packages.
- Containerised Harbor nop/oracle runs and mutation runs: **not yet run
  on this host** — see `docs/TECHNICAL.md` § "Validation status" for
  the exact reason and what is needed to run them. Nothing here is
  faked: every number in `validation/` is a real recorded run.
