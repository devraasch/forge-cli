from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

import questionary
from rich.console import Console
from rich.table import Table

from forge.cli import prompts
from forge.core.errors import ForgeError
from forge.manifests.models import FeaturesSection
from forge.project.docker_addon import apply_docker_files
from forge.project.docker_infra import InfraKind, add_infra_service
from forge.project.services import Style, startproject, validate_new_project_target

PresetKey = Literal["minimal_api", "saas_basic", "api_queues", "enterprise_base", "custom"]
ExcludeCustomPreset = Literal["minimal_api", "saas_basic", "api_queues", "enterprise_base"]


@dataclass(frozen=True)
class StartProjectPlan:
    name: str
    style: Style
    docker: bool
    postgres: bool
    redis: bool
    rabbitmq: bool
    pydantic_settings: bool
    preset_label: str | None = None


@dataclass(frozen=True)
class StartProjectOutcome:
    root: Path
    plan: StartProjectPlan


@dataclass(frozen=True)
class StartProjectCliOverrides:
    """Valores vindos da CLI; `None` = não informado (não sobrescreve o preset/respostas)."""

    style: Style | None = None
    docker: bool | None = None
    postgres: bool | None = None
    redis: bool | None = None
    rabbitmq: bool | None = None
    pydantic_settings: bool | None = None


@dataclass(frozen=True)
class _PresetBody:
    style: Style
    pydantic_settings: bool
    docker: bool
    postgres: bool
    redis: bool
    rabbitmq: bool


_PRESET_BODIES: dict[ExcludeCustomPreset, _PresetBody] = {
    "minimal_api": _PresetBody("practical", True, False, False, False, False),
    "saas_basic": _PresetBody("practical", True, True, True, False, False),
    "api_queues": _PresetBody("practical", True, True, True, True, True),
    "enterprise_base": _PresetBody("academic", True, True, True, True, True),
}

_PRESET_LABELS: dict[PresetKey, str] = {
    "minimal_api": "API mínima",
    "saas_basic": "SaaS básico",
    "api_queues": "API com filas",
    "enterprise_base": "Enterprise base",
    "custom": "Customizado",
}


def cli_overrides_from_options(
    *,
    style: str | None,
    docker: bool | None,
    postgres: bool | None,
    redis: bool | None,
    rabbitmq: bool | None,
    pydantic_settings: bool | None,
) -> StartProjectCliOverrides:
    st: Style | None = None
    if style is not None:
        if style not in ("practical", "academic"):
            raise ForgeError('Use --style "practical" ou "academic".')
        st = style  # type: ignore[assignment]
    return StartProjectCliOverrides(
        style=st,
        docker=docker,
        postgres=postgres,
        redis=redis,
        rabbitmq=rabbitmq,
        pydantic_settings=pydantic_settings,
    )


def apply_cli_overrides(
    plan: StartProjectPlan,
    overrides: StartProjectCliOverrides,
) -> StartProjectPlan:
    fields: dict = {}
    if overrides.style is not None:
        fields["style"] = overrides.style
    if overrides.docker is not None:
        fields["docker"] = overrides.docker
    if overrides.postgres is not None:
        fields["postgres"] = overrides.postgres
    if overrides.redis is not None:
        fields["redis"] = overrides.redis
    if overrides.rabbitmq is not None:
        fields["rabbitmq"] = overrides.rabbitmq
    if overrides.pydantic_settings is not None:
        fields["pydantic_settings"] = overrides.pydantic_settings
    return replace(plan, **fields) if fields else plan


def coerce_docker_if_infra(plan: StartProjectPlan) -> StartProjectPlan:
    """Postgres/Redis/RabbitMQ exigem Docker habilitado."""
    wants = plan.postgres or plan.redis or plan.rabbitmq
    if wants and not plan.docker:
        return replace(plan, docker=True)
    return plan


def _ask_preset_choice() -> PresetKey | None:
    answered = questionary.select(
        "Escolha o preset do projeto:",
        choices=[
            questionary.Choice(_PRESET_LABELS["minimal_api"], "minimal_api"),
            questionary.Choice(_PRESET_LABELS["saas_basic"], "saas_basic"),
            questionary.Choice(_PRESET_LABELS["api_queues"], "api_queues"),
            questionary.Choice(_PRESET_LABELS["enterprise_base"], "enterprise_base"),
            questionary.Choice(_PRESET_LABELS["custom"], "custom"),
        ],
    ).ask()
    if answered not in (
        "minimal_api",
        "saas_basic",
        "api_queues",
        "enterprise_base",
        "custom",
    ):
        return None
    return answered  # type: ignore[return-value]


def _plan_from_preset(name: str, key: ExcludeCustomPreset) -> StartProjectPlan:
    body = _PRESET_BODIES[key]
    return StartProjectPlan(
        name=name,
        style=body.style,
        docker=body.docker,
        postgres=body.postgres,
        redis=body.redis,
        rabbitmq=body.rabbitmq,
        pydantic_settings=body.pydantic_settings,
        preset_label=_PRESET_LABELS[key],
    )


def _interactive_custom_plan(name: str, style_hint: str | None) -> StartProjectPlan:
    sty = prompts.ask_style(style_hint)
    pyd = prompts.ask_yes_no(
        "Incluir pydantic-settings (app/settings.py)?",
        default=True,
    )
    dock = prompts.ask_yes_no("Habilitar Docker (Dockerfile + compose)?", default=False)
    pg = prompts.ask_yes_no("Adicionar Postgres ao Compose?", default=False)
    rd = prompts.ask_yes_no("Adicionar Redis ao Compose?", default=False)
    rq = prompts.ask_yes_no("Adicionar RabbitMQ ao Compose?", default=False)
    return StartProjectPlan(
        name=name,
        style=sty,
        docker=dock,
        postgres=pg,
        redis=rd,
        rabbitmq=rq,
        pydantic_settings=pyd,
        preset_label=_PRESET_LABELS["custom"],
    )


def _render_summary(console: Console, plan: StartProjectPlan) -> None:
    table = Table(title="Resumo do projeto", show_header=True, header_style="bold")
    table.add_column("Opção")
    table.add_column("Valor")
    table.add_row("Preset", plan.preset_label or "—")
    table.add_row("Nome", plan.name)
    table.add_row("Estilo", plan.style)
    table.add_row("pydantic-settings", "sim" if plan.pydantic_settings else "não")
    table.add_row("Docker", "sim" if plan.docker else "não")
    table.add_row("Postgres", "sim" if plan.postgres else "não")
    table.add_row("Redis", "sim" if plan.redis else "não")
    table.add_row("RabbitMQ", "sim" if plan.rabbitmq else "não")
    console.print(table)


def interactive_build_plan(
    parent: Path,
    name: str | None,
    style: str | None,
    console: Console,
    *,
    overrides: StartProjectCliOverrides,
) -> StartProjectPlan | None:
    pname = prompts.ask_project_name(name)
    validate_new_project_target(parent, pname)

    choice = _ask_preset_choice()
    if choice is None:
        return None

    if choice == "custom":
        base = _interactive_custom_plan(pname, style)
    else:
        base = _plan_from_preset(pname, choice)

    merged = coerce_docker_if_infra(apply_cli_overrides(base, overrides))
    _render_summary(console, merged)

    if not prompts.confirm_create_project_summary():
        return None
    return merged


def non_interactive_plan(
    name: str | None,
    style: str | None,
    overrides: StartProjectCliOverrides,
) -> StartProjectPlan:
    pname = prompts.ask_project_name(name)
    sty = prompts.ask_style(style)
    plan = StartProjectPlan(
        name=pname,
        style=sty,
        docker=False,
        postgres=False,
        redis=False,
        rabbitmq=False,
        pydantic_settings=False,
        preset_label=None,
    )
    return coerce_docker_if_infra(apply_cli_overrides(plan, overrides))


def execute_plan(parent: Path, plan: StartProjectPlan, *, interactive: bool) -> Path:
    """Scaffold físico conforme plano."""
    plan = coerce_docker_if_infra(plan)
    bootstrap = FeaturesSection(
        docker=False,
        postgres=plan.postgres,
        redis=plan.redis,
        rabbitmq=plan.rabbitmq,
        pydantic_settings=plan.pydantic_settings,
    )
    overwrite_cb = prompts.confirm_overwrite if interactive else None

    root = startproject(parent, plan.name, plan.style, bootstrap_features=bootstrap)

    if plan.docker:
        apply_docker_files(
            root,
            interactive=interactive,
            overwrite_callback=overwrite_cb,
        )

    resolver = prompts.confirm_env_value_change if interactive else None

    def _infra(kind: InfraKind, enabled: bool) -> None:
        if enabled:
            add_infra_service(
                root,
                kind,
                interactive=interactive,
                env_conflict_resolver=resolver,
            )

    _infra("postgres", plan.postgres)
    _infra("redis", plan.redis)
    _infra("rabbitmq", plan.rabbitmq)

    return root


def emit_next_steps(console: Console, outcome: StartProjectOutcome) -> None:
    plan = outcome.plan
    console.print("\n[bold]Próximos passos sugeridos:[/]")
    console.print(f"  cd [cyan]{outcome.root.name}[/]")
    console.print("  uv sync")
    if plan.docker and (plan.postgres or plan.redis or plan.rabbitmq):
        console.print("  docker compose up -d")
    console.print("  uv run forge doctor")


def run_start_project(
    parent: Path,
    name: str | None,
    style: str | None,
    console: Console,
    *,
    overrides: StartProjectCliOverrides | None = None,
) -> StartProjectOutcome | None:
    ovr = overrides or StartProjectCliOverrides()
    interactive = prompts.is_interactive()

    try:
        if interactive:
            plan = interactive_build_plan(parent, name, style, console, overrides=ovr)
            if plan is None:
                return None
        else:
            plan = non_interactive_plan(name, style, overrides=ovr)
    except ForgeError:
        raise

    root = execute_plan(parent, plan, interactive=interactive)
    return StartProjectOutcome(root=root, plan=plan)
