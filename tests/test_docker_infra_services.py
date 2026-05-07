from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from forge.checks.runner import checks_passed, run_checks
from forge.core.errors import ForgeError
from forge.manifests.io import load_manifest
from forge.manifests.models import manifest_path
from forge.project.docker_addon import apply_docker_files
from forge.project.docker_infra import add_infra_service, parse_env_kv
from forge.project.services import startproject


def _project_with_docker(tmp_path: Path) -> Path:
    root = startproject(tmp_path, "docksvc", "practical")
    apply_docker_files(root, interactive=False, overwrite_callback=None)
    return root


def test_requires_docker_feature(tmp_path: Path) -> None:
    root = startproject(tmp_path, "nodocker", "practical")
    with pytest.raises(ForgeError, match="forge add docker"):
        add_infra_service(root, "postgres", interactive=False, env_conflict_resolver=None)


def test_add_postgres_updates_manifest_and_compose(tmp_path: Path) -> None:
    root = _project_with_docker(tmp_path)
    add_infra_service(root, "postgres", interactive=False, env_conflict_resolver=None)

    mf = load_manifest(manifest_path(root))
    assert mf.features.postgres is True

    doc = yaml.safe_load((root / "docker-compose.yml").read_text(encoding="utf-8"))
    assert "postgres" in doc["services"]
    assert doc["services"]["postgres"]["image"] == "postgres:16-alpine"
    assert "postgres_data" in doc["volumes"]

    kv, _ = parse_env_kv(root / ".env.example")
    assert kv["POSTGRES_DB"] == "app"


def test_add_redis_updates(tmp_path: Path) -> None:
    root = _project_with_docker(tmp_path)
    add_infra_service(root, "redis", interactive=False, env_conflict_resolver=None)

    mf = load_manifest(manifest_path(root))
    assert mf.features.redis is True

    doc = yaml.safe_load((root / "docker-compose.yml").read_text(encoding="utf-8"))
    assert doc["services"]["redis"]["command"] == "redis-server --appendonly yes"

    kv, _ = parse_env_kv(root / ".env.example")
    assert kv["REDIS_URL"] == "redis://redis:6379/0"


def test_add_rabbitmq_updates(tmp_path: Path) -> None:
    root = _project_with_docker(tmp_path)
    add_infra_service(root, "rabbitmq", interactive=False, env_conflict_resolver=None)

    mf = load_manifest(manifest_path(root))
    assert mf.features.rabbitmq is True

    doc = yaml.safe_load((root / "docker-compose.yml").read_text(encoding="utf-8"))
    ports = doc["services"]["rabbitmq"]["ports"]
    assert sorted(ports) == sorted(["5672:5672", "15672:15672"])

    kv, _ = parse_env_kv(root / ".env.example")
    assert kv["RABBITMQ_DEFAULT_USER"] == "app"


def test_idempotent_postgres_keeps_stable_compose_service(tmp_path: Path) -> None:
    root = _project_with_docker(tmp_path)
    compose_path = root / "docker-compose.yml"
    add_infra_service(root, "postgres", interactive=False, env_conflict_resolver=None)
    svc_once = yaml.safe_load(compose_path.read_text(encoding="utf-8"))["services"]["postgres"]
    add_infra_service(root, "postgres", interactive=False, env_conflict_resolver=None)
    svc_twice = yaml.safe_load(compose_path.read_text(encoding="utf-8"))["services"]["postgres"]

    assert svc_once["image"] == svc_twice["image"]
    assert svc_once["ports"] == svc_twice["ports"]


def test_noninteractive_env_conflict(tmp_path: Path) -> None:
    root = _project_with_docker(tmp_path)
    env_path = root / ".env.example"
    env_path.write_text("POSTGRES_DB=legacy\nAPP_ENV=x\n", encoding="utf-8")

    with pytest.raises(ForgeError, match=r"\.env\.example"):
        add_infra_service(root, "postgres", interactive=False, env_conflict_resolver=None)


def test_check_fails_when_postgres_missing_in_compose(tmp_path: Path) -> None:
    root = _project_with_docker(tmp_path)
    add_infra_service(root, "postgres", interactive=False, env_conflict_resolver=None)

    compose_path = root / "docker-compose.yml"
    doc = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
    del doc["services"]["postgres"]
    compose_path.write_text(
        yaml.safe_dump(doc, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )

    results = run_checks(root)
    assert checks_passed(results) is False
    details = "".join(r.detail for r in results if not r.ok)
    assert "[FG501]" in details


def test_checks_pass_when_all_infra_defined(tmp_path: Path) -> None:
    root = _project_with_docker(tmp_path)
    add_infra_service(root, "postgres", interactive=False, env_conflict_resolver=None)
    add_infra_service(root, "redis", interactive=False, env_conflict_resolver=None)
    add_infra_service(root, "rabbitmq", interactive=False, env_conflict_resolver=None)

    assert checks_passed(run_checks(root))
