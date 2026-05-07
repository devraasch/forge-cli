from __future__ import annotations

from rich.console import Console
from rich.tree import Tree

from forge.manifests.models import ForgeManifest
from forge.styles import expected_app_paths


def show_tree(console: Console, manifest: ForgeManifest) -> None:
    root_label = (
        f"[bold]{manifest.project.name}[/] — "
        f"{manifest.project.stack} / [cyan]{manifest.project.style}[/]"
    )
    tree = Tree(root_label)

    apps_node = tree.add(f"[bold]{manifest.conventions.app_root}/[/]")
    if not manifest.apps:
        apps_node.add("(nenhum app ainda — use [bold]forge startapp[/])")
    for slug in manifest.apps:
        branch = apps_node.add(f"[bold]{slug}/[/]")
        for path in sorted(expected_app_paths(manifest.project.style)):
            branch.add(path)
        branch.add("tests/")
    tree.add("app/  [dim]entrada FastAPI[/]")
    tree.add(f"{manifest.conventions.tests_root}/  [dim]integração[/]")
    tree.add("[dim]forge.yaml · pyproject.toml · README • · ·[/]")
    console.print(tree)
