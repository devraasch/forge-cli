from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from forge.checks.runner import checks_passed, run_checks
from forge.cli import prompts
from forge.manifests.io import load_manifest
from forge.manifests.models import manifest_path
from forge.project import startproject_flow
from forge.project.discovery import find_project_root
from forge.project.docker_addon import DockerAddOutcome, apply_docker_files
from forge.project.docker_infra import InfraKind, add_infra_service
from forge.project.doctor import analyze_project
from forge.project.services import startapp
from forge.project.tree_view import show_tree

app = typer.Typer(
    help="Forge — scaffolding e validação arquitetural para projetos FastAPI.",
    no_args_is_help=True,
)
console = Console()

add_app = typer.Typer(help="Adiciona recursos ao projeto Forge atual.")

docker_app = typer.Typer(help="Integrações Docker Compose adicionais.")
docker_add_app = typer.Typer(help="Adiciona serviços de infraestrutura ao compose atual.")


def _require_forge_root() -> Path:
    root = find_project_root()
    if root is None:
        console.print(
            "[red]Não encontrei forge.yaml a partir do diretório atual "
            "(subindo pelas pastas).[/red]",
        )
        raise typer.Exit(code=1)
    return root


def _infra_messages(messages: list[str]) -> None:
    for line in messages:
        console.print(f"- {line}")


def _docker_infra(kind: InfraKind) -> None:
    root = _require_forge_root()
    interactive = prompts.is_interactive()
    resolver = prompts.confirm_env_value_change if interactive else None
    messages = add_infra_service(
        root,
        kind,
        interactive=interactive,
        env_conflict_resolver=resolver,
    )
    console.print("[green]Infra Compose atualizada.[/]")
    _infra_messages(messages)


@app.command("startproject")
def startproject_cmd(
    name: str | None = typer.Argument(None, help="Nome do projeto (snake_case)."),
    style: str | None = typer.Option(
        None,
        "--style",
        help="practical (camadas simples) ou academic (pastas DDD).",
    ),
    docker: bool | None = typer.Option(
        None,
        "--docker/--no-docker",
        help="Dockerfile + compose (substitui preset no modo interativo).",
    ),
    postgres: bool | None = typer.Option(
        None,
        "--postgres/--no-postgres",
        help="Serviço Postgres no compose.",
    ),
    redis: bool | None = typer.Option(
        None,
        "--redis/--no-redis",
        help="Serviço Redis no compose.",
    ),
    rabbitmq: bool | None = typer.Option(
        None,
        "--rabbitmq/--no-rabbitmq",
        help="Serviço RabbitMQ no compose.",
    ),
    pydantic_settings: bool | None = typer.Option(
        None,
        "--settings/--no-settings",
        help="Gerar app/settings.py com pydantic-settings.",
    ),
) -> None:
    overrides = startproject_flow.cli_overrides_from_options(
        style=style,
        docker=docker,
        postgres=postgres,
        redis=redis,
        rabbitmq=rabbitmq,
        pydantic_settings=pydantic_settings,
    )
    outcome = startproject_flow.run_start_project(
        Path.cwd(),
        name,
        style,
        console,
        overrides=overrides,
    )
    if outcome is None:
        raise typer.Exit(code=0)
    console.print(f"[green]Projeto criado em[/] {outcome.root}")
    startproject_flow.emit_next_steps(console, outcome)


@app.command("startapp")
def startapp_cmd(
    name: str | None = typer.Argument(None, help="Nome do app (snake_case)."),
) -> None:
    root = _require_forge_root()
    slug = prompts.ask_app_name(name)
    app_path = startapp(root, slug)
    console.print(f"[green]App criado em[/] {app_path}")


@app.command("tree")
def tree_cmd() -> None:
    root = _require_forge_root()
    manifest = load_manifest(manifest_path(root))
    show_tree(console, manifest)


@app.command("check")
def check_cmd() -> None:
    root = _require_forge_root()
    results = run_checks(root)
    table = Table(title="forge check", show_lines=True)
    table.add_column("Check", style="cyan", no_wrap=True)
    table.add_column("OK", justify="center")
    table.add_column("Detalhe")

    for r in results:
        ok_mark = "[green]sim[/]" if r.ok else "[red]não[/]"
        table.add_row(r.check_id, ok_mark, r.detail)

    console.print(table)
    if not checks_passed(results):
        raise typer.Exit(code=1)


@add_app.command("docker")
def add_docker_cmd() -> None:
    root = _require_forge_root()
    interactive = prompts.is_interactive()
    outcome: DockerAddOutcome = apply_docker_files(
        root,
        interactive=interactive,
        overwrite_callback=prompts.confirm_overwrite if interactive else None,
    )
    if outcome.already_enabled:
        console.print(
            "[yellow]Docker já está habilitado em forge.yaml; "
            "não alterei arquivos para evitar sobrescritas.[/yellow]",
        )
        return
    console.print(
        "[green]Dockerfile, docker-compose.yml e .dockerignore criados; "
        "forge.yaml atualizado (features.docker = true).[/green]",
    )


@docker_add_app.command("postgres")
def docker_add_postgres_cmd() -> None:
    _docker_infra("postgres")


@docker_add_app.command("redis")
def docker_add_redis_cmd() -> None:
    _docker_infra("redis")


@docker_add_app.command("rabbitmq")
def docker_add_rabbitmq_cmd() -> None:
    _docker_infra("rabbitmq")


docker_app.add_typer(docker_add_app, name="add")
app.add_typer(docker_app, name="docker")
app.add_typer(add_app, name="add")


@app.command("doctor")
def doctor_cmd() -> None:
    root = _require_forge_root()
    rows = analyze_project(root)
    table = Table(title="forge doctor", show_header=True, header_style="bold")
    table.add_column("Item")
    table.add_column("OK", justify="center")
    table.add_column("Nota")

    for label, ok, detail in rows:
        ok_mark = "[green]sim[/]" if ok else "[red]não[/]"
        table.add_row(label, ok_mark, detail)

    console.print(table)
    if not all(ok for _, ok, _ in rows):
        raise typer.Exit(code=1)


def run() -> None:
    app()
