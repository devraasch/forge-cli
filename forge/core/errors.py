from __future__ import annotations

import click


class ForgeError(click.ClickException):
    """Erro de uso ou validação exibido pela CLI sem traceback."""

    exit_code = 1
