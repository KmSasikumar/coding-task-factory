"""Pipeline: the autonomous lifecycle of one task package.

Stages, in order:

1. ``select`` — pick a spec from the catalog (variation strategy: the
   five specs were chosen to differ in behaviour, rules and interactions
   — a type-level conversion rule, a command-routing rule, a validation
   rule, and two help-rendering rules — never by rewording).
2. ``baseline`` — verify the starting repo is clean at ``base_commit``
   and its existing test suite passes (recorded once per run).
3. ``apply_reference`` — apply ``solution.patch`` to a scratch clone and
   run the feature tests + the regression set with pytest.
4. ``assemble`` — write the Harbor package (see
   :mod:`factory.harbor_package`).
5. ``leakage`` — check the instruction against the solution
   (see :mod:`factory.leakage`).
6. ``validate`` — ``harbor lint`` on the package, then containerised
   ``nop`` (expect reward 0.0) and ``oracle`` (expect reward 1.0) runs.
   The container step is executed through Harbor's podman backend when
   the host Docker daemon cannot start containers; the packages
   themselves are plain Dockerfiles and run unchanged under Docker.
7. ``mutate`` — apply the catalogued mutation on top of the reference
   solution and confirm the feature tests fail while regressions pass.
8. ``evidence`` — write ``validation/evidence.json`` plus the raw logs.

Every stage writes its result into the evidence record; a stage that
cannot run (e.g. no container runtime) is recorded as ``not_run`` with
the reason, never as a fabricated pass.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import harbor_package, leakage
from .catalog import BASE_COMMIT, REPO_URL, SPECS, FeatureSpec
from .mutation import BY_TASK, apply_mutation


@dataclass
class StageResult:
    stage: str
    status: str  # "pass" | "fail" | "not_run"
    detail: str = ""
    data: dict = field(default_factory=dict)


def run_cmd(argv: list[str], cwd: Path | None = None, timeout: int = 1200,
            env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    merged = None
    if env is not None:
        merged = dict(os.environ)
        merged.update(env)
    return subprocess.run(
        argv, cwd=str(cwd) if cwd else None, capture_output=True,
        text=True, timeout=timeout, env=merged,
    )


class Pipeline:
    """Runs the lifecycle for one spec against a baseline clone."""

    def __init__(self, repo_root: Path, baseline_clone: Path, work_root: Path,
                 out_root: Path, harbor_bin: str = "harbor"):
        self.repo_root = repo_root
        self.baseline_clone = baseline_clone
        self.work_root = work_root
        self.out_root = out_root
        self.harbor_bin = harbor_bin
        self.results: list[StageResult] = []

    def _record(self, stage: str, status: str, detail: str = "", **data) -> StageResult:
        result = StageResult(stage, status, detail, data)
        self.results.append(result)
        return result

    # -- stage 2 ---------------------------------------------------------
    def baseline(self, pytest_bin: str) -> StageResult:
        """The baseline clone must be clean, at base_commit, green."""
        head = run_cmd(["git", "rev-parse", "HEAD"], cwd=self.baseline_clone)
        status = run_cmd(["git", "status", "--porcelain"], cwd=self.baseline_clone)
        if head.stdout.strip() != BASE_COMMIT:
            return self._record("baseline", "fail",
                                f"HEAD is {head.stdout.strip()}, want {BASE_COMMIT}")
        if status.stdout.strip():
            return self._record("baseline", "fail",
                                f"working tree not clean: {status.stdout.strip()}")
        proc = run_cmd([pytest_bin, "tests/", "-q", "-p", "no:cacheprovider"],
                       cwd=self.baseline_clone, timeout=1800)
        tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
        if proc.returncode != 0:
            return self._record("baseline", "fail", f"baseline suite failed: {tail}",
                                log=proc.stdout + proc.stderr)
        return self._record("baseline", "pass", f"baseline suite green: {tail}",
                            log=proc.stdout + proc.stderr)

    # -- stage 3 ---------------------------------------------------------
    def apply_reference(self, spec: FeatureSpec, pytest_bin: str) -> StageResult:
        """Apply solution + test patches in a scratch copy; run the tests."""
        with tempfile.TemporaryDirectory(prefix=f"factory-{spec.task_id}-") as tmp:
            scratch = Path(tmp) / "click"
            shutil.copytree(self.baseline_clone, scratch, symlinks=True)
            for patch in ("solution.patch", "test_patch.diff"):
                proc = run_cmd(["git", "apply", str(self.work_root / spec.task_id / patch)],
                               cwd=scratch)
                if proc.returncode != 0:
                    return self._record("apply_reference", "fail",
                                        f"{patch} did not apply: {proc.stderr.strip()}")
            # The venv's click is an editable install of the baseline clone,
            # so without PYTHONPATH pytest would import the UNPATCHED click
            # and the reference solution would appear to fail. Point the
            # import at the patched scratch copy instead.
            pytest_env = {"PYTHONPATH": str(scratch / "src")}
            proc = run_cmd(
                [pytest_bin, *spec.fail_to_pass, *spec.pass_to_pass,
                 "-q", "-p", "no:cacheprovider"],
                cwd=scratch, timeout=1800, env=pytest_env)
            tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
            if proc.returncode != 0:
                return self._record("apply_reference", "fail",
                                    f"tests failed with solution: {tail}",
                                    log=proc.stdout + proc.stderr)
            return self._record("apply_reference", "pass",
                                f"feature + regression green: {tail}",
                                log=proc.stdout + proc.stderr)

    # -- stage 4+5 -------------------------------------------------------
    def assemble_and_leakage(self, spec: FeatureSpec) -> tuple[StageResult, StageResult]:
        task_dir = harbor_package.write_package(spec, self.work_root, self.out_root)
        leaked = leakage.check_spec(spec, self.work_root)
        asm = self._record("assemble", "pass", f"package written to {task_dir}")
        if leaked:
            leak = self._record("leakage", "fail",
                                f"{len(leaked)} solution lines leaked into instruction.md",
                                leaked=leaked)
        else:
            leak = self._record("leakage", "pass",
                                "no solution line >30 chars in instruction.md")
        return asm, leak

    # -- stage 6 ---------------------------------------------------------
    def validate(self, spec: FeatureSpec, task_dir: Path) -> list[StageResult]:
        """harbor lint + containerised nop/oracle runs."""
        out: list[StageResult] = []
        lint = run_cmd([self.harbor_bin, "lint", str(task_dir)])
        if lint.returncode != 0:
            out.append(self._record("harbor_lint", "fail", lint.stderr.strip() or lint.stdout.strip()))
            return out
        out.append(self._record("harbor_lint", "pass", "harbor lint clean"))

        # Container runs use Harbor's podman backend on hosts where the
        # Docker daemon cannot start containers (see docs/TECHNICAL.md).
        # The task packages are unchanged Dockerfiles; the backend only
        # changes how the same containers are executed.
        # Each run gets its own output directory: the reward is read only
        # from that run's directory, so a crashed run can never pick up
        # another run's (possibly stale) reward.txt.
        jobs_dir = self.repo_root / "validation" / "jobs"
        for agent, expected in (("nop", 0.0), ("oracle", 1.0)):
            run_dir = jobs_dir / f"{spec.task_id}-{agent}"
            proc = run_cmd([
                self.harbor_bin, "run", "-p", str(task_dir), "-a", agent,
                "-k", "1", "-o", str(run_dir), "--no-delete", "-y",
                "-c", str(self.repo_root / "harbor-podman.yaml"),
            ], timeout=1800)
            reward = self._extract_reward(run_dir)
            if reward is None:
                out.append(self._record(f"validate_{agent}", "not_run",
                                        "no reward recorded; see harbor log",
                                        log=proc.stdout + proc.stderr))
            elif reward == expected:
                out.append(self._record(f"validate_{agent}", "pass",
                                        f"reward {reward} (expected {expected})",
                                        log=proc.stdout + proc.stderr))
            else:
                out.append(self._record(f"validate_{agent}", "fail",
                                        f"reward {reward} (expected {expected})",
                                        log=proc.stdout + proc.stderr))
        return out

    @staticmethod
    def _extract_reward(run_dir: Path) -> float | None:
        """Latest reward.txt under this run's own output directory, if any."""
        candidates = sorted(run_dir.rglob("reward.txt"), key=lambda p: p.stat().st_mtime)
        if not candidates:
            return None
        text = candidates[-1].read_text(encoding="utf-8").strip()
        try:
            return float(text)
        except ValueError:
            return None

    # -- stage 7 ---------------------------------------------------------
    def mutate(self, spec: FeatureSpec, pytest_bin: str) -> StageResult:
        """Feature tests must fail against the mutant; regressions pass."""
        mutation = BY_TASK[spec.task_id]
        with tempfile.TemporaryDirectory(prefix=f"factory-{spec.task_id}-mut-") as tmp:
            scratch = Path(tmp) / "click"
            shutil.copytree(self.baseline_clone, scratch, symlinks=True)
            run_cmd(["git", "apply", str(self.work_root / spec.task_id / "solution.patch")],
                    cwd=scratch)
            run_cmd(["git", "apply", str(self.work_root / spec.task_id / "test_patch.diff")],
                    cwd=scratch)
            try:
                apply_mutation(scratch, mutation)
            except ValueError as exc:
                return self._record("mutate", "fail", str(exc))
            # Same editable-install point as apply_reference: the mutant
            # lives in the scratch copy, so pytest must import from there.
            pytest_env = {"PYTHONPATH": str(scratch / "src")}
            feat = run_cmd([pytest_bin, *spec.fail_to_pass, "-q", "-p", "no:cacheprovider"],
                           cwd=scratch, timeout=1800, env=pytest_env)
            regr = run_cmd([pytest_bin, *spec.pass_to_pass, "-q", "-p", "no:cacheprovider"],
                           cwd=scratch, timeout=1800, env=pytest_env)
            if feat.returncode == 0:
                return self._record("mutate", "fail",
                                    f"mutant {mutation.name}: feature tests still pass",
                                    log=feat.stdout + feat.stderr)
            if regr.returncode != 0:
                return self._record("mutate", "fail",
                                    f"mutant {mutation.name}: regressions also broke",
                                    log=regr.stdout + regr.stderr)
            tail = feat.stdout.strip().splitlines()[-1] if feat.stdout.strip() else ""
            return self._record("mutate", "pass",
                                f"mutant {mutation.name}: feature tests fail ({tail}), "
                                "regressions green")

    # -- stage 8 ---------------------------------------------------------
    def write_evidence(self, spec: FeatureSpec) -> Path:
        evidence_path = self.repo_root / "validation" / f"evidence-{spec.task_id}.json"
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence = {
            "task_id": spec.task_id,
            "task": spec.name,
            "base_commit": BASE_COMMIT,
            "repository": REPO_URL,
            "stages": [
                {"stage": r.stage, "status": r.status, "detail": r.detail,
                 "data": r.data} for r in self.results
            ],
        }
        evidence_path.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
        return evidence_path

    def run(self, spec: FeatureSpec, pytest_bin: str) -> list[StageResult]:
        self.results = []
        self.baseline(pytest_bin)
        self.apply_reference(spec, pytest_bin)
        self.assemble_and_leakage(spec)
        task_dir = self.out_root / f"{spec.task_id}_{spec.slug}"
        self.validate(spec, task_dir)
        self.mutate(spec, pytest_bin)
        self.write_evidence(spec)
        return self.results


def run_all(repo_root: Path, baseline_clone: Path, work_root: Path,
            out_root: Path, pytest_bin: str, harbor_bin: str = "harbor") -> dict:
    """Run the full lifecycle for every spec in the catalog."""
    summary: dict[str, list[dict]] = {}
    for spec in SPECS:
        pipe = Pipeline(repo_root, baseline_clone, work_root, out_root, harbor_bin)
        results = pipe.run(spec, pytest_bin)
        summary[spec.task_id] = [
            {"stage": r.stage, "status": r.status, "detail": r.detail}
            for r in results
        ]
    return summary
