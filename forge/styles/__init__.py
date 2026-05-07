from __future__ import annotations

from typing import Literal

StyleName = Literal["practical", "academic"]

# Caminhos relativos ao diretório do app em apps/<name>/
PRACTICAL_FILES = [
    "models.py",
    "schemas.py",
    "routes.py",
    "services.py",
    "repository.py",
]

ACADEMIC_DIRS = [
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


def expected_app_paths(style: StyleName) -> list[str]:
    if style == "practical":
        return list(PRACTICAL_FILES)
    return list(ACADEMIC_DIRS)
