"""Registro das verificações (extensível: importe e acrescente a DEFAULT_CHECKS)."""

from __future__ import annotations

from forge.checks.base import CheckFn
from forge.checks.builtins import (
    check_app_layout,
    check_base_files,
    check_manifest_schema,
    check_yaml_syntax,
)
from forge.checks.docker_files import (
    check_docker_compose,
    check_docker_dockerfile,
    check_dockerignore,
)
from forge.checks.infra_compose import (
    check_infra_postgres_env,
    check_infra_postgres_service,
    check_infra_postgres_volume,
    check_infra_rabbitmq_env,
    check_infra_rabbitmq_service,
    check_infra_rabbitmq_volume,
    check_infra_redis_env,
    check_infra_redis_service,
    check_infra_redis_volume,
)

DEFAULT_CHECKS: list[CheckFn] = [
    check_yaml_syntax,
    check_manifest_schema,
    check_base_files,
    check_app_layout,
    check_docker_dockerfile,
    check_docker_compose,
    check_dockerignore,
    check_infra_postgres_service,
    check_infra_postgres_volume,
    check_infra_postgres_env,
    check_infra_redis_service,
    check_infra_redis_volume,
    check_infra_redis_env,
    check_infra_rabbitmq_service,
    check_infra_rabbitmq_volume,
    check_infra_rabbitmq_env,
]
