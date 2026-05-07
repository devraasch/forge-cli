from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from forge.checks.base import CheckContext, CheckFn, CheckResult
from forge.checks.registry import DEFAULT_CHECKS
from forge.manifests.models import manifest_path


def run_checks(
    root: Path | None = None,
    checks: Sequence[CheckFn] | None = None,
) -> list[CheckResult]:
    project_root = (root or Path.cwd()).resolve()
    mpath = manifest_path(project_root)
    ctx = CheckContext(root=project_root, manifest_path=mpath)
    fn_list = list(checks) if checks is not None else DEFAULT_CHECKS
    return [fn(ctx) for fn in fn_list]


def checks_passed(results: list[CheckResult]) -> bool:
    return all(r.ok for r in results)
