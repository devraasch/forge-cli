from __future__ import annotations

import yaml

from forge.checks.base import CheckContext, CheckResult
from forge.manifests.models import ForgeManifest


def _manifest(ctx: CheckContext) -> ForgeManifest | None:
    try:
        raw = yaml.safe_load(ctx.manifest_path.read_text(encoding="utf-8"))
        return ForgeManifest.model_validate(raw)
    except Exception:  # noqa: BLE001
        return None


def check_docker_dockerfile(ctx: CheckContext) -> CheckResult:
    cid = "docker.dockerfile"
    manifest = _manifest(ctx)
    if manifest is None or not manifest.features.docker:
        return CheckResult(cid, True, "(ignorado — features.docker está desligado.)")

    if not (ctx.root / "Dockerfile").is_file():
        return CheckResult(cid, False, "[FG301] Dockerfile ausente.")
    return CheckResult(cid, True, "Dockerfile presente na raiz do projeto.")


def check_docker_compose(ctx: CheckContext) -> CheckResult:
    cid = "docker.compose"
    manifest = _manifest(ctx)
    if manifest is None or not manifest.features.docker:
        return CheckResult(cid, True, "(ignorado — features.docker está desligado.)")

    if not (ctx.root / "docker-compose.yml").is_file():
        return CheckResult(cid, False, "[FG302] docker-compose.yml ausente.")
    return CheckResult(cid, True, "docker-compose.yml encontrado na raiz.")


def check_dockerignore(ctx: CheckContext) -> CheckResult:
    cid = "docker.dockerignore"
    manifest = _manifest(ctx)
    if manifest is None or not manifest.features.docker:
        return CheckResult(cid, True, "(ignorado — features.docker está desligado.)")

    if not (ctx.root / ".dockerignore").is_file():
        return CheckResult(cid, False, "[FG303] .dockerignore ausente.")
    return CheckResult(cid, True, ".dockerignore encontrado.")
