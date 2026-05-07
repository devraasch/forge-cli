from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CheckResult:
    """Resultado de uma verificação pontual."""

    check_id: str
    ok: bool
    detail: str


@dataclass(frozen=True)
class CheckContext:
    root: Path
    manifest_path: Path


CheckFn = Callable[[CheckContext], CheckResult]
