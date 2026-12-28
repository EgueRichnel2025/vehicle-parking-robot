#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read-only VTK import inventory for all glTF exports under cad/exports."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from simulation.experiments.scenes.audit_cad_gltf_mujoco_bridge_v1 import import_gltf_scene

DEFAULT_ROOT = ROOT / "cad/exports"
DEFAULT_OUTPUT = ROOT / "simulation/results/cad_gltf_asset_inventory_v1"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def audit_inventory(source_root: Path = DEFAULT_ROOT) -> dict[str, Any]:
    paths = sorted(p for p in source_root.rglob("*") if p.is_file() and p.suffix.lower() in {".gltf", ".glb"})
    assets = []
    for path in paths:
        before = sha256(path)
        try:
            _, scene = import_gltf_scene(path)
            after = sha256(path)
            assets.append({
                "path": path.resolve().relative_to(ROOT).as_posix(),
                "sha256_before": before,
                "sha256_after": after,
                **scene,
                "import_status": "PASS" if before == after else "SOURCE_CHANGED",
                "source_unchanged": before == after,
            })
        except Exception as exc:  # record individual import failures without hiding other assets
            assets.append({
                "path": path.resolve().relative_to(ROOT).as_posix(),
                "sha256_before": before,
                "sha256_after": sha256(path),
                "import_status": "FAIL",
                "source_unchanged": before == sha256(path),
                "error_type": type(exc).__name__,
                "error": str(exc),
            })
    passed = sum(a["import_status"] == "PASS" for a in assets)
    return {
        "schema_version": 1,
        "status": "READ_ONLY_VTK_GLTF_IMPORT_INVENTORY_NOT_MUJOCO_OR_MECHANICAL_VALIDATION",
        "source_root": source_root.resolve().relative_to(ROOT).as_posix(),
        "asset_count": len(assets),
        "passed_count": passed,
        "failed_count": len(assets) - passed,
        "all_sources_unchanged": all(a["source_unchanged"] for a in assets),
        "all_assets_imported": len(assets) > 0 and passed == len(assets),
        "assets": assets,
        "limitations": [
            "Inventory checks VTK scene import and non-empty triangle actors only; it does not compile every asset in MuJoCo.",
            "glTF units, semantic axes, materials, textures, hierarchy fidelity and mechanical dimensions are not certified.",
            "A successful parser import is not collision, dynamics, fit, manufacturing or physical validation.",
        ],
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-root", type=Path, default=DEFAULT_ROOT)
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    a = p.parse_args()
    result = audit_inventory(a.source_root)
    a.output_dir.mkdir(parents=True, exist_ok=True)
    out = a.output_dir / "cad_gltf_asset_inventory_v1.json"
    out.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("asset_count", "passed_count", "failed_count", "all_sources_unchanged", "all_assets_imported")}, indent=2))
    if not result["all_assets_imported"] or not result["all_sources_unchanged"]:
        raise SystemExit(2)

if __name__ == "__main__": main()
