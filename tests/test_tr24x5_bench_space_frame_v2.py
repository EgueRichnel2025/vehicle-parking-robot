# SPDX-License-Identifier: Apache-2.0
"""Verification of the TR24x5 3D space-frame model with rigid-arm offsets."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import runpy

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_bench_space_frame_v2.py"
OUT = ROOT / "simulation/results/tr24x5_bench_space_frame_v2"
REPORT = OUT / "tr24x5_bench_space_frame_v2.json"
SWEEP = OUT / "space_frame_case_sweep_v2.csv"
MESH = OUT / "mesh_refinement_v2.csv"
OFFSET = OUT / "out_of_plane_offset_sensitivity_v2.csv"
model = runpy.run_path(str(SCRIPT))


def approx(value, target, tol=1e-8):
    assert math.isclose(float(value), float(target), rel_tol=tol, abs_tol=tol), (value, target)


def specs():
    return (
        model["CROSSHEAD_CANDIDATES"][0],
        model["COLUMN_CANDIDATES"][0],
        model["BASE_CANDIDATES"][1],
    )


def vector6(force_moment):
    return np.asarray(force_moment[:3] + [v * 1000.0 for v in force_moment[3:]], dtype=float)


def global_ref_action_from_physical(physical_action, offset):
    b = model["rigid_offset_kinematic_transform"](offset)
    physical = vector6(physical_action)
    reference = b.T @ physical
    return np.concatenate((reference[:3], reference[3:] / 1000.0))


def test_rigid_offset_kinematics_maps_reference_rotation_to_theta_cross_r():
    r = np.array([0.0, 0.0, 30.0])
    theta = np.array([0.1, 0.2, -0.3])
    dofs = np.concatenate((np.zeros(3), theta))
    physical = model["rigid_offset_kinematic_transform"](r) @ dofs
    assert np.allclose(physical[:3], np.cross(theta, r), atol=1e-12, rtol=0.0)
    assert np.allclose(physical[3:], theta, atol=1e-12, rtol=0.0)


def test_rigid_offset_transform_rejects_invalid_vectors():
    for value in ((0.0, 1.0), (0.0, 1.0, float("nan")), (1.0, 2.0, 3.0, 4.0)):
        try:
            model["rigid_offset_kinematic_transform"](value)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Invalid rigid offset accepted: {value}")


def test_rigid_offset_transform_is_invertible_and_has_unit_determinant():
    for r in ((0.0, 0.0, 30.0), (0.0, 0.0, -25.0), (-30.0, 0.0, 0.0)):
        b = model["rigid_offset_kinematic_transform"](r)
        assert np.allclose(np.linalg.det(b), 1.0, atol=1e-12, rtol=0.0)
        assert np.allclose(np.linalg.inv(b) @ b, np.eye(6), atol=1e-12, rtol=0.0)


def test_block_transform_keeps_start_and_end_offsets_separate():
    b = model["block_rigid_offset_transform"]((-30, 0, 30), (30, 0, 30))
    assert b.shape == (12, 12)
    assert np.allclose(b[:6, 6:], 0.0)
    assert np.allclose(b[6:, :6], 0.0)
    assert np.allclose(b[:6, :6], model["rigid_offset_kinematic_transform"]((-30, 0, 30)))
    assert np.allclose(b[6:, 6:], model["rigid_offset_kinematic_transform"]((30, 0, 30)))


def test_reference_support_nodes_are_at_the_actual_floor_contact_plane():
    nodes, members, supports, load_node = model["build_space_frame"](0.0, 1)
    assert len(supports) == 4
    for point in supports.values():
        approx(nodes[point][2], 5.0)
    assert {tuple(nodes[index]) for index in supports.values()} == {
        (-470.0, -300.0, 5.0),
        (470.0, -300.0, 5.0),
        (470.0, 300.0, 5.0),
        (-470.0, 300.0, 5.0),
    }


def test_member_physical_centrelines_match_cad_member_envelopes():
    nodes, members, supports, load_node = model["build_space_frame"](0.0, 1)
    physical = []
    for start, end, role, start_offset, end_offset in members:
        p1 = nodes[start] + np.asarray(start_offset)
        p2 = nodes[end] + np.asarray(end_offset)
        physical.append((role, tuple(np.round(p1, 6)), tuple(np.round(p2, 6))))
    base_x = [row for row in physical if row[0] == "base_x"]
    assert set(base_x) == {
        ("base_x", (-500.0, -300.0, 35.0), (500.0, -300.0, 35.0)),
        ("base_x", (-500.0, 300.0, 35.0), (500.0, 300.0, 35.0)),
    }
    base_y = [row for row in physical if row[0] == "base_y"]
    assert set(base_y) == {
        ("base_y", (-470.0, -325.0, 35.0), (-470.0, 0.0, 35.0)),
        ("base_y", (-470.0, 0.0, 35.0), (-470.0, 325.0, 35.0)),
        ("base_y", (470.0, -325.0, 35.0), (470.0, 0.0, 35.0)),
        ("base_y", (470.0, 0.0, 35.0), (470.0, 325.0, 35.0)),
    }


def test_physical_column_and_crosshead_lengths_include_the_cad_end_offsets():
    nodes, members, supports, load_node = model["build_space_frame"](0.0, 1)
    columns = []
    crossheads = []
    for start, end, role, start_offset, end_offset in members:
        p1 = nodes[start] + np.asarray(start_offset)
        p2 = nodes[end] + np.asarray(end_offset)
        if role == "column":
            columns.append((tuple(p1), tuple(p2)))
        if role == "crosshead":
            crossheads.append((tuple(p1), tuple(p2)))
    assert set(columns) == {
        ((-470.0, 0.0, 60.0), (-470.0, 0.0, 1140.0)),
        ((470.0, 0.0, 60.0), (470.0, 0.0, 1140.0)),
    }
    assert set(crossheads) == {
        ((-500.0, 0.0, 1100.0), (0.0, 0.0, 1100.0)),
        ((0.0, 0.0, 1100.0), (500.0, 0.0, 1100.0)),
    }


def test_reference_nodes_distinguish_floor_column_contact_and_top_joint_planes():
    nodes, members, supports, load_node = model["build_space_frame"](0.0, 1)
    assert set(tuple(v) for v in nodes) >= {
        (-470.0, 0.0, 60.0),
        (470.0, 0.0, 60.0),
        (-470.0, 0.0, 1100.0),
        (470.0, 0.0, 1100.0),
        (0.0, 0.0, 1100.0),
    }
    assert tuple(nodes[load_node]) == (0.0, 0.0, 1100.0)


def test_mesh_subdivision_preserves_physical_endpoint_offsets():
    one = model["build_space_frame"](0.0, 1)
    many = model["build_space_frame"](0.0, 8)
    assert len(one[1]) == 10
    assert len(many[1]) == 80
    for result in (one, many):
        nodes, members, supports, load_node = result
        physical_points = []
        for start, end, role, start_offset, end_offset in members:
            physical_points.extend((
                tuple(np.round(nodes[start] + np.asarray(start_offset), 6)),
                tuple(np.round(nodes[end] + np.asarray(end_offset), 6)),
            ))
        assert (-500.0, -300.0, 35.0) in physical_points
        assert (500.0, 300.0, 35.0) in physical_points
        assert (-470.0, 0.0, 1140.0) in physical_points
        assert (500.0, 0.0, 1100.0) in physical_points


def test_central_pinned_case_shares_vertical_reaction_across_four_floor_points():
    cross, column, base = specs()
    result = model["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base)
    for reaction in result["support_reactions"].values():
        approx(reaction["position_mm"][2], 5.0)
        approx(reaction["reaction_force_N"][2], 7063.2 / 4.0)
        approx(np.linalg.norm(reaction["reaction_moment_Nm"]), 0.0, 1e-7)
    approx(sum(r["reaction_force_N"][2] for r in result["support_reactions"].values()), 7063.2)


def test_fixed_support_case_has_reaction_moments_at_floor_reference_points():
    cross, column, base = specs()
    result = model["solve_space_frame"](7063.2, 0.0, "fixed", cross, column, base)
    assert any(
        np.linalg.norm(reaction["reaction_moment_Nm"]) > 1.0
        for reaction in result["support_reactions"].values()
    )
    assert all(r["position_mm"][2] == 5.0 for r in result["support_reactions"].values())


def test_physical_and_reference_end_actions_satisfy_rigid_arm_wrench_transform():
    cross, column, base = specs()
    result = model["solve_space_frame"](7063.2, 120.0, "fixed", cross, column, base)
    for element in result["element_end_actions_global"]:
        for end in ("start", "end"):
            offset = element[f"{end}_rigid_offset_mm"]
            physical = element[f"{end}_physical_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"]
            reference = element[f"{end}_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"]
            assert np.allclose(
                global_ref_action_from_physical(physical, offset),
                np.asarray(reference),
                atol=1e-7,
                rtol=1e-10,
            )


def test_end_actions_balance_at_lower_and_upper_internal_reference_nodes():
    cross, column, base = specs()
    result = model["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base)
    for point in (
        (-470.0, 0.0, 60.0),
        (470.0, 0.0, 60.0),
        (-470.0, 0.0, 1100.0),
        (470.0, 0.0, 1100.0),
    ):
        total = np.zeros(6)
        count = 0
        for element in result["element_end_actions_global"]:
            if tuple(element["start_node_xyz_mm"]) == point:
                total += vector6(element["start_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"])
                count += 1
            if tuple(element["end_node_xyz_mm"]) == point:
                total += vector6(element["end_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"])
                count += 1
        assert count in (2, 3)
        assert np.linalg.norm(total) < 1e-7


def test_member_actions_at_floor_nodes_match_all_support_reactions():
    cross, column, base = specs()
    result = model["solve_space_frame"](7063.2, 0.0, "fixed", cross, column, base)
    for reaction in result["support_reactions"].values():
        node = tuple(reaction["position_mm"])
        total = np.zeros(6)
        for element in result["element_end_actions_global"]:
            if tuple(element["start_node_xyz_mm"]) == node:
                total += vector6(element["start_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"])
            if tuple(element["end_node_xyz_mm"]) == node:
                total += vector6(element["end_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm"])
        expected = vector6(reaction["reaction_force_N"] + reaction["reaction_moment_Nm"])
        assert np.allclose(total, expected, atol=1e-7, rtol=0.0)


def test_x_and_y_eccentricities_rebalance_floor_reactions_without_losing_vertical_equilibrium():
    cross, column, base = specs()
    x_pos = model["solve_space_frame"](7063.2, 120.0, "pinned", cross, column, base)
    x_neg = model["solve_space_frame"](7063.2, -120.0, "pinned", cross, column, base)
    left_pos = x_pos["support_reactions"]["front_left"]["reaction_force_N"][2] + x_pos["support_reactions"]["rear_left"]["reaction_force_N"][2]
    right_pos = x_pos["support_reactions"]["front_right"]["reaction_force_N"][2] + x_pos["support_reactions"]["rear_right"]["reaction_force_N"][2]
    assert right_pos > left_pos
    left_neg = x_neg["support_reactions"]["front_left"]["reaction_force_N"][2] + x_neg["support_reactions"]["rear_left"]["reaction_force_N"][2]
    right_neg = x_neg["support_reactions"]["front_right"]["reaction_force_N"][2] + x_neg["support_reactions"]["rear_right"]["reaction_force_N"][2]
    approx(left_pos, right_neg)
    approx(right_pos, left_neg)
    y_pos = model["solve_space_frame"](7063.2, 0.0, "pinned", cross, column, base, eccentricity_y_mm=50.0)
    front = y_pos["support_reactions"]["front_left"]["reaction_force_N"][2] + y_pos["support_reactions"]["front_right"]["reaction_force_N"][2]
    rear = y_pos["support_reactions"]["rear_left"]["reaction_force_N"][2] + y_pos["support_reactions"]["rear_right"]["reaction_force_N"][2]
    assert rear > front
    approx(front + rear, 7063.2)


def test_global_equilibrium_residuals_remain_small_with_rigid_offsets_and_eccentricity():
    cross, column, base = specs()
    result = model["solve_space_frame"](7063.2, 120.0, "fixed", cross, column, base, eccentricity_y_mm=-50.0)
    assert np.linalg.norm(result["global_force_residual_N"]) < 1e-5
    assert np.linalg.norm(result["global_moment_residual_Nm"]) < 1e-4


def test_mesh_subdivision_response_is_invariant_with_offset_endpoints():
    cross, column, base = specs()
    results = [
        model["solve_space_frame"](7063.2, 120.0, "pinned", cross, column, base, divisions=n)
        for n in (1, 2, 4, 8)
    ]
    disp = [x["ram_displacement_magnitude_mm"] for x in results]
    stress = [x["maximum_member_von_mises_envelope_MPa"] for x in results]
    assert max(disp) - min(disp) < 1e-8
    assert max(stress) - min(stress) < 1e-6


def test_invalid_load_eccentricity_support_and_divisions_are_rejected():
    cross, column, base = specs()
    invalid = (
        (0.0, 0.0, "pinned", cross, column, base),
        (-1.0, 0.0, "pinned", cross, column, base),
        (7063.2, 470.0, "pinned", cross, column, base),
        (7063.2, -470.0, "pinned", cross, column, base),
        (7063.2, 0.0, "unknown", cross, column, base),
    )
    for args in invalid:
        try:
            model["solve_space_frame"](*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Invalid solver input accepted: {args}")
    try:
        model["build_space_frame"](0.0, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("Zero mesh divisions must be rejected")


def test_v2_report_declares_all_five_rigid_offset_families_and_physical_dimensions():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["study"] == "tr24x5_bench_space_frame_v2"
    assert report["status"] == "PRELIMINARY_3D_SPACE_FRAME_SCREEN_WITH_RIGID_OFFSETS_NO_STRUCTURAL_RELEASE"
    geometry = report["geometry"]
    assert geometry["floor_contact_plane_z_mm"] == 5.0
    assert geometry["base_member_physical_centreline_z_mm"] == 35.0
    assert geometry["column_base_physical_contact_plane_z_mm"] == 60.0
    assert geometry["column_top_physical_end_z_mm"] == 1140.0
    assert geometry["base_member_to_floor_rigid_offset_mm"] == [0.0, 0.0, 30.0]
    assert geometry["base_member_to_column_base_rigid_offset_mm"] == [0.0, 0.0, -25.0]
    assert geometry["column_top_rigid_offset_mm"] == [0.0, 0.0, 40.0]
    assert geometry["base_member_physical_span_x_mm"] == 1000.0
    assert geometry["base_member_physical_span_y_mm"] == 650.0
    assert geometry["crosshead_physical_span_x_mm"] == 1000.0


def test_v2_sweep_and_sensitivities_have_expected_case_counts():
    with SWEEP.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    with MESH.open(encoding="utf-8", newline="") as stream:
        mesh_rows = list(csv.DictReader(stream))
    with OFFSET.open(encoding="utf-8", newline="") as stream:
        offset_rows = list(csv.DictReader(stream))
    assert len(rows) == 486
    assert len(mesh_rows) == 16
    assert len(offset_rows) == 18
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    eq = report["equilibrium_verification"]
    assert eq["case_count"] == 486
    assert eq["all_cases_in_global_equilibrium"] is True
    assert eq["maximum_absolute_global_force_residual_N"] < 1e-5
    assert eq["maximum_absolute_global_moment_residual_Nm"] < 1e-4


def test_no_connection_or_floor_capacity_release_is_claimed():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["decision"]["status"] == "DO_NOT_RELEASE_FOR_FABRICATION_OR_LOADING"
    excluded = " ".join(report["not_modelled"]).lower()
    for term in ("weld", "anchor", "concrete", "fatigue", "solid/shell"):
        assert term in excluded
    assert report["material_assumptions"]["material_selected"] is False
