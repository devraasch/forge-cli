from __future__ import annotations

import platform
import sys
from pathlib import Path

import yaml
from pydantic import ValidationError

from forge.manifests.models import ForgeManifest


def python_ok() -> tuple[bool, str]:
    vi = sys.version_info
    if vi.major >= 4:
        return True, f"{sys.version.split()[0]} (ótimo)."
    if vi.major == 3 and vi.minor >= 12:
        return True, f"{sys.version.split()[0]} (compatível)."
    return False, f"{sys.version.split()[0]} — esperado Python 3.12+."


def analyze_project(project_root: Path) -> list[tuple[str, bool, str]]:
    rows: list[tuple[str, bool, str]] = []
    ok_py, py_detail = python_ok()
    rows.append(("Python runtime", ok_py, py_detail))

    root = project_root.resolve()
    ymlp = root / "forge.yaml"
    if not ymlp.is_file():
        rows.append(
            ("forge.yaml", False, f"Não encontrei forge.yaml em {root}."),
        )
        return rows

    rows.append(("forge.yaml", True, str(ymlp)))

    try:
        data = yaml.safe_load(ymlp.read_text(encoding="utf-8"))
        manifest = ForgeManifest.model_validate(data)
    except ValidationError as e:
        first = e.errors()[0] if e.errors() else {}
        msg = first.get("msg", "inválido")
        rows.append(("manifest", False, str(msg)))
        return rows
    except yaml.YAMLError as e:
        rows.append(("manifest YAML", False, str(e)))
        return rows
    except Exception as e:  # noqa: BLE001
        rows.append(("manifest", False, str(e)))
        return rows

    rows.append(("manifest", True, "Pydantic validou forge.yaml sem erros."))

    rows.append(("SO", True, platform.platform()))
    rows.append(("raiz Forge", True, str(root)))

    apps_root = root / manifest.conventions.app_root
    if not apps_root.is_dir():
        rows.append(("diretório apps", False, f"Esperado {apps_root.relative_to(root)}"))
        return rows

    manifest_ok = True
    parts: list[str] = []
    for app_name in manifest.apps:
        p = apps_root / app_name
        if p.is_dir():
            parts.append(f"{app_name} ✓")
        else:
            parts.append(f"{app_name} ausente")
            manifest_ok = False
    rows.append(("apps no disco", manifest_ok, ", ".join(parts) if parts else "lista vazia"))

    return rows
