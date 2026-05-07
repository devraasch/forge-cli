from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

import questionary

from forge.core.errors import ForgeError

Style = Literal["practical", "academic"]


def _interactive() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def is_interactive() -> bool:
    """True quando stdin/stdout são TTY (permite perguntas com Questionary)."""
    return _interactive()


def ask_project_name(value: str | None) -> str:
    if value and value.strip():
        return value.strip()
    if not _interactive():
        raise ForgeError(
            "Em modo não interativo informe o nome: forge startproject <nome> (snake_case).",
        )
    answered = questionary.text("Nome do projeto (snake_case):").ask()
    if not answered or not str(answered).strip():
        raise ForgeError("Nome do projeto é obrigatório.")
    return str(answered).strip()


def ask_app_name(value: str | None) -> str:
    if value and value.strip():
        return value.strip()
    if not _interactive():
        raise ForgeError("Informe o app: forge startapp <nome>")
    answered = questionary.text("Nome do app (snake_case):").ask()
    if not answered or not str(answered).strip():
        raise ForgeError("Nome do app é obrigatório.")
    return str(answered).strip()


def ask_yes_no(message: str, *, default: bool = False) -> bool:
    answered = questionary.confirm(message, default=default).ask()
    return answered is True


def confirm_infra_needs_docker() -> bool:
    """Pergunta obrigatória em TTY (use só no wizard)."""
    answered = questionary.confirm(
        "Serviços de infraestrutura exigem Docker. Habilitar Docker?",
        default=True,
    ).ask()
    return answered is True


def confirm_create_project_summary() -> bool:
    answered = questionary.confirm("Criar o projeto com estas opções?", default=True).ask()
    return answered is True


def confirm_env_value_change(key: str, current: str, proposed: str) -> bool:
    answered = questionary.confirm(
        f"Variável `{key}` já existe (valor atual `{current}`). "
        + f"Trocar para `{proposed}`?",
        default=False,
    ).ask()
    return answered is True


def confirm_overwrite(path: Path) -> bool:
    """Pede confirmação para sobrescrever arquivo existente."""
    answered = questionary.confirm(
        f"O arquivo `{path.name}` já existe. Sobrescrever?",
        default=False,
    ).ask()
    return answered is True


def ask_style(value: str | None) -> Style:
    if value is not None and value not in ("practical", "academic"):
        raise ForgeError('Use apenas --style "practical" ou "academic".')
    if value in ("practical", "academic"):
        return value  # type: ignore[return-value]
    if not _interactive():
        raise ForgeError(
            'Em modo não interativo informe o estilo: --style "practical" ou "academic".',
        )
    answered = questionary.select(
        "Escolha a arquitetura:",
        choices=[
            questionary.Choice("Arquitetura prática", "practical"),
            questionary.Choice("Arquitetura acadêmica", "academic"),
        ],
    ).ask()
    if answered not in ("practical", "academic"):
        raise ForgeError("Estilo inválido.")
    return answered  # type: ignore[return-value]
