from __future__ import annotations

from pathlib import Path

from forge.manifests.models import manifest_path


def find_project_root(start: Path | None = None) -> Path | None:
    cur = (start or Path.cwd()).resolve()
    root = Path(cur.anchor)
    while True:
        if manifest_path(cur).is_file():
            return cur
        if cur == root:
            break
        cur = cur.parent
    return None
