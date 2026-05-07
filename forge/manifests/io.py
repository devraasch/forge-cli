from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from forge.manifests.models import ForgeManifest


def load_manifest(path: Path) -> ForgeManifest:
    raw = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        msg = "forge.yaml deve ser um objeto YAML no topo."
        raise ValueError(msg)
    return ForgeManifest.model_validate(data)


def dump_manifest(manifest: ForgeManifest) -> str:
    data = manifest.model_dump(mode="python")
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, default_flow_style=False)


def save_manifest(path: Path, manifest: ForgeManifest) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_manifest(manifest), encoding="utf-8")


def format_validation_error(err: ValidationError) -> str:
    lines: list[str] = []
    for e in err.errors():
        loc = ".".join(str(x) for x in e["loc"])
        lines.append(f"  • {loc}: {e['msg']}")
    return "Manifest inválido:\n" + "\n".join(lines)
