# Technical Explanation — Coding Task Factory

Innodata AI Hackathon, Track 1 (Coding Task Factory). Solo participant.
Starter repo: **pallets/click only**, at release tag **8.5.1**
(commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).

## 1. Design decisions

### 1.1 One repo, five genuinely different tasks

The guide requires 5 distinct, substantively different tasks from a
single repository — differing in behaviour, rules, or interactions;
rewording does not count. The five tasks were chosen to span different
subsystems and different *kinds* of change:

| Task | Kind of change | Subsystem |
|------|---------------|-----------|
| 001 `Choice(allow_abbrev=True)` | new matching rule (type conversion) | `src/click/types.py` |
| 002 command aliases | new routing rule (name resolution) | `src/click/core.py` (MultiCommand) |
| 003 `max_count` | new validation rule (enforcement) | `src/click/core.py` (Option) |
| 004 help sections (commands) | new rendering grouping | `src/click/core.py` (help) |
| 005 help sections (options) | new rendering grouping, different surface | `src/click/core.py` (help) |

Tasks 004 and 005 look related but exercise different code paths
(`MultiCommand.format_commands` vs `Command.format_options`) and
different public APIs (`Group.command(section=...)` vs
`Option(section=...)`); each has its own independent test set and
regression set. Every task was verified absent from click 8.5.1 before
implementation (two early candidates — "did you mean" subcommand
suggestions and deprecated commands — were rejected after code
inspection because they already exist upstream).

### 1.2 Declarative catalog, not an LLM at runtime

No LLM or AI coding agent runs inside the pipeline. The feature specs,
reference implementations and feature tests were authored by the
factory author and are stored as data (`factory/catalog.py` holds the
requirement texts and test-set lists; `work/task_00N/` holds the
captured `solution.patch` / `test_patch.diff`). The factory automates
the lifecycle *around* those specs: baseline check → patch application
→ test execution → Harbor package assembly → leakage check →
validation → mutation test → evidence. This makes the pipeline
deterministic and repeatable: re-running `./run.sh generate` on the
same inputs reproduces byte-identical packages.

### 1.3 Harbor 0.25.x as the task interface

Each package follows the canonical `harbor init --task` layout
(schema_version 1.4): `task.toml`, `instruction.md`,
`environment/Dockerfile`, `tests/Dockerfile`, `tests/test.sh`,
`tests/test_patch.diff`, `tests/fail_to_pass.json`,
`tests/pass_to_pass.json`, `solution/solve.sh`,
`solution/solution.patch`. Two extra files carry the participant
guide's naming (`tests/run_script.sh` wraps `test.sh`;
`solution/apply_patch.sh` mirrors `solve.sh`) so the package satisfies
both the guide text and the Harbor interface. The guide's
`fail_to_pass` / `pass_to_pass` concepts have no native Harbor
equivalent, so they are implemented as JSON lists consumed by
`tests/compute_reward.py`, which parses pytest's JUnit-XML output and
computes the reward exactly per the guide's rules (0.0 if any
regression fails; 1.0 if all feature tests pass; otherwise the share
of passing feature tests; `null` on an environmental crash).

### 1.4 Deterministic, network-independent environment builds

`environment/Dockerfile` clones pallets/click and checks out the
recorded commit, then verifies `git rev-parse HEAD` equals the hash in
`task.toml` — a build that silently lands on the wrong commit fails
loudly. Python dependencies are pinned to exact versions
(`flit_core==3.12.0`, `pytest==9.2.0` — the versions the reference
solutions were verified against) so `harbor lint` reports no
unpinned-dependency warnings and rebuilds are reproducible.

### 1.5 Reward computed from test outcomes, not exit codes

`tests/test.sh` never trusts a bare pytest exit code: it writes a
JUnit-XML report and `compute_reward.py` maps each testcase back to
its node id, then applies the guide's reward rules. A missing or
unparsable report is `null` (environmental failure), never a silent
0.0 or 1.0.

## 2. Assumptions

- The starting commit is a **release tag** (8.5.1). The guide says a
  release tag is ideal; the full 40-character hash is recorded in
  `task.toml` under `[metadata] base_commit`.
- The baseline suite passes at the starting commit (verified: 2434
  passed, 24 skipped, 1 xfailed — see §6).
- Feature tests are the *only* new tests; every regression check is an
  existing upstream test file, so the regression sets are meaningful
  (they are the tests the upstream project itself runs for the touched
  subsystem).
- The evaluated agent works in `/app` (the Harbor convention) and the
  verifier mounts `/tests` and `/solution`.
- `task_001` and `task_003` change public schemas (`to_info_dict`
  gains a key). Their solution patches therefore also update the
  affected `test_info_dict.py` expectations. That is an intentional,
  documented part of the reference solution: the nop run keeps the old
  expectation and passes it; the oracle run applies the update.

## 3. Reused components

- **pallets/click 8.5.1** — the starter repo; the subject of every task.
- **Harbor 0.25.0** (`pip install "harbor==0.25.*"`) — task interface,
  `harbor lint`, and the nop/oracle runner.
- **pytest 9.2.0** — test execution and JUnit-XML reporting.
- **Python 3.12 standard library** — the entire factory (no other
  runtime dependency).
- **Piper TTS** (`en_US-lessac-medium` voice) — narration for the demo
  video only, not part of the pipeline.
- **reportlab** — the solution deck PDF only, not part of the pipeline.
- Nothing else is vendored or copied: the environment image is built
  from the upstream repo at the recorded commit.

## 4. Model choices

**No model is used.** No LLM, no AI coding agent, and no model API is
invoked anywhere in the pipeline — at build time or at run time. The
reference implementations and tests are human-authored specifications
checked in as data. This is a deliberate choice for this track: the
factory's value is the *lifecycle* (selection, verification,
packaging, validation, mutation), and a deterministic catalog makes
every stage auditable. If a future version adds model-based feature
proposal, it will be declared here first.

## 5. Task variation strategy

Variation is by *construction*, not by paraphrase:

1. **Subsystem rotation** — types, command routing, option
   validation, two different help renderers.
2. **Change-shape rotation** — a matching rule, a resolution rule, an
   enforcement rule, two grouping rules.
3. **Interaction rotation** — 001 composes with `case_sensitive` and
   enums; 002 composes with `CommandCollection` and chained groups;
   003 composes with defaults; 004/005 compose with the `hidden` flag
   and with the literal default heading name.
4. **Regression-set rotation** — each task's pass_to_pass is the
   upstream test files for *its* subsystem, so a wrong implementation
   cannot hide behind an unrelated green suite.

A future sixth task would follow the same rule: pick a subsystem and
a change shape not already covered (e.g. shell completion, or
`Context`/`ParameterSource` behaviour), verify absence upstream, then
add one catalog entry — no pipeline code changes needed.

## 6. Validation status (3 Dec 2026, honest record)

### 6.1 What ran, with real numbers

| Check | Result |
|-------|--------|
| Baseline suite, click 8.5.1 (`pytest tests/ -q`) | **2434 passed, 24 skipped, 1 xfailed, 45.48 s** |
| task_001 reference + regression | **790 passed** (8 feature + 782 regression), 9.21 s |
| task_002 reference + regression | **121 passed** (8 + 113), 1.49 s |
| task_003 reference + regression | **831 passed** (8 + 823), 5.69 s |
| task_004 reference + regression | **147 passed** (6 + 141), 0.35 s |
| task_005 reference + regression | **757 passed** (6 + 751), 7.92 s |
| Leakage check (all 5) | **0 leaked lines** |
| `harbor lint` (all 5) | **clean, exit 0, no warnings** |
| Mutation runs (all 5, 5 Dec 2026 v2) | **all 5 mutants caught** — feature tests fail, regressions green (see `validation/evidence.json`, `mutation_runs`) |

All runs above used the local editable install of the 8.5.1 clone with
pytest 9.2.0. Full per-task numbers are in `validation/evidence.json`.
Since 5 Dec 2026 the shipped pipeline (`./run.sh run`) reproduces these
numbers itself: the v2 fixes (section 6.4) make the scratch-copy stages
import the patched code, so the reference and mutation stages now execute
through the pipeline instead of ad-hoc runs against the baseline clone.

### 6.2 What did NOT run, and why

**Only the containerised Harbor nop/oracle runs have not executed on
this host.** Mutation runs execute locally (pure pytest, no containers)
and all five mutants were caught on 5 Dec 2026 — see section 6.1 and
`validation/evidence.json` (`mutation_runs`). The build VM cannot start
containers:

- Docker Engine 29.1.3 is installed and the daemon starts
  (`--bridge=none --iptables=false --storage-driver=vfs`), and image
  pulls work — but `docker run` fails: runc cannot join the container
  mount namespace (`setns: operation not permitted`). The VM kernel
  blocks `setns` entirely (verified directly: `nsenter` into a freshly
  created namespace fails for both net and mount namespaces, even as
  root), while `unshare` (creating a namespace) works.
- Rootless Podman 4.9.3 *can* start containers, but only with
  `--network=host` (no new network namespace, so no `setns` is needed).
  Harbor always provisions a bridge network for its agent/verifier
  containers via compose, so `harbor run` cannot use the one working
  container mode on this host. Harbor's own Podman backend
  (`environment.type: podman`, see `harbor-podman.yaml`) was verified
  to resolve, but its compose step fails at container start for the
  same `setns` reason.
- The task packages are unaffected: they are plain Dockerfiles plus
  Harbor-standard scripts and will run unchanged in the judges'
  standardised Docker environment. The nop/oracle reward logic is the
  same code path in both cases (`tests/test.sh` +
  `tests/compute_reward.py`); only the execution host differs.

**What this means:** the oracle/nop rewards (expected 0.0 / 1.0) are
*predicted by the local runs above*, not yet demonstrated inside a
container. They must be run once on a host with working Docker
(`./run.sh run` does exactly that) before the submission is treated as
fully validated. Nothing in this repo claims otherwise.

### 6.4 v2 fixes (5 Dec 2026)

An independent review of the submitted repo found four defects; all are
fixed and verified locally (details in `validation/evidence.json`,
`v2_fixes`):

1. **Scorer guard.** `compute_reward.py` scored 1.0 when the regression
   set was empty or matched nothing in the report. It now scores `null`
   (task not scored) in that case. Verified with an 8-case unit check.
2. **Per-run reward isolation.** The runner read the newest `reward.txt`
   from one shared jobs directory, so a crashed run could pick up another
   run's result. Each nop/oracle run now writes to its own
   `jobs/<task>-<agent>/` directory.
3. **Fresh-clone reproduction.** The generator read patches from a sibling
   `../work/` directory that is not in the repo, and deleted the output
   package before discovering a missing patch. The patches now ship in
   `work/` inside the repo, the CLI prefers `repo/work/`, and inputs are
   validated before any deletion. A fresh copy with no sibling `work/`
   regenerates all five packages.
4. **Scratch verification imported the wrong code.** The venv's click is an
   editable install of the baseline clone, so pytest in the pipeline's
   scratch copies imported the *unpatched* click and every reference run
   failed (13 failed on task_003). The 3 Dec reference numbers were
   measured with patches applied to the baseline clone in place, not
   through the shipped pipeline. `apply_reference` and `mutate` now run
   pytest with `PYTHONPATH=<scratch>/src`; the full pipeline reproduces
   the 3 Dec reference counts exactly (790/121/831/147/757) and all five
   mutants are caught.

### 6.3 Failure cases and manual fixes (from the build)

- **task_003, duplicate `process_value`.** The first implementation
  added a second `process_value` override on `Option`; Python silently
  kept only the later one, so the cap never enforced. Caught by the
  feature tests, fixed by merging the check into the existing override.
  Lesson recorded in the code: check for an existing override before
  adding one.
- **task_001, test-design bugs.** The first probe used the prefix
  `"sta"` (genuinely ambiguous between `start`/`status`) and the enum
  test used lowercase prefixes against uppercase member names. Both
  were test bugs, not implementation bugs; fixed in the tests.
- **`harbor lint` findings.** `task.authors` must be a list of
  `{name, email}` tables, not strings (Harbor 0.25 schema), and Python
  dependencies must be pinned to exact versions. Both fixed in the
  generator; lint is now clean.
- **Baseline commit correction.** An earlier brief named a click
  commit `1e0f6c54…` as "required". That hash does not exist in
  pallets/click (verified: fetch fails, `git cat-file` fails) and the
  participant guide names no pinned hash — it asks teams to select a
  real, recent, stable commit, ideally a release tag. The baseline is
  therefore release tag **8.5.1** (`cf19179e…`), recorded in every
  `task.toml`. This is a deliberate, guide-compliant choice, not a
  deviation.

## 7. Tools and models used — declaration

Required by the hackathon rules. Every tool/model used to produce this
submission, and nothing else:

| Tool / model | Version | Used for |
|---|---|---|
| Python | 3.12.3 | the factory, the pipeline, the reward script |
| Harbor CLI | 0.25.0 | task interface, `harbor lint`, nop/oracle runner |
| Docker Engine | 29.1.3 | attempted container validation (daemon runs; containers cannot start on this VM — see §6.2) |
| Podman | 4.9.3 | attempted container validation via Harbor's podman backend |
| pytest | 9.2.0 | test execution, JUnit-XML reporting |
| git | 2.43.0 | cloning, patch capture and application |
| Piper TTS | 1.8.0 (`en_US-lessac-medium`) | demo-video narration only |
| reportlab | 5.1.3 | solution-deck PDF only |
| ffmpeg | 8.1.2 | demo-video assembly only |

**No LLM, no AI coding agent, and no model API was used** to author
the pipeline, the reference solutions, the tests, the documentation,
or this declaration. The feature specifications are human-authored
data in `factory/catalog.py` and `work/`.
