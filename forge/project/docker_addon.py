from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from forge.core.errors import ForgeError
from forge.manifests.io import load_manifest, save_manifest
from forge.manifests.models import manifest_path
from forge.rendering import render


def _docker_targets(root: Path) -> dict[str, Path]:
    return {
        "Dockerfile": root / "Dockerfile",
        "docker-compose.yml": root / "docker-compose.yml",
        ".dockerignore": root / ".dockerignore",
    }


def _write_text(dest: Path, content: str) -> None:
    dest.write_text(content.rstrip() + "\n", encoding="utf-8")


def _render(name: str, context: dict) -> str:
    return render(name, context)


@dataclass(frozen=True)
class DockerAddOutcome:
    """Saída de `apply_docker_files` para a CLI comunicar estado."""

    already_enabled: bool
    skipped_write: bool = False


def apply_docker_files(
    root: Path,
    *,
    interactive: bool,
    overwrite_callback: Callable[[Path], bool] | None,
) -> DockerAddOutcome:
    """
    Garante Dockerfile/compose/dockerignore e marca `features.docker`.
    Delega política de overwrite para overwrite_callback quando interativo.
    """
    rf = manifest_path(root)
    manifest = load_manifest(rf)

    if manifest.features.docker:
        return DockerAddOutcome(already_enabled=True)

    targets = list(_docker_targets(root).items())
    existing = [dst for _, dst in targets if dst.is_file()]

    if existing:
        if not interactive:
            rels = sorted(str(p.relative_to(root)) for p in existing)
            msg = (
                "Arquivos Docker já existem e o terminal não está interativo. "
                + "Remove-os manualmente ou rode em modo interativo: "
                + ", ".join(rels)
            )
            raise ForgeError(msg)

        if overwrite_callback is None:
            msg = (
                "Não há callback de confirmação configurado para sobrescrita "
                "(erro interno do Forge)."
            )
            raise ForgeError(msg)

        for path in sorted(existing):
            if not overwrite_callback(path):
                raise ForgeError("Operação cancelada (não sobrescrevi arquivos Docker).")

    ctx = {
        "project_name": manifest.project.name,
        "python_version": "3.12",
        "http_port": "8000",
        "uvicorn_app": "app.main:app",
        "compose_dev_mount": False,
    }

    payloads = [
        (_docker_targets(root)["Dockerfile"], _render("docker/Dockerfile.j2", ctx)),
        (_docker_targets(root)["docker-compose.yml"], _render("docker/docker-compose.yml.j2", ctx)),
        (_docker_targets(root)[".dockerignore"], _render("docker/dockerignore.j2", {})),
    ]

    for dst, txt in payloads:
        _write_text(dst, txt)

    new_features = manifest.features.model_copy(update={"docker": True})
    manifest_out = manifest.model_copy(update={"features": new_features})
    save_manifest(rf, manifest_out)

    return DockerAddOutcome(already_enabled=False, skipped_write=False)
