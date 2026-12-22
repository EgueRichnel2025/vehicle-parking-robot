# SPDX-License-Identifier: Apache-2.0
"""Numerical verification of the 3D TR24x5 test-bench space-frame screen."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v1.py"
OUT = ROOT / "simulation/results/tr24x5_bench_space_frame_v1"
REPORT = OUT / "tr24x5_bench_space_frame_v1.json"
SWEEP = OUT / "space_frame_case_sweep_v1.csv"
MESH = OUT / "mesh_refinement_v1.csv"
OFFSET = OUT / "out_of_plane_offset_sensitivity_v1.csv"
model = runpy.run_path(str(SCRIPT))


def approx(value, target, tol=1e-8):
    assert math.isclose(float(value), float(target), rel_tol=tol, abs_tol=tol), (value, target)


def specs():
    cross = {"name": "RHS_80x60x4", "breadth_mm": 80.0, "depth_mm": 60.0, "wall_mm": 4.0}
    column = {"name": "SHS_60x60x4", "breadth_mm": 60.0, "depth_mm": 60.0, "wall_mm": 4.0}
    base = {"name": "SHS_60x60x4", "breadth_mm": 60.0, "depth_mm": 60.0, "wall_mm": 4.0}
    return cross, column, base


def test_rhs_section_properties_are_positive_and_square_shs_is_symmetric():
    p = model["rhs_properties"](60.0, 60.0, 4.0)
    approx(p["area_mm2"], 896.0)
    assert p["I_y_mm4"] > 0 and p["I_z_mm4"] > 0 and p["J_torsion_mm4"] > 0
    approx(p["I_y_mm4"], p["I_z_mm4"])
    assert p["A_midline_mm2"] > 0


def test_bredt_torsion_shear_uses_n_mm_consistently():
    # 1 N.m = 1000 N.mm; tau = T / (2 A_m t).
    approx(model["bredt_torsional_shear_mpa"](1000.0, 2116.0, 4.0), 1000.0 / (2 * 2116 * 4))
    try:
        model["bredt_torsional_shear_mpa"](1000.0, 0.0, 4.0)
    except ValueError:
        pass
    else:
        raise AssertionError("Zero enclosed area must be rejected")


def test_local_3d_frame_stiffness_is_symmetric_with_six_rigid_body_modes():
    k = model["local_frame_stiffness_3d"](896.0, 487000.0, 487000.0, 1.0e6, 940.0)
    assert k.shape == (12, 12)
    assert np.allclose(k, k.T, atol=1e-8, rtol=0.0)
    eigenvalues = np.linalg.eigvalsh(k)
    assert sum(abs(v) < 1e-4 for v in eigenvalues) == 6
    assert min(v for v in eigenvalues if v > 1e-4) > 0


def test_local_axes_are_right_handed_orthonormal_for_horizontal_and_vertical_members():
    for p1, p2 in (
        ((-470, 0, 35), (470, 0, 35)),
        ((470, -270, 35), (470, 270, 35)),
        ((-470, 0, 35), (-470, 0, 1100)),
    ):
        axes, transform, length = model["local_axes_and_transform"](p1, p2)
        assert np.allclose(axes @ axes.T, np.eye(3), atol=1e-12)
        approx(np.linalg.det(axes), 1.0)
        assert np.allclose(transform @ transform.T, np.eye(12), atol=1e-12)
        assert length > 0


def test_space_frame_has_four_floor_support_nodes_and_a_base_grillage():
    nodes, members, supports, load_node = model["build_space_frame"](0.0, 1)
    assert len(supports) == 4
    assert len(nodes) == 9
    assert len(members) == 10
    support_positions = {label: tuple(nodes[index]) for label, index in supports.items()}
    assert support_positions["front_left"] == (-470.0, -270.0, 35.0)
    assert support_positions["front_right"] == (470.0, -270.0, 35.0)
    assert support_positions["rear_right"] == (470.0, 270.0, 35.0)
    assert support_positions["rear_left"] == (-470.0, 270.0, 35.0)
    assert tuple(nodes[load_node]) == (0.0, 0.0, 1100.0)


def test_central_pinned_case_divides_vertical_force_equally_between_four_feet():
    cross, column, base = specs()
    r = model["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base)
    for reaction in r["support_reactions"].values():
        approx(reaction["reaction_force_N"][2], 7063.2 / 4)
        approx(reaction["reaction_force_N"][1], 0.0, 1e-7)
    approx(sum(x["reaction_force_N"][2] for x in r["support_reactions"].values()), 7063.2)


def test_fixed_and_pinned_floor_ideals_are_applied_as_declared():
    cross, column, base = specs()
    fixed = model["solve_space_frame"](7063.2, 0.0, "fixed", cross, column, base)
    pinned = model["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base)
    assert any(
        abs(component) > 1.0
        for r in fixed["support_reactions"].values()
        for component in r["reaction_moment_Nm"]
    )
    assert all(
        np.linalg.norm(r["reaction_moment_Nm"]) < 1e-7
        for r in pinned["support_reactions"].values()
    )


def test_x_eccentricity_reweights_left_and_right_support_columns():
    cross, column, base = specs()
    r = model["solve_space_frame"](7063.2, 120.0, "pinned", cross, column, base)
    left = r["support_reactions"]["front_left"]["reaction_force_N"][2] + r["support_reactions"]["rear_left"]["reaction_force_N"][2]
    right = r["support_reactions"]["front_right"]["reaction_force_N"][2] + r["support_reactions"]["rear_right"]["reaction_force_N"][2]
    assert right > left
    approx(left + right, 7063.2)


def test_y_eccentricity_sensitivity_reweights_front_and_rear_supports():
    cross, column, base = specs()
    plus = model["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base, eccentricity_y_mm=50.0)
    minus = model["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base, eccentricity_y_mm=-50.0)
    front_plus = plus["support_reactions"]["front_left"]["reaction_force_N"][2] + plus["support_reactions"]["front_right"]["reaction_force_N"][2]
    rear_plus = plus["support_reactions"]["rear_left"]["reaction_force_N"][2] + plus["support_reactions"]["rear_right"]["reaction_force_N"][2]
    assert rear_plus > front_plus
    approx(front_plus + rear_plus, 7063.2)
    approx(plus["ram_displacement_xyz_mm"][1], -minus["ram_displacement_xyz_mm"][1])
    approx(plus["ram_displacement_xyz_mm"][2], minus["ram_displacement_xyz_mm"][2])


def test_all_three_global_force_and_moment_components_balance_for_3d_offset_case():
    cross, column, base = specs()
    r = model["solve_space_frame"](7063.2, 120.0, "fixed", cross, column, base, eccentricity_y_mm=50.0)
    assert np.linalg.norm(r["global_force_residual_N"]) < 1e-5
    assert np.linalg.norm(r["global_moment_residual_Nm"]) < 1e-4


def test_reversing_x_eccentricity_mirrors_left_and_right_reactions():
    cross, column, base = specs()
    left = model["solve_space_frame"](7063.2, -120.0, "pinned", cross, column, base)
    right = model["solve_space_frame"](7063.2, 120.0, "pinned", cross, column, base)
    approx(left["support_reactions"]["front_left"]["reaction_force_N"][2], right["support_reactions"]["front_right"]["reaction_force_N"][2])
    approx(left["support_reactions"]["rear_left"]["reaction_force_N"][2], right["support_reactions"]["rear_right"]["reaction_force_N"][2])
    approx(left["ram_displacement_xyz_mm"][2], right["ram_displacement_xyz_mm"][2])


def test_load_multiplier_scales_displacements_and_member_envelope_in_linear_model():
    cross, column, base = specs()
    one = model["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base)
    two = model["solve_space_frame"](2 * 7063.2, 0.0, "pinned", cross, column, base)
    approx(two["ram_displacement_magnitude_mm"], 2 * one["ram_displacement_magnitude_mm"])
    approx(two["maximum_member_von_mises_envelope_MPa"], 2 * one["maximum_member_von_mises_envelope_MPa"])


def test_mesh_segmentation_1_2_4_8_is_invariant_for_prismatic_beam_response():
    cross, column, base = specs()
    results = [
        model["solve_space_frame"](7063.2, 120.0, "pinned", cross, column, base, divisions=n)
        for n in (1, 2, 4, 8)
    ]
    displacements = [r["ram_displacement_magnitude_mm"] for r in results]
    stresses = [r["maximum_member_von_mises_envelope_MPa"] for r in results]
    assert max(displacements) - min(displacements) < 1e-8
    assert max(stresses) - min(stresses) < 1e-6


def test_invalid_force_support_eccentricity_and_mesh_inputs_are_rejected():
    cross, column, base = specs()
    invalid = (
        (0.0, 0.0, "pinned", cross, column, base),
        (-1.0, 0.0, "pinned", cross, column, base),
        (7063.2, 470.0, "pinned", cross, column, base),
        (7063.2, -470.0, "pinned", cross, column, base),
        (7063.2, 0.0, "free", cross, column, base),
    )
    for args in invalid:
        try:
            model["solve_space_frame"](*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Invalid model input accepted: {args}")
    try:
        model["build_space_frame"](0.0, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("Zero mesh divisions must be rejected")


def test_primary_sweep_contains_all_486_declared_candidate_cases():
    with SWEEP.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 3 * 3 * 3 * 2 * 3 * 3
    assert {float(r["eccentricity_x_mm"]) for r in rows} == {-120.0, 0.0, 120.0}
    assert {r["base_condition"] for r in rows} == {"fixed", "pinned"}


def test_out_of_plane_sensitivity_is_separate_and_explicitly_not_a_tolerance():
    with OFFSET.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 2 * 3 * 3
    assert {float(r["out_of_plane_eccentricity_y_sensitivity_mm"]) for r in rows} == {-50.0, 0.0, 50.0}
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    status = report["geometry"]["out_of_plane_offset_sensitivity_status"].lower()
    assert "not measured tolerances" in status


def test_mesh_refinement_report_has_16_cases_and_nonnegative_spreads():
    with MESH.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 2 * 2 * 4
    assert {int(r["divisions_per_base_member"]) for r in rows} == {1, 2, 4, 8}
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["mesh_subdivision_sensitivity"]["case_count"] == 16
    for spread in report["mesh_subdivision_sensitivity"]["spreads"].values():
        assert spread["ram_displacement_peak_to_peak_mm"] < 1e-8
        assert spread["stress_envelope_peak_to_peak_MPa"] < 1e-6


def test_all_primary_cases_pass_global_equilibrium_residual_thresholds():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    q = report["equilibrium_verification"]
    assert q["case_count"] == 486 and q["all_cases_in_global_equilibrium"] is True
    assert q["maximum_absolute_global_force_residual_N"] < 1e-5
    assert q["maximum_absolute_global_moment_residual_Nm"] < 1e-4


def test_report_keeps_material_and_load_multipliers_as_assumptions():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["material_assumptions"]["material_selected"] is False
    assert report["material_assumptions"]["allowable_stress_or_code_factor"] is None
    assert report["load_basis"]["multipliers_are_sensitivity_values_not_code_factors"] is True
    assert report["geometry"]["test_article_support_span_mm"] == 280.0
    assert report["geometry"]["base_plan_span_x_mm"] == 940.0
    assert report["geometry"]["base_plan_span_y_mm"] == 540.0


def test_no_fabrication_loading_or_structural_release_is_issued():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["status"] == "PRELIMINARY_3D_SPACE_FRAME_SCREEN_NO_STRUCTURAL_RELEASE"
    assert report["decision"]["status"] == "DO_NOT_RELEASE_FOR_FABRICATION_OR_LOADING"
    excluded = " ".join(report["not_modelled"]).lower()
    for item in ("welds", "anchor rods", "floor", "fatigue", "solid/shell"):
        assert item in excluded
    assert "no local connection" in report["decision"]["reason"].lower()
