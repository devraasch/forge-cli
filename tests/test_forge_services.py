from __future__ import annotations

from pathlib import Path

import pytest

from forge.checks.runner import checks_passed, run_checks
from forge.manifests.io import load_manifest
from forge.manifests.models import ForgeManifest, manifest_path
from forge.project.services import startapp, startproject


def test_startproject_practical_then_check_passes(tmp_path: Path) -> None:
    root = startproject(tmp_path, "demo_prac", "practical")
    assert (root / "forge.yaml").is_file()
    assert (root / "app" / "main.py").is_file()
    manifest = load_manifest(manifest_path(root))
    assert isinstance(manifest, ForgeManifest)
    assert manifest.apps == []

    results = run_checks(root)
    assert checks_passed(results)


def test_startproject_academic_and_startapp(tmp_path: Path) -> None:
    root = startproject(tmp_path, "demo_ac", "academic")
    assert load_manifest(manifest_path(root)).project.style == "academic"

    startapp(root, "inventory")
    manifest = load_manifest(manifest_path(root))
    assert "inventory" in manifest.apps

    results = run_checks(root)
    assert checks_passed(results), [r.detail for r in results if not r.ok]


def test_startapp_refuses_duplicate(tmp_path: Path) -> None:
    from forge.core.errors import ForgeError

    root = startproject(tmp_path, "dup", "practical")
    startapp(root, "a")
    with pytest.raises(ForgeError):
        startapp(root, "a")
