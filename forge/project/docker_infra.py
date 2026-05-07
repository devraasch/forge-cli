from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

import yaml

from forge.core.errors import ForgeError
from forge.manifests.io import load_manifest, save_manifest
from forge.manifests.models import ForgeManifest, manifest_path

InfraKind = Literal["postgres", "redis", "rabbitmq"]

COMPOSE_PATH_NAME = "docker-compose.yml"


def _compose_file(root: Path) -> Path:
    return root / COMPOSE_PATH_NAME


def _env_example_path(root: Path) -> Path:
    return root / ".env.example"


def load_compose_document(root: Path) -> dict[str, Any]:
    path = _compose_file(root)
    if not path.is_file():
        msg = f"docker-compose.yml não encontrado em {root}"
        raise ForgeError(msg)
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        msg = "docker-compose.yml deve ser um mapa YAML na raiz."
        raise ForgeError(msg)
    return raw


def save_compose_document(root: Path, data: dict[str, Any]) -> None:
    text = yaml.safe_dump(data, sort_keys=False, default_flow_style=False, allow_unicode=True)
    path = _compose_file(root)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def parse_env_kv(path: Path) -> tuple[dict[str, str], list[str]]:
    """Lê `.env.example` em chave/valor preservando linhas não chave-valor onde possível."""
    if not path.is_file():
        return {}, []

    kv: dict[str, str] = {}
    preamble: list[str] = []

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            preamble.append(line)
            continue
        if "=" not in line:
            preamble.append(line)
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        if not key:
            preamble.append(line)
            continue
        kv[key] = val.strip()
    # simplificação: apenas chaves ordenadas em escrita nova (ver rebuild)
    return kv, preamble


def rebuild_env_example(path: Path, kv: dict[str, str]) -> None:
    """Reescreve `.env.example` sem duplicar chaves."""
    ordered = sorted(kv.items())
    lines = ["# valores de exemplo gerados/atualizados pelo Forge"]
    lines.extend(f"{k}={v}" for k, v in ordered)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def merge_env_updates(
    path: Path,
    updates: dict[str, str],
    *,
    interactive: bool,
    on_value_conflict: Callable[[str, str, str], bool] | None,
) -> tuple[bool, list[str]]:
    """
    Merge de chaves novas/atualizações.
    Devolve flags (altered, msgs). Conflitos = valor atual diferente.
    """
    kv, _ignored = parse_env_kv(path)

    msgs: list[str] = []

    altered = False
    for key, proposed in updates.items():
        existing = kv.get(key)
        if existing is None:
            kv[key] = proposed
            altered = True
            msgs.append(f"Adicionando em .env.example: {key}")
            continue

        if existing == proposed:
            msgs.append(f"Chave já presente compatível em .env.example: {key}")
            continue

        if interactive:
            if on_value_conflict is None:
                raise ForgeError("Fluxo sem callback de sobrescrita (erro interno).")
            if on_value_conflict(key, existing, proposed):
                kv[key] = proposed
                altered = True
                msgs.append(f"Atualizada chave `{key}` no .env.example")
            else:
                msg = (
                    "Operação abortada ao mesclar .env.example: "
                    + f"não atualizei `{key}` (valor divergente existente)."
                )
                raise ForgeError(msg)
        else:
            raise ForgeError(
                "Variável já existe em `.env.example` com outro valor. "
                + f"Troca necessária em `{key}` — finalize manualmente ou use modo interativo."
            )

    if altered:
        rebuild_env_example(path, kv)

    return altered, msgs


def _ensure_manifest_docker_ready(manifest: ForgeManifest) -> None:
    if manifest.features.docker is not True:
        raise ForgeError(
            "Docker ainda não está habilitado. Rode primeiro `forge add docker` "
            "(ou defina manualmente features.docker=true no forge.yaml)."
        )


def postgres_service_stub() -> dict[str, Any]:
    return {
        "image": "postgres:16-alpine",
        "ports": ["5432:5432"],
        "environment": {
            "POSTGRES_DB": "${POSTGRES_DB}",
            "POSTGRES_USER": "${POSTGRES_USER}",
            "POSTGRES_PASSWORD": "${POSTGRES_PASSWORD}",
        },
        "volumes": ["postgres_data:/var/lib/postgresql/data"],
    }


def redis_service_stub() -> dict[str, Any]:
    return {
        "image": "redis:7-alpine",
        "ports": ["6379:6379"],
        "command": "redis-server --appendonly yes",
        "volumes": ["redis_data:/data"],
    }


def rabbitmq_service_stub() -> dict[str, Any]:
    return {
        "image": "rabbitmq:3-management-alpine",
        "ports": ["5672:5672", "15672:15672"],
        "environment": {
            "RABBITMQ_DEFAULT_USER": "${RABBITMQ_DEFAULT_USER}",
            "RABBITMQ_DEFAULT_PASS": "${RABBITMQ_DEFAULT_PASS}",
        },
        "volumes": ["rabbitmq_data:/var/lib/rabbitmq"],
    }


def postgres_env_defaults() -> dict[str, str]:
    return {
        "POSTGRES_DB": "app",
        "POSTGRES_USER": "app",
        "POSTGRES_PASSWORD": "app",
    }


def redis_env_defaults() -> dict[str, str]:
    return {"REDIS_URL": "redis://redis:6379/0"}


def rabbitmq_env_defaults() -> dict[str, str]:
    return {
        "RABBITMQ_DEFAULT_USER": "app",
        "RABBITMQ_DEFAULT_PASS": "app",
    }


def _normalize_compose_roots(doc: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    services_raw = doc.get("services") or {}
    volumes_raw = doc.get("volumes")

    if not isinstance(services_raw, dict):
        msg = "docker-compose.yml: `services` precisa ser um mapa YAML."
        raise ForgeError(msg)
    if volumes_raw is None:
        volumes = {}
    elif not isinstance(volumes_raw, dict):
        msg = "docker-compose.yml: `volumes` precisa ser um mapa YAML."
        raise ForgeError(msg)
    else:
        volumes = volumes_raw

    doc["services"] = services_raw
    doc["volumes"] = volumes
    return services_raw, volumes


INFRA_ENV_DEFAULTS: dict[InfraKind, dict[str, str]] = {
    "postgres": postgres_env_defaults(),
    "redis": redis_env_defaults(),
    "rabbitmq": rabbitmq_env_defaults(),
}

INFRA_IDENTIFIERS: dict[InfraKind, str] = {
    "postgres": "postgres",
    "redis": "redis",
    "rabbitmq": "rabbitmq",
}

INFRA_SERVICES: dict[InfraKind, dict[str, Any]] = {
    "postgres": postgres_service_stub(),
    "redis": redis_service_stub(),
    "rabbitmq": rabbitmq_service_stub(),
}

INFRA_VOLUMES: dict[InfraKind, str] = {
    "postgres": "postgres_data",
    "redis": "redis_data",
    "rabbitmq": "rabbitmq_data",
}


def add_infra_service(
    root: Path,
    kind: InfraKind,
    *,
    interactive: bool,
    env_conflict_resolver: Callable[[str, str, str], bool] | None,
) -> list[str]:
    """Altera compose + .env.example e atualiza forge.yaml."""
    mf_path = manifest_path(root)
    manifest = load_manifest(mf_path)
    _ensure_manifest_docker_ready(manifest)

    doc = load_compose_document(root)

    svc_name = INFRA_IDENTIFIERS[kind]
    volume_keys = INFRA_VOLUMES[kind]

    msgs: list[str] = []

    services, volumes = _normalize_compose_roots(doc)

    compose_changed = False

    needs_service = svc_name not in services
    if needs_service:
        services[svc_name] = INFRA_SERVICES[kind]
        compose_changed = True
        msgs.append(f"Incluí serviço `{svc_name}` em docker-compose.yml")
    else:
        msgs.append(f"Serviço `{svc_name}` já existia — não dupliquei o bloco.")

    if volume_keys not in volumes:
        volumes[volume_keys] = {}
        compose_changed = True
        msgs.append(f"Nome de volume declarado `{volume_keys}` registrado.")
    else:
        msgs.append(f"Volume `{volume_keys}` já existe — preservado.")

    if compose_changed:
        save_compose_document(root, doc)

    updates = INFRA_ENV_DEFAULTS[kind]
    altered_env, env_msgs = merge_env_updates(
        _env_example_path(root),
        updates,
        interactive=interactive,
        on_value_conflict=env_conflict_resolver,
    )

    msgs.extend(env_msgs)

    feature_field = INFRA_IDENTIFIERS[kind]
    patched_features = manifest.features.model_copy(update={feature_field: True})
    manifest_new = manifest.model_copy(update={"features": patched_features})
    save_manifest(mf_path, manifest_new)
    msgs.append(f"forge.yaml atualizado (`features.{feature_field} = true`).")

    if altered_env:
        msgs.append("`.env.example` sincronizado com as novas credenciais/endpoints esperados.")

    return msgs
