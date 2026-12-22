import importlib.util
import json
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix

ROOT = Path(__file__).resolve().parents[1]
SOLVER = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_rhs_explicit_weld_fea_screen_v1.py"
CONVERGENCE = ROOT / "simulation/results/front_arm_v8_explicit_weld_local_mesh_convergence_v1.json"


def _solver_module(monkeypatch):
    monkeypatch.setenv("V8_FEA_MAX_SIZE_MM", "2.25")
    monkeypatch.setenv("V8_FEA_RHS_WALL_MAX_SIZE_MM", "2.25")
    monkeypatch.setenv("V8_FEA_WELD_MAX_SIZE_MM", "1.5")
    monkeypatch.setenv("V8_FEA_WELD_LEG_MM", "3.0")
    monkeypatch.setenv("V8_FEA_ASSEMBLY_CHUNK_ELEMENTS", "4096")
    spec = importlib.util.spec_from_file_location("front_arm_v8_chunked_assembly_test", SOLVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _reference_assembly(module, mesh):
    conn = mesh["conn"]
    ndof = 3 * len(mesh["node_xyz"])
    rows, cols, values = [], [], []
    axes = np.arange(3, dtype=np.int32)
    for group, (hx, hy, hz) in enumerate(mesh["unique_sizes"]):
        ids = np.flatnonzero(mesh["size_group"] == group)
        edofs = (conn[ids, :, None] * 3 + axes[None, None, :]).reshape(-1, 24)
        ke = module.element_stiffness(float(hx), float(hy), float(hz))
        rows.append(np.repeat(edofs, 24, axis=1).ravel())
        cols.append(np.tile(edofs, (1, 24)).ravel())
        values.append((mesh["element_fractions"][ids, None] * ke.ravel()[None, :]).ravel())
    matrix = coo_matrix(
        (np.concatenate(values), (np.concatenate(rows), np.concatenate(cols))),
        shape=(ndof, ndof),
    ).tocsr()
    matrix.sum_duplicates()
    return matrix


def test_chunked_stiffness_assembly_matches_reference_matrix(monkeypatch):
    module = _solver_module(monkeypatch)
    mesh = module.build_mesh()
    reference = _reference_assembly(module, mesh)
    chunked = module.assemble(mesh)
    difference = chunked - reference
    relative_frobenius_error = np.linalg.norm(difference.data) / np.linalg.norm(reference.data)
    assert chunked.shape == reference.shape
    assert relative_frobenius_error < 1e-12


def test_explicit_weld_mesh_convergence_has_three_levels_and_no_weld_allowable():
    report = json.loads(CONVERGENCE.read_text(encoding="utf-8"))
    levels = report["mesh_levels"]
    assert [row["weld_max_element_edge_mm"] for row in levels] == [1.0, 0.75, 0.5]
    assert all(abs(row["weld_volume_mm3"] - 585.0) < 1e-8 for row in levels)
    assert report["refinement_levels_count"] == 3
    assert len(report["displacement_comparison"]) == 4
    assert len(report["stress_comparison"]) == 36
    assert report["maximum_absolute_stress_change_percent_between_adjacent_levels"] >= report[
        "final_refinement_max_absolute_stress_change_percent"
    ]
    assert report["decision"] == "Mesh sensitivity only; no structural qualification or fabrication release."
