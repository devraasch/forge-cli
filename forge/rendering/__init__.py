from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape


def templates_root() -> Path:
    """Diretório de templates dentro do pacote instalado."""
    return Path(__file__).resolve().parent.parent / "templates"


def get_jinja_env() -> Environment:
    root = templates_root()
    return Environment(
        loader=FileSystemLoader(str(root)),
        autoescape=select_autoescape(),
        trim_blocks=True,
        lstrip_blocks=True,
    )


def render(name: str, context: dict) -> str:
    env = get_jinja_env()
    return env.get_template(name).render(**context)
