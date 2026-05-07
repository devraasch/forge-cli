from __future__ import annotations

from pathlib import Path

import pytest
from rich.console import Console

from forge.checks.runner import checks_passed, run_checks
from forge.cli import prompts
from forge.core.errors import ForgeError
from forge.manifests.io import load_manifest
from forge.manifests.models import manifest_path
from forge.project import startproject_flow
from forge.project.startproject_flow import (
    StartProjectCliOverrides,
    StartProjectPlan,
    apply_cli_overrides,
    cli_overrides_from_options,
    coerce_docker_if_infra,
    execute_plan,
    run_start_project,
)


def test_noninteractive_missing_name_raises(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(prompts, "is_interactive", lambda: False)
    console = Console(file=None, stderr=None)

    with pytest.raises(ForgeError, match="não interativo"):
        run_start_project(tmp_path, None, None, console)


def test_noninteractive_requires_style(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(prompts, "is_interactive", lambda: False)

    console = Console(file=None, stderr=None)

    with pytest.raises(ForgeError):
        run_start_project(tmp_path, "myapi", None, console)


def test_noninteractive_named_and_style(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(prompts, "is_interactive", lambda: False)
    outcome = run_start_project(tmp_path, "fastsvc", "practical", Console(file=None, stderr=None))
    assert outcome is not None

    root = outcome.root

    results = run_checks(root)
    assert checks_passed(results)


def test_execute_plan_postgres_adds_stack(tmp_path: Path) -> None:
    plan = StartProjectPlan(
        name="pgproj",
        style="practical",
        docker=False,
        postgres=True,
        redis=False,
        rabbitmq=False,
        pydantic_settings=False,
    )
    root = execute_plan(tmp_path, plan, interactive=False)

    assert checks_passed(run_checks(root))


def test_execute_minimal_without_docker(tmp_path: Path) -> None:
    plan = StartProjectPlan(
        name="plain",
        style="practical",
        docker=False,
        postgres=False,
        redis=False,
        rabbitmq=False,
        pydantic_settings=False,
    )
    root = execute_plan(tmp_path, plan, interactive=False)
    assert checks_passed(run_checks(root))
    assert not (root / "docker-compose.yml").is_file()


def test_preset_minimal_api_valid(tmp_path: Path) -> None:
    plan = StartProjectPlan(
        name="minapi",
        style="practical",
        docker=False,
        postgres=False,
        redis=False,
        rabbitmq=False,
        pydantic_settings=True,
        preset_label="API mínima",
    )
    root = execute_plan(tmp_path, plan, interactive=False)
    assert checks_passed(run_checks(root))
    man = load_manifest(manifest_path(root))
    assert man.features.pydantic_settings is True
    assert man.features.docker is False


def test_preset_saas_basic_docker_postgres_settings(tmp_path: Path) -> None:
    plan = StartProjectPlan(
        name="saasx",
        style="practical",
        docker=True,
        postgres=True,
        redis=False,
        rabbitmq=False,
        pydantic_settings=True,
        preset_label="SaaS básico",
    )
    root = execute_plan(tmp_path, plan, interactive=False)
    assert checks_passed(run_checks(root))
    man = load_manifest(manifest_path(root))
    assert man.features.docker is True
    assert man.features.postgres is True
    assert man.features.pydantic_settings is True
    assert (root / "docker-compose.yml").is_file()
    assert (root / "app" / "settings.py").is_file()


def test_preset_api_queues_all_infra(tmp_path: Path) -> None:
    plan = StartProjectPlan(
        name="queued",
        style="practical",
        docker=True,
        postgres=True,
        redis=True,
        rabbitmq=True,
        pydantic_settings=True,
        preset_label="API com filas",
    )
    root = execute_plan(tmp_path, plan, interactive=False)
    assert checks_passed(run_checks(root))
    man = load_manifest(manifest_path(root))
    assert man.features.redis is True
    assert man.features.rabbitmq is True


def test_preset_enterprise_academic(tmp_path: Path) -> None:
    plan = StartProjectPlan(
        name="entco",
        style="academic",
        docker=True,
        postgres=True,
        redis=True,
        rabbitmq=True,
        pydantic_settings=True,
        preset_label="Enterprise base",
    )
    root = execute_plan(tmp_path, plan, interactive=False)
    man = load_manifest(manifest_path(root))
    assert man.project.style == "academic"
    assert checks_passed(run_checks(root))


def test_custom_plan_like_flow(tmp_path: Path) -> None:
    plan = StartProjectPlan(
        name="cust",
        style="practical",
        docker=False,
        postgres=False,
        redis=False,
        rabbitmq=False,
        pydantic_settings=False,
        preset_label="Customizado",
    )
    root = execute_plan(tmp_path, plan, interactive=False)
    assert checks_passed(run_checks(root))


def test_cli_flags_override_preset(tmp_path: Path) -> None:
    base = StartProjectPlan(
        name="ovr",
        style="practical",
        docker=False,
        postgres=False,
        redis=False,
        rabbitmq=False,
        pydantic_settings=True,
        preset_label="API mínima",
    )
    merged = coerce_docker_if_infra(
        apply_cli_overrides(
            base,
            StartProjectCliOverrides(postgres=True, docker=False, pydantic_settings=False),
        ),
    )
    assert merged.postgres is True
    assert merged.docker is True
    assert merged.pydantic_settings is False
    root = execute_plan(tmp_path, merged, interactive=False)
    assert checks_passed(run_checks(root))


def test_cli_overrides_from_options_invalid_style() -> None:
    with pytest.raises(ForgeError, match="practical"):
        cli_overrides_from_options(
            style="weird",
            docker=None,
            postgres=None,
            redis=None,
            rabbitmq=None,
            pydantic_settings=None,
        )


def test_wizard_cancel_creates_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(prompts, "is_interactive", lambda: True)
    monkeypatch.setattr(startproject_flow, "interactive_build_plan", lambda *_a, **_k: None)
    outcome = run_start_project(tmp_path, None, None, Console(file=None, stderr=None))
    assert outcome is None
    assert list(tmp_path.iterdir()) == []


def test_confirm_after_summary_creates_nothing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(prompts, "is_interactive", lambda: True)
    monkeypatch.setattr(prompts, "ask_project_name", lambda _n: "noconfirm")
    monkeypatch.setattr(startproject_flow, "_ask_preset_choice", lambda: "minimal_api")
    monkeypatch.setattr(prompts, "confirm_create_project_summary", lambda: False)

    outcome = run_start_project(tmp_path, None, None, Console(file=None, stderr=None))
    assert outcome is None
    assert not (tmp_path / "noconfirm").exists()


def test_blocked_if_target_nonempty_before_wizard(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    busy = tmp_path / "busy"
    busy.mkdir()
    (busy / "f.txt").write_text("!", encoding="utf-8")

    monkeypatch.setattr(prompts, "is_interactive", lambda: True)

    with pytest.raises(ForgeError):
        run_start_project(tmp_path, "busy", None, Console(file=None, stderr=None))


def test_noninteractive_flags_extra_services(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(prompts, "is_interactive", lambda: False)
    ovr = StartProjectCliOverrides(
        postgres=True,
        redis=True,
        pydantic_settings=True,
    )
    outcome = run_start_project(
        tmp_path,
        "srvflags",
        "practical",
        Console(file=None, stderr=None),
        overrides=ovr,
    )
    assert outcome is not None
    man = load_manifest(manifest_path(outcome.root))
    assert man.features.postgres is True
    assert man.features.redis is True
    assert checks_passed(run_checks(outcome.root))
