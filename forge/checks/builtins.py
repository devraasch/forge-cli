from __future__ import annotations

import yaml
from pydantic import ValidationError

from forge.checks.base import CheckContext, CheckResult
from forge.manifests.io import format_validation_error
from forge.manifests.models import ForgeManifest
from forge.styles import expected_app_paths


def check_yaml_syntax(ctx: CheckContext) -> CheckResult:
    cid = "yaml_syntax"
    path = ctx.manifest_path
    if not path.is_file():
        return CheckResult(cid, False, f"Arquivo ausente: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        return CheckResult(cid, False, f"YAML inválido: {e}")
    if data is None:
        return CheckResult(cid, False, "forge.yaml vazio ou só com comentários.")
    if not isinstance(data, dict):
        return CheckResult(cid, False, "Topo do forge.yaml precisa ser um mapa (objeto).")
    return CheckResult(cid, True, "YAML legível.")


def check_manifest_schema(ctx: CheckContext) -> CheckResult:
    cid = "manifest_schema"
    try:
        ForgeManifest.model_validate(
            yaml.safe_load(ctx.manifest_path.read_text(encoding="utf-8")),
        )
    except ValidationError as e:
        return CheckResult(cid, False, format_validation_error(e))
    except Exception as e:  # noqa: BLE001 — mensagem amigável
        return CheckResult(cid, False, str(e))
    return CheckResult(cid, True, "Manifest compatível com o schema Forge.")


def check_base_files(ctx: CheckContext) -> CheckResult:
    cid = "base_files"
    expected = [
        ctx.root / "pyproject.toml",
        ctx.root / "app" / "main.py",
        ctx.root / "app" / "__init__.py",
        ctx.root / "tests" / "test_health.py",
    ]
    missing = [str(p.relative_to(ctx.root)) for p in expected if not p.is_file()]
    if missing:
        return CheckResult(
            cid,
            False,
            "Arquivos base ausentes: " + ", ".join(missing),
        )
    return CheckResult(cid, True, "Arquivos base presentes.")


def check_app_layout(ctx: CheckContext) -> CheckResult:
    cid = "app_layout"
    try:
        manifest = ForgeManifest.model_validate(
            yaml.safe_load(ctx.manifest_path.read_text(encoding="utf-8")),
        )
    except Exception as e:  # noqa: BLE001
        return CheckResult(cid, False, f"Não foi possível validar apps: {e}")

    apps_root = ctx.root / manifest.conventions.app_root
    issues: list[str] = []

    for app in manifest.apps:
        base = apps_root / app
        if not base.is_dir():
            issues.append(f"app `{app}` sem diretório em {base.relative_to(ctx.root)}")
            continue
        init_file = base / "__init__.py"
        if not init_file.is_file():
            issues.append(f"falta {init_file.relative_to(ctx.root)}")
        for rel in expected_app_paths(manifest.project.style):
            p = base / rel
            if not p.is_file():
                issues.append(f"falta {p.relative_to(ctx.root)}")
        tests_pkg = base / "tests"
        if not tests_pkg.is_dir():
            issues.append(f"falta diretório {tests_pkg.relative_to(ctx.root)}")
        elif not (tests_pkg / "__init__.py").is_file():
            issues.append(f"falta {tests_pkg.relative_to(ctx.root)}/__init__.py")

    if issues:
        return CheckResult(cid, False, "\n".join(issues))

    return CheckResult(cid, True, "Estrutura dos apps conferida.")
