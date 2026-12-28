# SPDX-License-Identifier: Apache-2.0
import json

import pytest

pytest.importorskip("vtk", reason="requires optional VTK visualization profile")
from simulation.experiments.scenes.audit_cad_gltf_asset_inventory_v1 import DEFAULT_ROOT, audit_inventory


def test_all_repository_cad_gltf_exports_are_read_only_vtk_importable():
    result = audit_inventory(DEFAULT_ROOT)
    assert result["asset_count"] >= 22  # Historical baseline; newly added exports are included dynamically.
    assert result["passed_count"] == result["asset_count"]
    assert result["all_assets_imported"]
    assert result["all_sources_unchanged"]
    assert result["failed_count"] == 0
    assert all(item["actor_count"] > 0 for item in result["assets"])
    assert all(item["cell_count_before_merge"] > 0 for item in result["assets"])
