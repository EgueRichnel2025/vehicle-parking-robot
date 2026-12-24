#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""3D space-frame screen with explicit rigid-arm offsets at CAD interfaces.

Linear elastic 3D Euler-Bernoulli beam/frame elements (6 DOF per reference
node). Member centrelines are connected to the floor, column-contact and
top-joint reference planes by exact rigid kinematic transforms. This is not
shell/solid FEA, a connection/weld/anchor design, or a load release.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CAD_BUILDER = ROOT / "cad/robot/builders/build_tr24x5_dual_screw_bench_portal_concept_v3.py"
CAD_MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
LOAD_MANIFEST = ROOT / "simulation/results/tr24x5_dual_screw_bench_instrumentation_v1/tr24x5_dual_screw_bench_instrumentation_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_bench_space_frame_v3"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON = OUT_DIR / "tr24x5_bench_space_frame_v3.json"
OUT_CSV = OUT_DIR / "space_frame_case_sweep_v3.csv"
OUT_MESH = OUT_DIR / "mesh_refinement_v3.csv"
OUT_OFFSET = OUT_DIR / "out_of_plane_offset_sensitivity_v3.csv"

E_MPA = 210_000.0
NU = 0.30
G_MPA = E_MPA / (2.0 * (1.0 + NU))
FY_MPA = 355.0  # comparison assumption only; no grade selected

# Centreline coordinates transcribed from the existing concept builder.
PORTAL_X_CENTRES_MM = (-470.0, 470.0)
BASE_Y_RAIL_CENTRES_MM = (-300.0, 300.0)
BASE_Z_CENTRELINE_MM = 35.0
FLOOR_CONTACT_Z_MM = 5.0
BASE_FLOOR_RIGID_OFFSET_MM = (0.0, 0.0, BASE_Z_CENTRELINE_MM - FLOOR_CONTACT_Z_MM)
BASE_X_END_RIGID_OFFSET_MM = 30.0
BASE_Y_END_RIGID_OFFSET_MM = 40.0
CROSSHEAD_END_RIGID_OFFSET_MM = 30.0
COLUMN_BASE_CONTACT_Z_MM = 60.0
BASE_TO_COLUMN_RIGID_OFFSET_MM = (0.0, 0.0, BASE_Z_CENTRELINE_MM - COLUMN_BASE_CONTACT_Z_MM)
CROSSHEAD_Z_CENTRELINE_MM = 1100.0
COLUMN_TOP_PHYSICAL_END_Z_MM = 1140.0
COLUMN_TOP_RIGID_OFFSET_MM = (0.0, 0.0, COLUMN_TOP_PHYSICAL_END_Z_MM - CROSSHEAD_Z_CENTRELINE_MM)
BASE_X_SPAN_MM = PORTAL_X_CENTRES_MM[1] - PORTAL_X_CENTRES_MM[0]
BASE_Y_SPAN_MM = BASE_Y_RAIL_CENTRES_MM[1] - BASE_Y_RAIL_CENTRES_MM[0]
PORTAL_COLUMN_LENGTH_MM = COLUMN_TOP_PHYSICAL_END_Z_MM - COLUMN_BASE_CONTACT_Z_MM
ECCENTRICITIES_X_MM = (-120.0, 0.0, 120.0)
# Exploratory load-line offset sensitivity bounded by the 150 mm concept platen width.
# These values are not a measured tolerance or an approved load position.
ECCENTRICITIES_Y_SENSITIVITY_MM = (-50.0, 0.0, 50.0)
LOAD_MULTIPLIERS = (1.0, 1.5, 2.0)
BASE_CONDITIONS = ("fixed", "pinned")
SWEEP_DIVISIONS = 1
MESH_REFINEMENT_DIVISIONS = (1, 2, 4, 8)

CROSSHEAD_CANDIDATES = [
    {"name": "RHS_80x60x4", "breadth_mm": 80.0, "depth_mm": 60.0, "wall_mm": 4.0},
    {"name": "RHS_80x80x4", "breadth_mm": 80.0, "depth_mm": 80.0, "wall_mm": 4.0},
    {"name": "RHS_100x80x5", "breadth_mm": 100.0, "depth_mm": 80.0, "wall_mm": 5.0},
]
COLUMN_CANDIDATES = [
    {"name": "SHS_60x60x4", "breadth_mm": 60.0, "depth_mm": 60.0, "wall_mm": 4.0},
    {"name": "SHS_80x80x5", "breadth_mm": 80.0, "depth_mm": 80.0, "wall_mm": 5.0},
    {"name": "SHS_100x100x6", "breadth_mm": 100.0, "depth_mm": 100.0, "wall_mm": 6.0},
]
BASE_CANDIDATES = [
    {"name": "RHS_80x50x4", "breadth_mm": 80.0, "depth_mm": 50.0, "wall_mm": 4.0},
    {"name": "RHS_100x50x4", "breadth_mm": 100.0, "depth_mm": 50.0, "wall_mm": 4.0},
    {"name": "RHS_80x60x4", "breadth_mm": 80.0, "depth_mm": 60.0, "wall_mm": 4.0},
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rhs_properties(breadth_mm: float, depth_mm: float, wall_mm: float) -> dict:
    """Thin-wall ideal RHS/SHS section properties with sharp outer corners.

    Local y is the section depth direction and local z is the breadth direction.
    I_y is about local y; I_z is about local z. J is a thin-walled closed-cell
    Bredt approximation; corner radii and local effects are not modelled.
    """
    if min(breadth_mm, depth_mm, wall_mm) <= 0 or 2 * wall_mm >= min(breadth_mm, depth_mm):
        raise ValueError("Invalid RHS/SHS dimensions")
    b_i = breadth_mm - 2.0 * wall_mm
    h_i = depth_mm - 2.0 * wall_mm
    area = breadth_mm * depth_mm - b_i * h_i
    i_y = (depth_mm * breadth_mm**3 - h_i * b_i**3) / 12.0
    i_z = (breadth_mm * depth_mm**3 - b_i * h_i**3) / 12.0
    b_m = breadth_mm - wall_mm
    h_m = depth_mm - wall_mm
    a_m = b_m * h_m
    j_torsion = 2.0 * wall_mm * b_m**2 * h_m**2 / (b_m + h_m)
    return {
        "area_mm2": area,
        "I_y_mm4": i_y,
        "I_z_mm4": i_z,
        "J_torsion_mm4": j_torsion,
        "W_y_mm3": i_y / (breadth_mm / 2.0),
        "W_z_mm3": i_z / (depth_mm / 2.0),
        "A_midline_mm2": a_m,
        "radius_gyration_min_mm": math.sqrt(min(i_y, i_z) / area),
    }


def bredt_torsional_shear_mpa(torque_nmm: float, midline_area_mm2: float, wall_mm: float) -> float:
    """Thin-walled closed-section torsional shear estimate, with torque in N.mm."""
    if midline_area_mm2 <= 0 or wall_mm <= 0:
        raise ValueError("Midline enclosed area and wall thickness must be positive")
    return abs(torque_nmm) / (2.0 * midline_area_mm2 * wall_mm)


def local_frame_stiffness_3d(area: float, iy: float, iz: float, j: float, length: float) -> np.ndarray:
    """12x12 local stiffness for a 3D Euler-Bernoulli frame element."""
    if length <= 0:
        raise ValueError("Element length must be positive")
    k = np.zeros((12, 12), dtype=float)
    ea_l = E_MPA * area / length
    gj_l = G_MPA * j / length
    k[0, 0] = k[6, 6] = ea_l
    k[0, 6] = k[6, 0] = -ea_l
    k[3, 3] = k[9, 9] = gj_l
    k[3, 9] = k[9, 3] = -gj_l

    # Local-y displacement v and local-z bending rotation rz.
    a = 12.0 * E_MPA * iz / length**3
    b = 6.0 * E_MPA * iz / length**2
    c = 4.0 * E_MPA * iz / length
    d = 2.0 * E_MPA * iz / length
    ids = (1, 5, 7, 11)
    block = np.array([
        [a, b, -a, b],
        [b, c, -b, d],
        [-a, -b, a, -b],
        [b, d, -b, c],
    ])
    k[np.ix_(ids, ids)] += block

    # Local-z displacement w and local-y bending rotation ry (opposite sign convention).
    a = 12.0 * E_MPA * iy / length**3
    b = 6.0 * E_MPA * iy / length**2
    c = 4.0 * E_MPA * iy / length
    d = 2.0 * E_MPA * iy / length
    ids = (2, 4, 8, 10)
    block = np.array([
        [a, -b, -a, -b],
        [-b, c, b, d],
        [-a, b, a, b],
        [-b, d, b, c],
    ])
    k[np.ix_(ids, ids)] += block
    return k


def local_axes_and_transform(p1: np.ndarray, p2: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Return right-handed row-axis matrix and 12x12 global-to-local transform."""
    direction = np.asarray(p2, dtype=float) - np.asarray(p1, dtype=float)
    length = float(np.linalg.norm(direction))
    if length <= 1e-12:
        raise ValueError("Zero-length frame member")
    ex = direction / length
    reference = np.array([0.0, 0.0, 1.0])
    if abs(float(np.dot(ex, reference))) > 0.95:
        reference = np.array([0.0, 1.0, 0.0])
    ey = reference - float(np.dot(reference, ex)) * ex
    ey /= np.linalg.norm(ey)
    ez = np.cross(ex, ey)
    ez /= np.linalg.norm(ez)
    rotation = np.vstack((ex, ey, ez))
    if not np.allclose(rotation @ rotation.T, np.eye(3), atol=1e-12):
        raise RuntimeError("Local frame axes are not orthonormal")
    transform = np.zeros((12, 12), dtype=float)
    transform[0:3, 0:3] = rotation
    transform[3:6, 3:6] = rotation
    transform[6:9, 6:9] = rotation
    transform[9:12, 9:12] = rotation
    return rotation, transform, length


def rigid_offset_kinematic_transform(offset_xyz_mm) -> np.ndarray:
    """Map reference-node DOFs to a rigidly offset physical member end."""
    r = np.asarray(offset_xyz_mm, dtype=float)
    if r.shape != (3,) or not np.all(np.isfinite(r)):
        raise ValueError("Rigid offset must be a finite three-component vector")
    rx, ry, rz = r
    skew = np.array([[0.0, -rz, ry], [rz, 0.0, -rx], [-ry, rx, 0.0]])
    transform = np.eye(6, dtype=float)
    # u_physical = u_reference + theta x r
    transform[:3, 3:6] = -skew
    return transform


def block_rigid_offset_transform(start_offset_xyz_mm, end_offset_xyz_mm) -> np.ndarray:
    """12x12 transformation from two reference nodes to physical element ends."""
    result = np.zeros((12, 12), dtype=float)
    result[:6, :6] = rigid_offset_kinematic_transform(start_offset_xyz_mm)
    result[6:, 6:] = rigid_offset_kinematic_transform(end_offset_xyz_mm)
    return result


def build_space_frame(eccentricity_x_mm: float, divisions: int = 1):
    """Build base grille with explicit offsets at contact/support planes."""
    if divisions < 1:
        raise ValueError("divisions must be at least one")
    x_left, x_right = PORTAL_X_CENTRES_MM
    y_front, y_back = BASE_Y_RAIL_CENTRES_MM
    x_load = (x_left + x_right) / 2.0 + eccentricity_x_mm
    if not x_left < x_load < x_right:
        raise ValueError("Ram position must remain between column centre lines")

    nodes: list[tuple[float, float, float]] = []
    node_lookup: dict[tuple[float, float, float], int] = {}

    def node(point) -> int:
        key = tuple(round(float(v), 9) for v in point)
        if key not in node_lookup:
            node_lookup[key] = len(nodes)
            nodes.append(key)
        return node_lookup[key]

    zero = (0.0, 0.0, 0.0)
    floor_offset = BASE_FLOOR_RIGID_OFFSET_MM
    base_column_offset = BASE_TO_COLUMN_RIGID_OFFSET_MM
    column_top_offset = COLUMN_TOP_RIGID_OFFSET_MM
    base_x_left = (-BASE_X_END_RIGID_OFFSET_MM, 0.0, floor_offset[2])
    base_x_right = (BASE_X_END_RIGID_OFFSET_MM, 0.0, floor_offset[2])
    base_y_front = (0.0, -BASE_Y_END_RIGID_OFFSET_MM, floor_offset[2])
    base_y_rear = (0.0, BASE_Y_END_RIGID_OFFSET_MM, floor_offset[2])
    crosshead_left = (-CROSSHEAD_END_RIGID_OFFSET_MM, 0.0, 0.0)
    crosshead_right = (CROSSHEAD_END_RIGID_OFFSET_MM, 0.0, 0.0)

    # Reference nodes sit on contact/support planes; member axes have offsets.
    front_left = node((x_left, y_front, FLOOR_CONTACT_Z_MM))
    front_right = node((x_right, y_front, FLOOR_CONTACT_Z_MM))
    rear_right = node((x_right, y_back, FLOOR_CONTACT_Z_MM))
    rear_left = node((x_left, y_back, FLOOR_CONTACT_Z_MM))
    left_column_base = node((x_left, 0.0, COLUMN_BASE_CONTACT_Z_MM))
    right_column_base = node((x_right, 0.0, COLUMN_BASE_CONTACT_Z_MM))
    left_top = node((x_left, 0.0, CROSSHEAD_Z_CENTRELINE_MM))
    right_top = node((x_right, 0.0, CROSSHEAD_Z_CENTRELINE_MM))
    load_node = node((x_load, 0.0, CROSSHEAD_Z_CENTRELINE_MM))

    raw_members = [
        # Base beams: physical centrelines Z=35, floor reference nodes Z=5.
        (front_left, front_right, "base_x", base_x_left, base_x_right),
        (rear_left, rear_right, "base_x", base_x_left, base_x_right),
        # Transverse base members: Z=35 centreline to Z=60 column-contact node.
        (front_left, left_column_base, "base_y", base_y_front, base_column_offset),
        (left_column_base, rear_left, "base_y", base_column_offset, base_y_rear),
        (front_right, right_column_base, "base_y", base_y_front, base_column_offset),
        (right_column_base, rear_right, "base_y", base_column_offset, base_y_rear),
        # Physical column axis: Z=60 to Z=1140; reference top node Z=1100.
        (left_column_base, left_top, "column", zero, column_top_offset),
        (right_column_base, right_top, "column", zero, column_top_offset),
        # Crosshead centreline and top reference nodes coincide at Z=1100.
        (left_top, load_node, "crosshead", crosshead_left, zero),
        (load_node, right_top, "crosshead", zero, crosshead_right),
    ]
    supports = {
        "front_left": front_left,
        "front_right": front_right,
        "rear_right": rear_right,
        "rear_left": rear_left,
    }

    mesh_members = []
    for start, end, role, start_offset, end_offset in raw_members:
        start_offset = np.asarray(start_offset, dtype=float)
        end_offset = np.asarray(end_offset, dtype=float)
        physical_p1 = np.asarray(nodes[start], dtype=float) + start_offset
        physical_p2 = np.asarray(nodes[end], dtype=float) + end_offset
        chain = [(start, start_offset)]
        for i in range(1, divisions):
            alpha = i / divisions
            physical_point = physical_p1 + alpha * (physical_p2 - physical_p1)
            chain.append((node(physical_point), np.zeros(3, dtype=float)))
        chain.append((end, end_offset))
        for (a, offset_a), (b, offset_b) in zip(chain[:-1], chain[1:]):
            mesh_members.append((
                a, b, role,
                tuple(float(v) for v in offset_a),
                tuple(float(v) for v in offset_b),
            ))
    return np.asarray(nodes, dtype=float), mesh_members, supports, load_node


def uniform_member_load_consistent_vector(q_local_n_per_mm: np.ndarray, length_mm: float) -> np.ndarray:
    """Consistent 12-DOF element load for a constant local xyz line load.

    Nodal force/moment values are work-equivalent to the uniform load on a
    3D Euler-Bernoulli beam. Moments are in N.mm.
    """
    qx, qy, qz = np.asarray(q_local_n_per_mm, dtype=float)
    if length_mm <= 0 or not np.all(np.isfinite([qx, qy, qz, length_mm])):
        raise ValueError("Uniform load and member length must be finite; length must be positive")
    length = float(length_mm)
    vector = np.zeros(12, dtype=float)
    # Local axial load.
    vector[0] = vector[6] = qx * length / 2.0
    # Local-y load with rz bending rotations.
    vector[1] = vector[7] = qy * length / 2.0
    vector[5] = qy * length**2 / 12.0
    vector[11] = -qy * length**2 / 12.0
    # Local-z load with the opposite ry sign convention used by the stiffness.
    vector[2] = vector[8] = qz * length / 2.0
    vector[4] = -qz * length**2 / 12.0
    vector[10] = qz * length**2 / 12.0
    return vector


def solve_space_frame(
    force_n: float,
    eccentricity_x_mm: float,
    base_condition: str,
    crosshead: dict,
    column: dict,
    base: dict,
    divisions: int = 1,
    eccentricity_y_mm: float = 0.0,
    self_weight_density_kg_m3: float | None = None,
) -> dict:
    if not math.isfinite(force_n) or force_n <= 0:
        raise ValueError("Applied force must be positive")
    if self_weight_density_kg_m3 is not None and (
        not math.isfinite(self_weight_density_kg_m3) or self_weight_density_kg_m3 <= 0
    ):
        raise ValueError("Self-weight density must be finite and positive")
    if base_condition not in BASE_CONDITIONS:
        raise ValueError("base_condition must be fixed or pinned")
    nodes, members, supports, load_node = build_space_frame(eccentricity_x_mm, divisions)
    ndof = 6 * len(nodes)
    global_k = np.zeros((ndof, ndof), dtype=float)
    global_f = np.zeros(ndof, dtype=float)
    global_f[6 * load_node + 2] = -force_n
    # Equivalent nodal couple for a vertical force line offset in global Y.
    global_f[6 * load_node + 3] = -force_n * eccentricity_y_mm  # N.mm

    spec_by_role = {
        "base_x": base,
        "base_y": base,
        "column": column,
        "crosshead": crosshead,
    }
    element_meta = []
    self_weight_mass_by_role_kg: dict[str, float] = {}
    self_weight_force_global_n = np.zeros(3, dtype=float)
    self_weight_moment_global_nm = np.zeros(3, dtype=float)
    self_weight_first_moment_kg_mm = np.zeros(3, dtype=float)
    gravity_m_s2 = 9.80665
    for start, end, role, start_offset, end_offset in members:
        spec = spec_by_role[role]
        props = rhs_properties(spec["breadth_mm"], spec["depth_mm"], spec["wall_mm"])
        start_offset = np.asarray(start_offset, dtype=float)
        end_offset = np.asarray(end_offset, dtype=float)
        physical_p1 = nodes[start] + start_offset
        physical_p2 = nodes[end] + end_offset
        axes, local_transform, length = local_axes_and_transform(physical_p1, physical_p2)
        k_local = local_frame_stiffness_3d(
            props["area_mm2"], props["I_y_mm4"], props["I_z_mm4"],
            props["J_torsion_mm4"], length,
        )
        offset_transform = block_rigid_offset_transform(start_offset, end_offset)
        total_transform = local_transform @ offset_transform
        k_global_e = total_transform.T @ k_local @ total_transform
        dofs = np.array(
            [6 * start + i for i in range(6)] + [6 * end + i for i in range(6)],
            dtype=int,
        )
        global_k[np.ix_(dofs, dofs)] += k_global_e
        local_equivalent_load = np.zeros(12, dtype=float)
        if self_weight_density_kg_m3 is not None:
            linear_mass_kg_m = props["area_mm2"] * 1e-6 * self_weight_density_kg_m3
            member_mass_kg = linear_mass_kg_m * length / 1000.0
            weight_n_per_mm = linear_mass_kg_m * gravity_m_s2 / 1000.0
            gravity_global_n_per_mm = np.array([0.0, 0.0, -weight_n_per_mm])
            gravity_local_n_per_mm = axes @ gravity_global_n_per_mm
            local_equivalent_load = uniform_member_load_consistent_vector(
                gravity_local_n_per_mm, length
            )
            global_f[dofs] += total_transform.T @ local_equivalent_load
            self_weight_mass_by_role_kg[role] = self_weight_mass_by_role_kg.get(role, 0.0) + member_mass_kg
            member_weight_global_n = np.array([0.0, 0.0, -member_mass_kg * gravity_m_s2])
            member_centroid_mm = (physical_p1 + physical_p2) / 2.0
            member_centroid_m = member_centroid_mm / 1000.0
            self_weight_first_moment_kg_mm += member_centroid_mm * member_mass_kg
            self_weight_force_global_n += member_weight_global_n
            self_weight_moment_global_nm += np.cross(member_centroid_m, member_weight_global_n)
        element_meta.append({
            "start": start, "end": end, "role": role,
            "spec": spec, "props": props, "axes": axes,
            "transform": local_transform,
            "offset_transform": offset_transform,
            "total_transform": total_transform,
            "start_offset_mm": start_offset,
            "end_offset_mm": end_offset,
            "physical_p1_mm": physical_p1,
            "physical_p2_mm": physical_p2,
            "k_local": k_local, "dofs": dofs,
            "local_equivalent_load": local_equivalent_load,
            "length_mm": length,
        })

    restrained = []
    for support_node in supports.values():
        restrained.extend(6 * support_node + i for i in range(3))
        if base_condition == "fixed":
            restrained.extend(6 * support_node + i for i in range(3, 6))
    restrained = sorted(set(restrained))
    free = np.array([i for i in range(ndof) if i not in set(restrained)], dtype=int)
    displacement = np.zeros(ndof, dtype=float)
    try:
        displacement[free] = np.linalg.solve(
            global_k[np.ix_(free, free)], global_f[free]
        )
    except np.linalg.LinAlgError as exc:
        raise RuntimeError(
            f"Space-frame stiffness singular for base={base_condition}, "
            f"ecc={eccentricity_x_mm}, mesh={divisions}"
        ) from exc

    reactions = global_k @ displacement - global_f
    support_result = {}
    force_sum = np.zeros(3, dtype=float)
    moment_sum = np.zeros(3, dtype=float)
    for label, node_id in supports.items():
        values = reactions[6 * node_id:6 * node_id + 6]
        xyz_m = nodes[node_id] / 1000.0
        force = values[:3]
        moment_nm = values[3:] / 1000.0
        support_result[label] = {
            "position_mm": [float(v) for v in nodes[node_id]],
            "reaction_force_N": [float(v) for v in force],
            "reaction_moment_Nm": [float(v) for v in moment_nm],
        }
        force_sum += force
        moment_sum += np.cross(xyz_m, force) + moment_nm

    load_position_m = nodes[load_node] / 1000.0
    load_force = np.array([0.0, 0.0, -force_n])
    moment_sum += np.cross(load_position_m, load_force)
    moment_sum += np.array([-force_n * eccentricity_y_mm / 1000.0, 0.0, 0.0])
    force_sum += load_force + self_weight_force_global_n
    moment_sum += self_weight_moment_global_nm

    # Preserve each element-end action in global axes for downstream
    # connection-demand extraction. Forces are N; moments are converted N.mm -> N.m.
    element_end_actions = []
    # Aggregate member actions and section stress envelopes by physical role.
    by_role: dict[str, dict] = {}
    for item in element_meta:
        d_global = displacement[item["dofs"]]
        d_local = item["total_transform"] @ d_global
        q = item["k_local"] @ d_local - item["local_equivalent_load"]
        q_global_physical = item["transform"].T @ q
        q_global_reference = item["offset_transform"].T @ q_global_physical
        element_end_actions.append({
            "role": item["role"],
            "start_node_xyz_mm": [float(v) for v in nodes[item["start"]]],
            "end_node_xyz_mm": [float(v) for v in nodes[item["end"]]],
            "start_element_end_xyz_mm": [float(v) for v in item["physical_p1_mm"]],
            "end_element_end_xyz_mm": [float(v) for v in item["physical_p2_mm"]],
            "start_rigid_offset_mm": [float(v) for v in item["start_offset_mm"]],
            "end_rigid_offset_mm": [float(v) for v in item["end_offset_mm"]],
            "start_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm": [
                float(v) for v in np.concatenate((q_global_reference[:3], q_global_reference[3:6] / 1000.0))
            ],
            "end_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm": [
                float(v) for v in np.concatenate((q_global_reference[6:9], q_global_reference[9:12] / 1000.0))
            ],
            "start_physical_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm": [
                float(v) for v in np.concatenate((q_global_physical[:3], q_global_physical[3:6] / 1000.0))
            ],
            "end_physical_action_global_Fx_Fy_Fz_N_Mx_My_Mz_Nm": [
                float(v) for v in np.concatenate((q_global_physical[6:9], q_global_physical[9:12] / 1000.0))
            ],
            "local_end_action_N_Nmm": [float(v) for v in q],
        })
        n_max = max(abs(float(q[0])), abs(float(q[6])))
        vy_max = max(abs(float(q[1])), abs(float(q[7])))
        vz_max = max(abs(float(q[2])), abs(float(q[8])))
        torsion_max = max(abs(float(q[3])), abs(float(q[9])))
        my_max = max(abs(float(q[4])), abs(float(q[10])))
        mz_max = max(abs(float(q[5])), abs(float(q[11])))
        props = item["props"]
        spec = item["spec"]
        sigma_axial = n_max / props["area_mm2"]
        sigma_my = my_max / props["W_y_mm3"]
        sigma_mz = mz_max / props["W_z_mm3"]
        sigma_envelope = sigma_axial + sigma_my + sigma_mz
        tau_torsion = bredt_torsional_shear_mpa(
            torsion_max, props["A_midline_mm2"], spec["wall_mm"]
        )
        von_mises_envelope = math.sqrt(sigma_envelope**2 + 3.0 * tau_torsion**2)
        row = by_role.setdefault(item["role"], {
            "candidate": spec["name"],
            "member_count": 0,
            "total_member_length_mm": 0.0,
            "max_axial_force_N": 0.0,
            "max_shear_local_y_N": 0.0,
            "max_shear_local_z_N": 0.0,
            "max_torsion_Nm": 0.0,
            "max_bending_moment_local_y_Nm": 0.0,
            "max_bending_moment_local_z_Nm": 0.0,
            "max_axial_stress_MPa": 0.0,
            "max_bending_stress_y_MPa": 0.0,
            "max_bending_stress_z_MPa": 0.0,
            "max_absolute_normal_stress_envelope_MPa": 0.0,
            "max_torsional_shear_envelope_MPa": 0.0,
            "max_von_mises_envelope_MPa": 0.0,
        })
        row["member_count"] += 1
        row["total_member_length_mm"] += item["length_mm"]
        row["max_axial_force_N"] = max(row["max_axial_force_N"], n_max)
        row["max_shear_local_y_N"] = max(row["max_shear_local_y_N"], vy_max)
        row["max_shear_local_z_N"] = max(row["max_shear_local_z_N"], vz_max)
        row["max_torsion_Nm"] = max(row["max_torsion_Nm"], torsion_max / 1000.0)
        row["max_bending_moment_local_y_Nm"] = max(row["max_bending_moment_local_y_Nm"], my_max / 1000.0)
        row["max_bending_moment_local_z_Nm"] = max(row["max_bending_moment_local_z_Nm"], mz_max / 1000.0)
        row["max_axial_stress_MPa"] = max(row["max_axial_stress_MPa"], sigma_axial)
        row["max_bending_stress_y_MPa"] = max(row["max_bending_stress_y_MPa"], sigma_my)
        row["max_bending_stress_z_MPa"] = max(row["max_bending_stress_z_MPa"], sigma_mz)
        row["max_absolute_normal_stress_envelope_MPa"] = max(row["max_absolute_normal_stress_envelope_MPa"], sigma_envelope)
        row["max_torsional_shear_envelope_MPa"] = max(row["max_torsional_shear_envelope_MPa"], tau_torsion)
        row["max_von_mises_envelope_MPa"] = max(row["max_von_mises_envelope_MPa"], von_mises_envelope)

    translations = displacement.reshape((-1, 6))[:, :3]
    top_nodes = [
        i for i, xyz in enumerate(nodes)
        if math.isclose(float(xyz[2]), CROSSHEAD_Z_CENTRELINE_MM, abs_tol=1e-8)
    ]
    top_magnitudes = np.linalg.norm(translations[top_nodes], axis=1)
    load_translation = translations[load_node]
    max_member_von_mises = max(
        (v["max_von_mises_envelope_MPa"] for v in by_role.values()),
        default=0.0,
    )
    return {
        "base_condition": base_condition,
        "force_N": force_n,
        "eccentricity_x_mm": eccentricity_x_mm,
        "eccentricity_y_sensitivity_mm": eccentricity_y_mm,
        "self_weight_density_kg_m3": self_weight_density_kg_m3,
        "self_weight_mass_by_role_kg": self_weight_mass_by_role_kg,
        "self_weight_total_mass_kg": sum(self_weight_mass_by_role_kg.values()),
        "self_weight_centre_of_mass_xyz_mm": (
            [float(v) for v in self_weight_first_moment_kg_mm / sum(self_weight_mass_by_role_kg.values())]
            if self_weight_mass_by_role_kg else None
        ),
        "self_weight_resultant_force_global_N": [float(v) for v in self_weight_force_global_n],
        "self_weight_resultant_moment_global_Nm_about_origin": [float(v) for v in self_weight_moment_global_nm],
        "self_weight_load_applied": self_weight_density_kg_m3 is not None,
        "mesh_divisions_per_base_member": divisions,
        "crosshead_candidate": crosshead["name"],
        "column_candidate": column["name"],
        "base_candidate": base["name"],
        "support_reactions": support_result,
        "element_end_actions_global": element_end_actions,
        "global_force_residual_N": [float(v) for v in force_sum],
        "global_moment_residual_Nm": [float(v) for v in moment_sum],
        "ram_displacement_xyz_mm": [float(v) for v in load_translation],
        "ram_displacement_magnitude_mm": float(np.linalg.norm(load_translation)),
        "maximum_top_translation_magnitude_mm": float(np.max(top_magnitudes)),
        "member_action_envelopes": by_role,
        "maximum_member_von_mises_envelope_MPa": max_member_von_mises,
        "maximum_member_envelope_over_assumed_yield": max_member_von_mises / FY_MPA,
        "mesh_node_count": len(nodes),
        "mesh_element_count": len(element_meta),
        "model_status": "LINEAR_3D_SPACE_FRAME_BEAM_ELEMENT_SCREEN_WITH_EXACT_RIGID_OFFSETS",
    }


def main() -> dict:
    cad = json.loads(CAD_MANIFEST.read_text(encoding="utf-8"))
    load = json.loads(LOAD_MANIFEST.read_text(encoding="utf-8"))["model_envelope"]
    force_n = float(load["maximum_external_payload_force_N"])
    if cad["geometry"]["support_span_mm"] != 280.0:
        raise RuntimeError("Unexpected specimen support span in CAD manifest")
    if cad["geometry"]["eccentricity_range_mm"] != [-120.0, 120.0]:
        raise RuntimeError("Unexpected ram eccentricity envelope in CAD manifest")
    if not math.isclose(PORTAL_X_CENTRES_MM[1] - PORTAL_X_CENTRES_MM[0], 940.0):
        raise RuntimeError("Portal span does not match the concept builder centre lines")

    cases = []
    for cross in CROSSHEAD_CANDIDATES:
        for col in COLUMN_CANDIDATES:
            for base in BASE_CANDIDATES:
                for support in BASE_CONDITIONS:
                    for ecc in ECCENTRICITIES_X_MM:
                        for factor in LOAD_MULTIPLIERS:
                            cases.append(solve_space_frame(
                                force_n * factor, ecc, support, cross, col, base,
                                divisions=SWEEP_DIVISIONS,
                            ))

    force_residuals = np.asarray([r["global_force_residual_N"] for r in cases])
    moment_residuals = np.asarray([r["global_moment_residual_Nm"] for r in cases])
    max_force_error = float(np.max(np.abs(force_residuals)))
    max_moment_error = float(np.max(np.abs(moment_residuals)))
    if max_force_error > 1e-5 or max_moment_error > 1e-4:
        raise RuntimeError(
            f"3D space-frame equilibrium failed: F={max_force_error}, M={max_moment_error}"
        )

    rows = []
    for r in cases:
        row = {
            "crosshead_candidate": r["crosshead_candidate"],
            "column_candidate": r["column_candidate"],
            "base_candidate": r["base_candidate"],
            "base_condition": r["base_condition"],
            "eccentricity_x_mm": r["eccentricity_x_mm"],
            "load_multiplier_sensitivity": r["force_N"] / force_n,
            "force_N": r["force_N"],
            "ram_ux_mm": r["ram_displacement_xyz_mm"][0],
            "ram_uy_mm": r["ram_displacement_xyz_mm"][1],
            "ram_uz_mm": r["ram_displacement_xyz_mm"][2],
            "ram_displacement_magnitude_mm": r["ram_displacement_magnitude_mm"],
            "maximum_top_translation_magnitude_mm": r["maximum_top_translation_magnitude_mm"],
            "maximum_member_von_mises_envelope_MPa": r["maximum_member_von_mises_envelope_MPa"],
            "maximum_member_envelope_over_assumed_yield": r["maximum_member_envelope_over_assumed_yield"],
            "mesh_node_count": r["mesh_node_count"],
            "mesh_element_count": r["mesh_element_count"],
            "global_force_residual_N": max(abs(v) for v in r["global_force_residual_N"]),
            "global_moment_residual_Nm": max(abs(v) for v in r["global_moment_residual_Nm"]),
            "model_status": r["model_status"],
        }
        for support_name, reaction in r["support_reactions"].items():
            tag = support_name.upper()
            for axis, value in zip(("Fx_N", "Fy_N", "Fz_N"), reaction["reaction_force_N"]):
                row[f"{tag}_{axis}"] = value
            for axis, value in zip(("Mx_Nm", "My_Nm", "Mz_Nm"), reaction["reaction_moment_Nm"]):
                row[f"{tag}_{axis}"] = value
        rows.append(row)

    with OUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    service = [r for r in cases if math.isclose(r["force_N"], force_n)]
    max_stress = max(service, key=lambda r: r["maximum_member_von_mises_envelope_MPa"])
    max_displacement = max(service, key=lambda r: r["ram_displacement_magnitude_mm"])
    max_top_translation = max(service, key=lambda r: r["maximum_top_translation_magnitude_mm"])
    max_base_reaction = max(
        service,
        key=lambda r: max(
            np.linalg.norm(v["reaction_force_N"])
            for v in r["support_reactions"].values()
        ),
    )

    # Reference sections for out-of-plane load-line and subdivision sensitivity.
    ref_cross = CROSSHEAD_CANDIDATES[0]
    ref_col = COLUMN_CANDIDATES[0]
    ref_base = BASE_CANDIDATES[1]

    # +/-50 mm is exploratory only, within the concept platen half-width;
    # it is not a measured tolerance or approved force-line offset.
    offset_rows = []
    for support in BASE_CONDITIONS:
        for ex in ECCENTRICITIES_X_MM:
            for ey in ECCENTRICITIES_Y_SENSITIVITY_MM:
                r = solve_space_frame(
                    force_n, ex, support, ref_cross, ref_col, ref_base,
                    divisions=SWEEP_DIVISIONS, eccentricity_y_mm=ey,
                )
                row = {
                    "base_condition": support,
                    "eccentricity_x_mm": ex,
                    "out_of_plane_eccentricity_y_sensitivity_mm": ey,
                    "force_N": force_n,
                    "ram_displacement_x_mm": r["ram_displacement_xyz_mm"][0],
                    "ram_displacement_y_mm": r["ram_displacement_xyz_mm"][1],
                    "ram_displacement_z_mm": r["ram_displacement_xyz_mm"][2],
                    "maximum_member_von_mises_envelope_MPa": r["maximum_member_von_mises_envelope_MPa"],
                    "global_force_residual_N": max(abs(v) for v in r["global_force_residual_N"]),
                    "global_moment_residual_Nm": max(abs(v) for v in r["global_moment_residual_Nm"]),
                }
                for name, reaction in r["support_reactions"].items():
                    row[f"{name}_Fz_N"] = reaction["reaction_force_N"][2]
                offset_rows.append(row)
    with OUT_OFFSET.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(offset_rows[0]))
        writer.writeheader()
        writer.writerows(offset_rows)

    # Member-subdivision convergence: one reference section set, central and
    # eccentric ram positions, both base ideals, and divisions 1/2/4/8.
    mesh_rows = []
    for support in BASE_CONDITIONS:
        for ecc in (0.0, 120.0):
            for ndiv in MESH_REFINEMENT_DIVISIONS:
                r = solve_space_frame(force_n, ecc, support, ref_cross, ref_col, ref_base, ndiv)
                mesh_rows.append({
                    "base_condition": support,
                    "eccentricity_x_mm": ecc,
                    "divisions_per_base_member": ndiv,
                    "node_count": r["mesh_node_count"],
                    "element_count": r["mesh_element_count"],
                    "ram_displacement_magnitude_mm": r["ram_displacement_magnitude_mm"],
                    "maximum_top_translation_magnitude_mm": r["maximum_top_translation_magnitude_mm"],
                    "maximum_member_von_mises_envelope_MPa": r["maximum_member_von_mises_envelope_MPa"],
                    "global_force_residual_N": max(abs(v) for v in r["global_force_residual_N"]),
                    "global_moment_residual_Nm": max(abs(v) for v in r["global_moment_residual_Nm"]),
                })
    with OUT_MESH.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(mesh_rows[0]))
        writer.writeheader()
        writer.writerows(mesh_rows)

    mesh_spreads = {}
    for support in BASE_CONDITIONS:
        for ecc in (0.0, 120.0):
            subset = [r for r in mesh_rows if r["base_condition"] == support and r["eccentricity_x_mm"] == ecc]
            values = [r["ram_displacement_magnitude_mm"] for r in subset]
            stresses = [r["maximum_member_von_mises_envelope_MPa"] for r in subset]
            mesh_spreads[f"{support}_ecc_{ecc:+.0f}"] = {
                "ram_displacement_peak_to_peak_mm": max(values) - min(values),
                "stress_envelope_peak_to_peak_MPa": max(stresses) - min(stresses),
                "subdivision_levels": list(MESH_REFINEMENT_DIVISIONS),
                "interpretation": "beam-element segmentation convergence only; no local solid stress convergence",
            }

    report = {
        "study": "tr24x5_bench_space_frame_v3",
        "status": "PRELIMINARY_3D_SPACE_FRAME_SCREEN_WITH_RIGID_OFFSETS_NO_STRUCTURAL_RELEASE",
        "scope": "Linear elastic 3D space-frame finite-element model with Euler-Bernoulli beam elements, exact rigid-arm kinematic offsets at column/base contacts, upper column ends and floor supports. Not shell/solid FEA or connection design.",
        "input_basis": {
            "cad_manifest": str(CAD_MANIFEST.relative_to(ROOT)),
            "cad_manifest_sha256": sha256(CAD_MANIFEST),
            "cad_builder": str(CAD_BUILDER.relative_to(ROOT)),
            "cad_builder_sha256": sha256(CAD_BUILDER),
            "load_envelope": str(LOAD_MANIFEST.relative_to(ROOT)),
            "load_envelope_sha256": sha256(LOAD_MANIFEST),
        },
        "geometry": {
            "portal_column_centres_x_mm": list(PORTAL_X_CENTRES_MM),
            "base_rail_centres_y_mm": list(BASE_Y_RAIL_CENTRES_MM),
            "base_member_physical_centreline_z_mm": BASE_Z_CENTRELINE_MM,
            "floor_contact_plane_z_mm": FLOOR_CONTACT_Z_MM,
            "floor_support_reference_node_z_mm": FLOOR_CONTACT_Z_MM,
            "base_member_to_floor_rigid_offset_mm": list(BASE_FLOOR_RIGID_OFFSET_MM),
            "base_x_member_end_offsets_from_support_nodes_mm": [
                [-BASE_X_END_RIGID_OFFSET_MM, 0.0, BASE_FLOOR_RIGID_OFFSET_MM[2]],
                [BASE_X_END_RIGID_OFFSET_MM, 0.0, BASE_FLOOR_RIGID_OFFSET_MM[2]],
            ],
            "base_y_member_end_offsets_from_support_nodes_mm": [
                [0.0, -BASE_Y_END_RIGID_OFFSET_MM, BASE_FLOOR_RIGID_OFFSET_MM[2]],
                [0.0, BASE_Y_END_RIGID_OFFSET_MM, BASE_FLOOR_RIGID_OFFSET_MM[2]],
            ],
            "column_base_physical_contact_plane_z_mm": COLUMN_BASE_CONTACT_Z_MM,
            "column_base_reference_node_z_mm": COLUMN_BASE_CONTACT_Z_MM,
            "base_member_to_column_base_rigid_offset_mm": list(BASE_TO_COLUMN_RIGID_OFFSET_MM),
            "crosshead_centreline_z_mm": CROSSHEAD_Z_CENTRELINE_MM,
            "column_top_physical_end_z_mm": COLUMN_TOP_PHYSICAL_END_Z_MM,
            "column_top_reference_node_z_mm": CROSSHEAD_Z_CENTRELINE_MM,
            "column_top_rigid_offset_mm": list(COLUMN_TOP_RIGID_OFFSET_MM),
            "crosshead_end_rigid_offsets_mm": [
                [-CROSSHEAD_END_RIGID_OFFSET_MM, 0.0, 0.0],
                [CROSSHEAD_END_RIGID_OFFSET_MM, 0.0, 0.0],
            ],
            "portal_column_physical_length_mm": PORTAL_COLUMN_LENGTH_MM,
            "portal_axis_span_x_mm": BASE_X_SPAN_MM,
            "portal_axis_span_y_mm": BASE_Y_SPAN_MM,
            "base_member_physical_span_x_mm": BASE_X_SPAN_MM + 2.0 * BASE_X_END_RIGID_OFFSET_MM,
            "base_member_physical_span_y_mm": BASE_Y_SPAN_MM + 2.0 * BASE_Y_END_RIGID_OFFSET_MM,
            "base_member_section_envelope_mm": [80.0, 50.0],
            "base_geometry_source": "V3 CAD: 80x50 mm visual envelope; 680 mm physical transverse span",
            "crosshead_physical_span_x_mm": BASE_X_SPAN_MM + 2.0 * CROSSHEAD_END_RIGID_OFFSET_MM,
            "four_floor_support_points": ["front_left", "front_right", "rear_right", "rear_left"],
            "anchor_visual_markers": "markers at y=+/-275 mm are not modelled as anchors; they remain obstructed by base member envelope and are not a drilled pattern",
            "test_article_support_span_mm": cad["geometry"]["support_span_mm"],
            "ram_eccentricity_x_cases_mm": list(ECCENTRICITIES_X_MM),
            "out_of_plane_ram_eccentricity_in_main_sweep_mm": 0.0,
            "out_of_plane_offset_sensitivity_mm": list(ECCENTRICITIES_Y_SENSITIVITY_MM),
            "out_of_plane_offset_sensitivity_status": "illustrative only; +/-50 mm lie within the concept platen half-width but are not measured tolerances or approved load positions",
        },
        "load_basis": {
            "payload_force_N": force_n,
            "source_project_case_kg": 720.0,
            "load_multipliers": list(LOAD_MULTIPLIERS),
            "multipliers_are_sensitivity_values_not_code_factors": True,
            "fixture_tare_and_self_weight": "not included; actual mass distribution and tare have not been established",
            "dynamic_impact_or_stall_load": "not included",
        },
        "material_assumptions": {
            "elastic_modulus_MPa": E_MPA,
            "poisson_ratio": NU,
            "shear_modulus_MPa": G_MPA,
            "assumed_yield_strength_MPa": FY_MPA,
            "material_selected": False,
            "allowable_stress_or_code_factor": None,
        },
        "section_candidates": {
            "crosshead": CROSSHEAD_CANDIDATES,
            "columns": COLUMN_CANDIDATES,
            "base_grillage": BASE_CANDIDATES,
            "all_profiles_are_ideal_sharp_corner_hollow_rectangles": True,
        },
        "solver": {
            "element": "3D Euler-Bernoulli frame beam element",
            "degrees_of_freedom_per_node": ["Ux", "Uy", "Uz", "Rx", "Ry", "Rz"],
            "stiffness_terms": ["EA axial", "GJ torsion", "EIz bending", "EIy bending"],
            "joints": "perfectly rigid reference-node compatibility with exact rigid-arm kinematic transforms at CAD/FEM end offsets",
            "rigid_offset_method": "physical end translations equal reference-node translations plus rotation cross offset; offsets are transformed in element stiffness and end-action equilibrium",
            "base_boundary_conditions": list(BASE_CONDITIONS),
            "self_weight": False,
            "shear_deformation": False,
            "geometric_nonlinearity_and_second_order": False,
            "local_plate_or_shell_behavior": False,
            "weld_bolt_anchor_contact_or_joint_spring": False,
            "stress": "member-end axial + biaxial bending normal-stress envelope and Bredt thin-wall torsional shear envelope; not local peak stress",
        },
        "equilibrium_verification": {
            "case_count": len(cases),
            "maximum_absolute_global_force_residual_N": max_force_error,
            "maximum_absolute_global_moment_residual_Nm": max_moment_error,
            "all_cases_in_global_equilibrium": True,
        },
        "out_of_plane_load_line_sensitivity": {
            "case_count": len(offset_rows),
            "results_csv": str(OUT_OFFSET.relative_to(ROOT)),
            "interpretation": "equivalent nodal torsional couple for a vertical load line shifted in global Y; no physical bracket/seat model",
        },
        "mesh_subdivision_sensitivity": {
            "case_count": len(mesh_rows),
            "results_csv": str(OUT_MESH.relative_to(ROOT)),
            "spreads": mesh_spreads,
            "interpretation": "The exact prismatic beam response should be invariant to subdivision. This checks implementation/segmentation only and does not establish shell/solid mesh convergence.",
        },
        "service_envelope_findings": {
            "maximum_member_stress_envelope_case": max_stress,
            "maximum_ram_displacement_case": max_displacement,
            "maximum_top_translation_case": max_top_translation,
            "maximum_corner_support_reaction_case": max_base_reaction,
        },
        "results_csv": str(OUT_CSV.relative_to(ROOT)),
        "not_modelled": [
            "local beam-to-column joint plates, end plates, gussets, stiffeners and their welds/bolts",
            "base plates, anchor rods, grout, concrete/floor strength, pull-out and breakout",
            "solid/shell stress concentrations, local plate bending and local/distortional buckling",
            "section corner radii, manufacturing tolerances, residual stress and initial imperfections",
            "physical out-of-plane ram/bracket, actuator seat and contact details; only an equivalent nodal-couple sensitivity is included",
            "load-cell pedestals, spherical seats, lower fixture and contact load transfer details",
            "vehicle/fixture tare distribution, self-weight, dynamic impact, actuator jam/stall and end-stop energy",
            "fatigue, fracture, plasticity, stability design code load combinations and machinery safety",
        ],
        "decision": {
            "status": "DO_NOT_RELEASE_FOR_FABRICATION_OR_LOADING",
            "reason": "The beam model includes explicit rigid-arm kinematic offsets at the identified CAD/FEM interfaces, but connection arms remain perfectly rigid and no local plate, weld, anchor, floor or solid stress assessment is performed.",
            "next_gate": "Define actual joint plates/gussets/welds/bolts, base plates and anchor layout, then build and independently verify local 3D shell/solid models with contact, bolt/weld load paths and mesh convergence; separately verify floor/anchor capacity.",
        },
    }
    OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "cases": len(cases),
        "nodes_elements_per_sweep_case": [cases[0]["mesh_node_count"], cases[0]["mesh_element_count"]],
        "global_equilibrium": report["equilibrium_verification"],
        "service_critical": {
            "crosshead": max_stress["crosshead_candidate"],
            "column": max_stress["column_candidate"],
            "base": max_stress["base_candidate"],
            "base_condition": max_stress["base_condition"],
            "eccentricity_x_mm": max_stress["eccentricity_x_mm"],
            "member_von_mises_envelope_MPa": max_stress["maximum_member_von_mises_envelope_MPa"],
        },
        "maximum_ram_displacement_mm": max_displacement["ram_displacement_magnitude_mm"],
        "maximum_top_translation_mm": max_top_translation["maximum_top_translation_magnitude_mm"],
        "mesh_refinement_cases": len(mesh_rows),
        "mesh_spreads": mesh_spreads,
        "outputs": [str(OUT_JSON), str(OUT_CSV), str(OUT_MESH), str(OUT_OFFSET)],
    }, indent=2))
    return report


if __name__ == "__main__":
    main()
