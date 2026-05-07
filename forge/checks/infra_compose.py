from __future__ import annotations

from typing import Any

import yaml

from forge.checks.base import CheckContext, CheckResult
from forge.manifests.models import ForgeManifest
from forge.project.docker_infra import parse_env_kv


def _safe_manifest(ctx: CheckContext) -> ForgeManifest | None:
    try:
        raw = yaml.safe_load(ctx.manifest_path.read_text(encoding="utf-8"))
        return ForgeManifest.model_validate(raw)
    except Exception:  # noqa: BLE001
        return None


def _compose(ctx: CheckContext) -> dict[str, Any] | None:
    path = ctx.root / "docker-compose.yml"
    if not path.is_file():
        return None
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return None
    return data


def check_infra_postgres_service(ctx: CheckContext) -> CheckResult:
    cid = "infra.postgres.compose_service"
    manifest = _safe_manifest(ctx)
    if manifest is None or not manifest.features.postgres:
        return CheckResult(cid, True, "(ignorado — Postgres desligado no manifest.)")

    doc = _compose(ctx)
    services = doc.get("services") if doc else None
    if not isinstance(services, dict):
        services = {}

    if "postgres" not in services:
        return CheckResult(cid, False, "[FG501] Serviço `postgres` ausente em docker-compose.yml.")
    return CheckResult(cid, True, "Serviço `postgres` declarado.")


def check_infra_postgres_volume(ctx: CheckContext) -> CheckResult:
    cid = "infra.postgres.named_volume"
    manifest = _safe_manifest(ctx)
    if manifest is None or not manifest.features.postgres:
        return CheckResult(cid, True, "(ignorado — Postgres desligado no manifest.)")

    doc = _compose(ctx)
    volumes = doc.get("volumes") if doc else None
    if not isinstance(volumes, dict):
        volumes = {}

    if "postgres_data" not in volumes:
        return CheckResult(cid, False, "[FG502] Volume nomeado `postgres_data` ausente no compose.")

    return CheckResult(cid, True, "Volume `postgres_data` registrado na raiz.")


def check_infra_postgres_env(ctx: CheckContext) -> CheckResult:
    cid = "infra.postgres.env_example"
    manifest = _safe_manifest(ctx)
    if manifest is None or not manifest.features.postgres:
        return CheckResult(cid, True, "(ignorado — Postgres desligado no manifest.)")

    kv, _ = parse_env_kv(ctx.root / ".env.example")
    missing = []
    for key in ("POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD"):
        if kv.get(key) in (None, ""):
            missing.append(key)
    if missing:
        joined = ", ".join(missing)
        return CheckResult(
            cid,
            False,
            f"[FG503] Variáveis ausentes ou vazias no .env.example: {joined}",
        )

    return CheckResult(cid, True, ".env.example contém chaves Postgres.")


def check_infra_redis_service(ctx: CheckContext) -> CheckResult:
    cid = "infra.redis.compose_service"
    manifest = _safe_manifest(ctx)
    if manifest is None or not manifest.features.redis:
        return CheckResult(cid, True, "(ignorado — Redis desligado no manifest.)")

    doc = _compose(ctx)
    services = doc.get("services") if doc else None
    if not isinstance(services, dict):
        services = {}

    if "redis" not in services:
        return CheckResult(cid, False, "[FG511] Serviço `redis` ausente em docker-compose.yml.")

    return CheckResult(cid, True, "Serviço `redis` declarado.")


def check_infra_redis_volume(ctx: CheckContext) -> CheckResult:
    cid = "infra.redis.named_volume"
    manifest = _safe_manifest(ctx)
    if manifest is None or not manifest.features.redis:
        return CheckResult(cid, True, "(ignorado — Redis desligado no manifest.)")

    doc = _compose(ctx)
    volumes = doc.get("volumes") if doc else None
    if not isinstance(volumes, dict):
        volumes = {}

    if "redis_data" not in volumes:
        return CheckResult(cid, False, "[FG512] Volume nomeado `redis_data` ausente no compose.")

    return CheckResult(cid, True, "Volume `redis_data` registrado na raiz.")


def check_infra_redis_env(ctx: CheckContext) -> CheckResult:
    cid = "infra.redis.env_example"
    manifest = _safe_manifest(ctx)
    if manifest is None or not manifest.features.redis:
        return CheckResult(cid, True, "(ignorado — Redis desligado no manifest.)")

    kv, _ = parse_env_kv(ctx.root / ".env.example")
    if not kv.get("REDIS_URL"):
        return CheckResult(cid, False, "[FG513] REDIS_URL ausente no .env.example.")

    return CheckResult(cid, True, "REDIS_URL presente.")


def check_infra_rabbitmq_service(ctx: CheckContext) -> CheckResult:
    cid = "infra.rabbitmq.compose_service"
    manifest = _safe_manifest(ctx)
    if manifest is None or not manifest.features.rabbitmq:
        return CheckResult(cid, True, "(ignorado — RabbitMQ desligado no manifest.)")

    doc = _compose(ctx)
    services = doc.get("services") if doc else None
    if not isinstance(services, dict):
        services = {}

    if "rabbitmq" not in services:
        return CheckResult(cid, False, "[FG521] Serviço `rabbitmq` ausente em docker-compose.yml.")

    return CheckResult(cid, True, "Serviço `rabbitmq` declarado.")


def check_infra_rabbitmq_volume(ctx: CheckContext) -> CheckResult:
    cid = "infra.rabbitmq.named_volume"
    manifest = _safe_manifest(ctx)
    if manifest is None or not manifest.features.rabbitmq:
        return CheckResult(cid, True, "(ignorado — RabbitMQ desligado no manifest.)")

    doc = _compose(ctx)
    volumes = doc.get("volumes") if doc else None
    if not isinstance(volumes, dict):
        volumes = {}

    if "rabbitmq_data" not in volumes:
        return CheckResult(cid, False, "[FG522] Volume nomeado `rabbitmq_data` ausente no compose.")

    return CheckResult(cid, True, "Volume `rabbitmq_data` registrado na raiz.")


def check_infra_rabbitmq_env(ctx: CheckContext) -> CheckResult:
    cid = "infra.rabbitmq.env_example"
    manifest = _safe_manifest(ctx)
    if manifest is None or not manifest.features.rabbitmq:
        return CheckResult(cid, True, "(ignorado — RabbitMQ desligado no manifest.)")

    kv, _ = parse_env_kv(ctx.root / ".env.example")
    missing: list[str] = []
    for key in ("RABBITMQ_DEFAULT_USER", "RABBITMQ_DEFAULT_PASS"):
        if kv.get(key) in (None, ""):
            missing.append(key)

    if missing:
        joined = ", ".join(missing)
        return CheckResult(
            cid,
            False,
            f"[FG523] Variáveis ausentes ou vazias no .env.example: {joined}",
        )

    return CheckResult(cid, True, ".env.example contém variáveis RabbitMQ.")
