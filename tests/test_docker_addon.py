from __future__ import annotations

import pytest

from forge.checks.runner import checks_passed, run_checks
from forge.core.errors import ForgeError
from forge.manifests.io import load_manifest, save_manifest
from forge.manifests.models import manifest_path
from forge.project.docker_addon import apply_docker_files
from forge.project.services import startproject


def test_add_docker_practical_updates_forge_yaml(tmp_path) -> None:
    root = startproject(tmp_path, "pracdock", "practical")
    outcome = apply_docker_files(
        root,
        interactive=False,
        overwrite_callback=None,
    )
    assert not outcome.already_enabled
    mf = load_manifest(manifest_path(root))
    assert mf.features.docker is True
    assert (root / "Dockerfile").read_text(encoding="utf-8")
    assert (root / "docker-compose.yml").read_text(encoding="utf-8")
    assert ".venv/" in (root / ".dockerignore").read_text(encoding="utf-8")


def test_add_docker_academic(tmp_path) -> None:
    root = startproject(tmp_path, "acadock", "academic")
    apply_docker_files(root, interactive=False, overwrite_callback=None)
    assert load_manifest(manifest_path(root)).features.docker is True
    assert (root / "Dockerfile").is_file()


def test_add_docker_already_enabled_skips_writes(tmp_path) -> None:
    root = startproject(tmp_path, "dockskip", "practical")
    apply_docker_files(root, interactive=False, overwrite_callback=None)
    dockerfile = root / "Dockerfile"
    txt = dockerfile.read_text(encoding="utf-8")
    outcome = apply_docker_files(root, interactive=False, overwrite_callback=None)
    assert outcome.already_enabled is True
    assert dockerfile.read_text(encoding="utf-8") == txt


def test_add_docker_noninteractive_no_overwrite_conflict(tmp_path) -> None:
    root = startproject(tmp_path, "dockconflict", "practical")
    (root / "Dockerfile").write_text("EXISTE\n", encoding="utf-8")
    with pytest.raises(ForgeError, match="terminal não está interativo"):
        apply_docker_files(root, interactive=False, overwrite_callback=None)


def test_check_fails_when_docker_missing_files(tmp_path) -> None:
    root = startproject(tmp_path, "dockfailchk", "practical")
    mf = load_manifest(manifest_path(root))
    patched = mf.model_copy(
        update={
            "features": mf.features.model_copy(update={"docker": True}),
        },
    )
    save_manifest(manifest_path(root), patched)
    (root / "Dockerfile").unlink(missing_ok=True)

    results = run_checks(root)
    assert checks_passed(results) is False
    failed = [r for r in results if not r.ok]
    texts = "".join(r.detail for r in failed)
    assert "[FG301]" in texts


def test_check_passes_when_docker_bundle_complete(tmp_path) -> None:
    root = startproject(tmp_path, "dockokchk", "practical")
    apply_docker_files(root, interactive=False, overwrite_callback=None)
    results = run_checks(root)
    assert checks_passed(results) is True
