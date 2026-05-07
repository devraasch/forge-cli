from __future__ import annotations

import re
from pathlib import Path
from typing import Literal

from forge.core.errors import ForgeError
from forge.manifests.io import load_manifest, save_manifest
from forge.manifests.models import FeaturesSection, ForgeManifest, default_manifest, manifest_path
from forge.rendering import render

Style = Literal["practical", "academic"]


def _validate_project_name(name: str) -> str:
    if not re.match(r"^[a-z][a-z0-9_]*$", name):
        msg = (
            "Nome do projeto inválido: use só letras minúsculas, números e underscore, "
            "começando com letra."
        )
        raise ForgeError(msg)
    return name


def _validate_app_slug(slug: str) -> str:
    if not re.match(r"^[a-z][a-z0-9_]*$", slug):
        msg = (
            "Nome do app inválido: use só letras minúsculas, números e underscore, "
            "começando com letra."
        )
        raise ForgeError(msg)
    return slug


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def _render_main_py(manifest: ForgeManifest) -> str:
    return render(
        "startproject/app/main.py.j2",
        {
            "project_name": manifest.project.name,
            "manifest": manifest,
            "style": manifest.project.style,
            "apps": manifest.apps,
        },
    )


def validate_new_project_target(parent: Path, name: str) -> Path:
    """Valida snake_case e se a pasta já interfere com um scaffold Forge."""
    _validate_project_name(name)
    target = (parent / name).resolve()
    if target.exists():
        if manifest_path(target).is_file():
            raise ForgeError(f"Já existe um projeto Forge em {target}")
        if any(target.iterdir()):
            raise ForgeError(f"Diretório não vazio: {target}")
    return target


def startproject(
    parent: Path,
    name: str,
    style: Style,
    *,
    bootstrap_features: FeaturesSection | None = None,
) -> Path:
    validate_new_project_target(parent, name)
    name_clean = _validate_project_name(name)
    target = (parent / name_clean).resolve()

    if not target.exists():
        target.mkdir(parents=True)

    manifest = default_manifest(name_clean, style)
    if bootstrap_features is not None:
        merged_feats = manifest.features.model_copy(update=bootstrap_features.model_dump())
        manifest = manifest.model_copy(update={"features": merged_feats})
    save_manifest(manifest_path(target), manifest)

    ctx = {"project_name": name_clean, "style": style, "manifest": manifest}

    files: list[tuple[str, Path]] = [
        ("startproject/pyproject.toml.j2", target / "pyproject.toml"),
        ("startproject/gitignore.j2", target / ".gitignore"),
        ("startproject/env.example.j2", target / ".env.example"),
        ("startproject/readme.md.j2", target / "README.md"),
        ("startproject/app/__init__.py.j2", target / "app" / "__init__.py"),
        ("startproject/tests/conftest.py.j2", target / "tests" / "conftest.py"),
        ("startproject/tests/test_health.py.j2", target / "tests" / "test_health.py"),
    ]

    for tpl, dest in files:
        _write_text(dest, render(tpl, ctx))

    _write_text(target / "app" / "main.py", _render_main_py(manifest))

    if manifest.features.pydantic_settings:
        _write_text(
            target / "app" / "settings.py",
            render("startproject/settings.py.j2", ctx),
        )

    apps_dir = target / manifest.conventions.app_root
    apps_dir.mkdir(parents=True, exist_ok=True)
    _write_text(apps_dir / "__init__.py", "")

    return target


def _write_practical_app(app_dir: Path, app_slug: str) -> None:
    templates_map = {
        "models.py": "layers/practical/models.py.j2",
        "schemas.py": "layers/practical/schemas.py.j2",
        "routes.py": "layers/practical/routes.py.j2",
        "services.py": "layers/practical/services.py.j2",
        "repository.py": "layers/practical/repository.py.j2",
    }
    for rel, tpl in templates_map.items():
        _write_text(app_dir / rel, render(tpl, {}))
    tests = app_dir / "tests"
    tests.mkdir(parents=True, exist_ok=True)
    _write_text(tests / "__init__.py", "")
    _write_text(
        tests / "test_router_import.py",
        render("layers/practical/tests_test_router_import.py.j2", {"app_slug": app_slug}),
    )


def _write_academic_app(app_dir: Path, app_slug: str) -> None:
    empty_dirs = [
        "domain/__init__.py",
        "domain/entities/__init__.py",
        "domain/value_objects/__init__.py",
        "domain/events/__init__.py",
        "domain/repositories/__init__.py",
        "application/__init__.py",
        "application/use_cases/__init__.py",
        "application/dtos/__init__.py",
        "application/ports/__init__.py",
        "infrastructure/__init__.py",
        "infrastructure/persistence/__init__.py",
        "infrastructure/services/__init__.py",
        "presentation/__init__.py",
        "presentation/http/__init__.py",
    ]
    for rel in empty_dirs:
        _write_text(app_dir / rel, "")

    _write_text(
        app_dir / "presentation" / "http" / "routes.py",
        render("layers/academic/presentation_http_routes.py.j2", {}),
    )
    tests = app_dir / "tests"
    tests.mkdir(parents=True, exist_ok=True)
    _write_text(tests / "__init__.py", "")
    _write_text(
        tests / "test_router_import.py",
        render("layers/academic/tests_test_router_import.py.j2", {"app_slug": app_slug}),
    )


def startapp(project_root: Path, app_slug: str) -> Path:
    app_slug = _validate_app_slug(app_slug)
    mpath = manifest_path(project_root)
    if not mpath.is_file():
        raise ForgeError("forge.yaml não encontrado no projeto.")

    manifest = load_manifest(mpath)
    root_name = manifest.conventions.app_root
    app_dir = (project_root / root_name / app_slug).resolve()

    if app_slug in manifest.apps:
        raise ForgeError(f'O app "{app_slug}" já está listado em forge.yaml.')

    if app_dir.exists():
        raise ForgeError(f'O diretório do app já existe: {app_dir}')

    style = manifest.project.style
    if style == "practical":
        _write_practical_app(app_dir, app_slug)
    else:
        _write_academic_app(app_dir, app_slug)

    _write_text(app_dir / "__init__.py", "")

    manifest.apps.append(app_slug)
    save_manifest(mpath, manifest)
    _write_text(project_root / "app" / "main.py", _render_main_py(manifest))
    return app_dir
