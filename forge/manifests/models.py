from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class ProjectSection(BaseModel):
    name: str
    stack: Literal["fastapi"] = "fastapi"
    style: Literal["practical", "academic"] = "practical"


class PythonSection(BaseModel):
    version: str = ">=3.12"
    package_manager: Literal["uv"] = "uv"


class FeaturesSection(BaseModel):
    docker: bool = False
    postgres: bool = False
    redis: bool = False
    rabbitmq: bool = False
    pydantic_settings: bool = False
    observability: bool = False
    alembic: bool = False


class ConventionsSection(BaseModel):
    app_root: str = "apps"
    tests_root: str = "tests"
    route_prefix_strategy: Literal["app_name"] = "app_name"


class ForgeManifest(BaseModel):
    project: ProjectSection
    python: PythonSection = Field(default_factory=PythonSection)
    apps: list[str] = Field(default_factory=list)
    features: FeaturesSection = Field(default_factory=FeaturesSection)
    conventions: ConventionsSection = Field(default_factory=ConventionsSection)


def default_manifest(project_name: str, style: Literal["practical", "academic"]) -> ForgeManifest:
    return ForgeManifest(
        project=ProjectSection(name=project_name, style=style),
    )


def manifest_path(root: Path) -> Path:
    return root / "forge.yaml"
