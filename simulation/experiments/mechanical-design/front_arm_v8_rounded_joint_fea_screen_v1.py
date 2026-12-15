#!/usr/bin/env python3
"""Exploratory explicit-weld FEM screen on a rounded V8 RHS/saddle scenario.

The historical structured hexahedral solver is reused with a voxelized rounded
cross-section. Parent-body boundaries are represented by center-classified
Cartesian cells; triangular weld cut cells retain exact cross-section area
fractions and a longitudinal run-out scale. This is intentionally a screening
approximation, not a conforming curved-boundary FEM or a qualified joint model.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SCRIPT_DIR = Path(__file__).resolve().parent
LEGACY_SOLVER = SCRIPT_DIR / "front_arm_v8_rhs_explicit_weld_fea_screen_v1.py"
GEOMETRY_MODULE = SCRIPT_DIR / "front_arm_v8_rounded_joint_geometry_v1.py"
OUTPUT_TAG = os.environ.get("V8_ROUNDED_FEA_OUTPUT_TAG", "r4p5")
DEFAULT_JSON = ROOT / f"simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_{OUTPUT_TAG}.json"
DEFAULT_CSV = ROOT / f"simulation/results/front_arm_v8_rounded_joint_fea_screen_v1_{OUTPUT_TAG}.csv"

RADIUS_MM = float(os.environ.get("V8_ROUNDED_FEA_RADIUS_MM", "4.5"))
INTERFACE_GAP_MM = float(os.environ.get("V8_ROUNDED_FEA_INTERFACE_GAP_MM", "0.0"))
RUNOUT_MM = float(os.environ.get("V8_ROUNDED_FEA_RUNOUT_MM", "3.0"))
RUN_PREFLIGHT_ONLY = os.environ.get("V8_ROUNDED_FEA_PREFLIGHT_ONLY", "0") == "1"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fe = _load_module("front_arm_v8_legacy_explicit_weld_solver", LEGACY_SOLVER)
geom = _load_module("front_arm_v8_rounded_joint_geometry", GEOMETRY_MODULE)
variant = geom.build_variant(outer_radius_mm=RADIUS_MM,
                             interface_gap_mm=INTERFACE_GAP_MM,
                             termination_runout_mm=RUNOUT_MM)

W = variant["parameters"]["rhs_outer_width_mm"]
H = variant["parameters"]["rhs_outer_height_mm"]
T = variant["parameters"]["rhs_wall_mm"]
R = variant["parameters"]["rhs_outer_corner_radius_mm"]
X0 = variant["parameters"]["saddle_x_start_mm"]
X1 = variant["parameters"]["saddle_x_end_mm"]
Z0 = variant["parameters"]["lower_toe_z_mm"]
ZT = variant["weld_layout"]["straight_sidewall_tangent_z_mm"]
LEG = variant["parameters"]["weld_leg_mm_assumed_not_selected"]
RUNOUT = variant["parameters"]["weld_termination_runout_mm_scenario"]
INNER_R = variant["parameters"]["rhs_inner_corner_radius_proxy_mm"]
INNER_W = W - 2 * T
INNER_H = H - 2 * T


def _inside_rounded_rect(y: float, z: float, width: float, height: float, radius: float) -> bool:
    ay, az = abs(y), abs(z)
    if ay > width / 2 or az > height / 2:
        return False
    if radius <= 0:
        return True
    qy = max(0.0, ay - (width / 2 - radius))
    qz = max(0.0, az - (height / 2 - radius))
    return qy * qy + qz * qz <= radius * radius + 1e-10


def _inside_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    y, z = point
    inside = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        yi, zi = polygon[i]
        yj, zj = polygon[j]
        if ((zi > z) != (zj > z)):
            crossing_y = (yj - yi) * (z - zi) / (zj - zi) + yi
            if y < crossing_y:
                inside = not inside
        j = i
    return inside


def _runout_scale(distance_mm: float, length_mm: float, runout_mm: float) -> float:
    if runout_mm <= 0:
        return 1.0
    edge_distance = min(max(0.0, distance_mm), max(0.0, length_mm - distance_mm))
    if edge_distance >= runout_mm:
        return 1.0
    u = max(0.0, edge_distance / runout_mm)
    return math.sqrt(max(0.0, 1.0 - (1.0 - u) ** 2))


def _build_breaks() -> tuple[list[float], list[float], list[float]]:
    x_breaks = [-40.0, 0.0, X0, 16.0, 18.0, 20.0, X1, X1 + 3.0, 60.0]
    tangent_y = W / 2 - R
    tangent_z = H / 2 - R
    y_breaks = sorted(set([-50.0, -41.0, -W / 2, -tangent_y, 0.0, tangent_y, W / 2, 41.0, 50.0]))
    z_breaks = sorted(set([-H / 2, -H / 2 + R, -INNER_H / 2, 0.0,
                           Z0 - LEG, Z0, ZT, H / 2, 42.5, 44.5, 46.5,
                           H / 2 + 12.0]))
    return x_breaks, y_breaks, z_breaks


fe.X_BREAKS, fe.Y_BREAKS, fe.Z_BREAKS = _build_breaks()
fe.PATCH_Z = (42.5, 46.5)
fe.PATCH_Y = W / 2 + 12.0
fe.WELD_LEG = LEG
fe.WELD_THROAT = LEG / math.sqrt(2.0)
fe.BASE_NAME = f"front_arm_v8_rounded_joint_fea_screen_v1_{OUTPUT_TAG}"
fe.OUT = ROOT / f"simulation/results/{fe.BASE_NAME}.json"
fe.CSV = ROOT / f"simulation/results/{fe.BASE_NAME}.csv"

# Cartesian intervals are refined around tube walls, the weld legs, and the
# historical load patch. Curved profile boundaries are stair-stepped at the
# cell-centroid classification scale and volume-checked in the report.
_WALL_INTERVALS = {
    (round(-W / 2, 8), round(-W / 2 + T, 8)),
    (round(W / 2 - T, 8), round(W / 2, 8)),
    (round(-H / 2, 8), round(-H / 2 + T, 8)),
    (round(H / 2 - T, 8), round(H / 2, 8)),
}
_WELD_INTERVALS = {
    (round(Z0 - LEG, 8), round(Z0, 8)),
    (round(Z0, 8), round(ZT, 8)),
    (round(-W / 2 - LEG, 8), round(-W / 2, 8)),
    (round(W / 2, 8), round(W / 2 + LEG, 8)),
    (0.0, round(X0, 8)),
    (round(X0, 8), 16.0), (16.0, 18.0), (18.0, 20.0), (20.0, round(X1, 8)),
    (round(X1, 8), round(X1 + 3.0, 8)),
    (-50.0, -41.0), (41.0, 50.0),
}


def make_axis_rounded(breaks, max_size):
    out = []
    for a, b in zip(breaks[:-1], breaks[1:]):
        key = (round(float(a), 8), round(float(b), 8))
        interval_size = max_size
        if key in _WALL_INTERVALS:
            interval_size = min(interval_size, fe.RHS_WALL_MAX_SIZE)
        if key in _WELD_INTERVALS:
            interval_size = min(interval_size, fe.WELD_MAX_SIZE)
        n = max(1, int(math.ceil((b - a) / interval_size)))
        seg = fe.np.linspace(a, b, n + 1)
        out.extend(seg[:-1].tolist())
    out.append(float(breaks[-1]))
    return fe.np.asarray(out, dtype=fe.np.float64)


saddle_polygon = variant["profiles_yz_mm"]["saddle_polygon"]


def cell_material_rounded(xc, yc, zc, x0, x1, y0, y1, z0, z1):
    # Rounded hollow RHS: outer rounded rectangle minus the inner profile proxy.
    outer = _inside_rounded_rect(yc, zc, W, H, R)
    inner = _inside_rounded_rect(yc, zc, INNER_W, INNER_H, INNER_R)
    host = outer and not inner

    # The square external U envelope preserves the vertical side mounting face.
    saddle = (X0 < xc < X1) and _inside_polygon((yc, zc), saddle_polygon)
    if host and saddle:
        raise RuntimeError("rounded RHS and saddle center-classified regions overlap")
    if host:
        return 1, 1.0
    if saddle:
        return 2, 1.0

    # Explicit six-bead representation: triangular cross-sections with
    # run-out scaling at both ends, matching the current geometry family.
    ay0 = min(abs(y0), abs(y1)) - W / 2
    ay1 = max(abs(y0), abs(y1)) - W / 2
    fraction = 0.0

    # Lower longitudinal toes, one on each side.
    if X0 < xc < X1 and ay1 > 0.0 and ay0 < LEG and z1 > Z0 - LEG and z0 < Z0:
        scale = _runout_scale(xc - X0, X1 - X0, RUNOUT)
        leg_eff = LEG * scale
        a0, a1 = max(0.0, ay0), min(leg_eff, ay1)
        b0, b1 = max(0.0, Z0 - z1), min(leg_eff, Z0 - z0)
        if leg_eff > 1e-9 and a1 > a0 and b1 > b0:
            fraction = fe.triangle_cell_fraction(a0, a1, b0, b1, leg_eff)
    if fraction > 0.0:
        return 3, fraction

    # Front and rear vertical returns, one on each side.
    if 0.0 < xc < X0 and ay1 > 0.0 and ay0 < LEG and z1 > Z0 and z0 < ZT:
        scale = _runout_scale(zc - Z0, ZT - Z0, RUNOUT)
        leg_eff = LEG * scale
        a0, a1 = max(0.0, X0 - x1), min(leg_eff, X0 - x0)
        b0, b1 = max(0.0, ay0), min(leg_eff, ay1)
        if leg_eff > 1e-9 and a1 > a0 and b1 > b0:
            fraction = fe.triangle_cell_fraction(a0, a1, b0, b1, leg_eff)
    if fraction > 0.0:
        return 3, fraction

    if X1 < xc < X1 + 3.0 and ay1 > 0.0 and ay0 < LEG and z1 > Z0 and z0 < ZT:
        scale = _runout_scale(zc - Z0, ZT - Z0, RUNOUT)
        leg_eff = LEG * scale
        a0, a1 = max(0.0, x0 - X1), min(leg_eff, x1 - X1)
        b0, b1 = max(0.0, ay0), min(leg_eff, ay1)
        if leg_eff > 1e-9 and a1 > a0 and b1 > b0:
            fraction = fe.triangle_cell_fraction(a0, a1, b0, b1, leg_eff)
    if fraction > 0.0:
        return 3, fraction
    return 0, 0.0


fe.make_axis = make_axis_rounded
fe.cell_material = cell_material_rounded


def assemble_grouped_fast(mesh):
    """Assemble by one stable grouping pass instead of rescanning all elements.

    The legacy assembler calls flatnonzero once per distinct element size,
    repeatedly scanning the complete mesh. This variant builds group offsets
    once, then assembles each small group into a CSR contribution.
    """
    from scipy.sparse import coo_matrix, csr_matrix
    conn = mesh["conn"]
    ndof = 3 * len(mesh["node_xyz"])
    K = csr_matrix((ndof, ndof), dtype=fe.np.float64)
    group = mesh["size_group"]
    counts = fe.np.bincount(group, minlength=len(mesh["unique_sizes"]))
    order = fe.np.argsort(group, kind="stable")
    offsets = fe.np.concatenate(([0], fe.np.cumsum(counts)))
    dof_axis = fe.np.arange(3, dtype=fe.np.int32)
    chunk_size = int(os.environ.get("V8_ROUNDED_FEA_ASSEMBLY_CHUNK_ELEMENTS", "4096"))
    if chunk_size <= 0:
        raise ValueError("assembly chunk size must be positive")
    nonempty = 0
    for gid, (hx, hy, hz) in enumerate(mesh["unique_sizes"]):
        start, stop = int(offsets[gid]), int(offsets[gid + 1])
        if start == stop:
            continue
        nonempty += 1
        ke = fe.element_stiffness(float(hx), float(hy), float(hz))
        ids = order[start:stop]
        for batch_start in range(0, len(ids), chunk_size):
            batch_ids = ids[batch_start:batch_start + chunk_size]
            edofs = (conn[batch_ids, :, None] * 3 + dof_axis[None, None, :]).reshape(-1, 24)
            rows = fe.np.repeat(edofs, 24, axis=1).ravel()
            cols = fe.np.tile(edofs, (1, 24)).ravel()
            vals = (mesh["element_fractions"][batch_ids, None] * ke.ravel()[None, :]).ravel()
            block = coo_matrix((vals, (rows, cols)), shape=(ndof, ndof)).tocsr()
            block.sum_duplicates()
            K = K + block
            del batch_ids, edofs, rows, cols, vals, block
    K.sum_duplicates()
    print("ASSEMBLY_GROUPS", nonempty, "CHUNK_ELEMENTS", chunk_size, flush=True)
    return K


fe.assemble = assemble_grouped_fast


def mesh_volumes(mesh: dict[str, Any]) -> dict[str, float]:
    cell_volume = fe.np.prod(mesh["sizes"], axis=1) * mesh["element_fractions"]
    return {
        "RHS_host_mm3": float(cell_volume[mesh["mat"] == 1].sum()),
        "saddle_mm3": float(cell_volume[mesh["mat"] == 2].sum()),
        "welds_mm3": float(cell_volume[mesh["mat"] == 3].sum()),
    }


def relative_error(mesh_value: float, analytic_value: float) -> float:
    return 100.0 * (mesh_value / analytic_value - 1.0) if analytic_value else 0.0


def build_report(mesh, load_cases, stress_rows, elapsed, out_json, out_csv):
    volumes = mesh_volumes(mesh)
    analytic = {
        "RHS_host_mm3": variant["geometry_metrics"]["rhs_cross_section_metal_area_mm2"] * 100.0,
        "saddle_mm3": variant["geometry_metrics"]["saddle_cross_section_area_mm2"] * (X1 - X0),
        "welds_mm3": variant["weld_layout"]["idealized_bead_volume_mm3"],
    }
    volume_errors = {key: relative_error(volumes[key], analytic[key]) for key in analytic}
    report = {
        "schema_version": "1.0",
        "study": "front_arm_v8_rounded_joint_fea_screen_v1",
        "status": ("rounded_voxel_mesh_preflight_only_no_solve" if RUN_PREFLIGHT_ONLY and not load_cases
                   else "rounded_voxel_explicit_weld_screen_completed_mesh_convergence_pending"),
        "geometry_scenario": variant,
        "source_reports": [
            "cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json",
            "cad/reports/robot/front_arm_v8_machined_saddle_c_weld_concept.json",
            "cad/reports/robot/front_arm_v8_rounded_joint_family_v1.json",
        ],
        "mesh": {
            "method": "Cartesian structured 8-node hexahedra with center-classified rounded parent-body cross-sections; explicit triangular weld cells retain fractional cross-section area weighting and longitudinal run-out scaling.",
            "grid_cells_xyz": mesh["grid_shape"],
            "active_elements": int(len(mesh["conn"])),
            "nodes": int(len(mesh["node_xyz"])),
            "degrees_of_freedom": int(3 * len(mesh["node_xyz"])),
            "material_counts": mesh["material_counts"],
            "material_volumes_mesh_mm3": volumes,
            "material_volumes_analytic_mm3": analytic,
            "material_volume_relative_error_percent": volume_errors,
            "weld_volume_mesh_mm3": volumes["welds_mm3"],
            "weld_volume_analytic_with_runouts_mm3": analytic["welds_mm3"],
            "fractional_weld_boundary_elements": mesh["fractional_weld_elements"],
            "stiffness_matrix_nnz": int(fe.K.nnz) if hasattr(fe, "K") else None,
            "max_element_edge_mm": fe.MAX_SIZE,
            "RHS_wall_max_element_edge_mm": min(fe.MAX_SIZE, fe.RHS_WALL_MAX_SIZE),
            "weld_max_element_edge_mm": min(fe.MAX_SIZE, fe.WELD_MAX_SIZE),
            "rounded_boundary_treatment": "RHS outer/inner arcs and saddle pocket are classified by cell centroid. Parent-body cells are full hexahedra; the curved boundaries are voxel/staircase approximations, not exact cut-cell curved surfaces.",
            "host_saddle_direct_contact": "No shared nodes or direct bond; only the six C-layout weld segments fuse to parent material at structured face-neighbor interfaces.",
            "weld_treatment": "Triangular cross-section fractions use exact local 2D clipping; run-out size is scaled at both ends using the same half-ellipsoid law as the Blender scenario. Uniform-strain stiffness scaling remains approximate.",
        },
        "volume_preflight": {
            "status": "volume_error_within_5_percent" if all(abs(v) <= 5.0 for v in volume_errors.values()) else "volume_error_exceeds_5_percent",
            "relative_error_percent": volume_errors,
            "interpretation": "Volume comparison is a necessary mesh bookkeeping check only; it does not verify local boundary shape, element quality or interface transfer.",
        },
        "load_cases": load_cases,
        "stress_results": stress_rows,
        "runtime_seconds": elapsed,
        "historical_load_basis": {
            "base_N": fe.F_BASE,
            "high_sensitivity_N": fe.F_HIGH,
            "note": "The 2.176 kN high load is the historical actuator sensitivity, not a verified rated/stall/stop-impact load. Base case is scaled linearly from the same high-load solve.",
        },
        "material_and_boundary_assumptions": {
            "isotropic_steel_proxy_E_MPa": fe.E,
            "poisson_ratio": fe.NU,
            "S355_comparator_only_MPa": fe.FY_PROXY,
            "proximal_X_fixed_mm": fe.X_ROOT,
            "distal_X_free_mm": 60.0,
            "load_patch": {"X_mm": [16.0, 20.0], "Y_mm": [-50.0, 50.0], "Z_mm": [42.5, 46.5], "nominal_center_z_mm": 44.5},
        },
        "limitations": [
            "The RHS and saddle dimensions are inherited from legacy nominal CAD, not measured or certified dimensions.",
            "The RHS inner corner radius is a simple max(Rext-wall,0) proxy; actual hollow-section corner wall construction is unknown.",
            "Parent-body curved boundaries are center-classified voxel/staircase approximations. Volume agreement does not validate local curved-interface geometry or stress accuracy.",
            "The 12 mm saddle retains square external sides/crown to preserve the legacy M5 load patch; the saddle section thickens around the rounded upper corners. This is a changed design envelope requiring independent packaging and machining review.",
            "The zero-gap RHS/saddle interface is a nominal mathematical coincidence, not a tolerance or accepted physical fit. Direct contact is not bonded in the model.",
            "The six weld segments are explicit solids but are not a qualified continuous weld path; run-outs at all segment ends leave corner continuity unresolved.",
            "Triangular weld cut cells use fractional area and uniform-strain stiffness weighting; this is not a conforming tetrahedral bead mesh.",
            "The 3 mm equal-leg weld size is a scenario assumption only; no weld-metal allowable, code check, filler, WPS/PQR, inspection or HAZ is modeled.",
            "M5 load is distributed over a patch; no threaded fastener, preload, bearing, friction, bolt bending or local contact is modeled.",
            "Material grades are not certified; all three solids share an elastic steel proxy. The proximal support is idealized and not calibrated to the chassis.",
            "Linear elastic results are mesh-screening indicators only; no plasticity, buckling, fatigue, residual stress, defects, thermal distortion, proof test or second solver comparison is included.",
            "No structural pass/fail, manufacturing release, vehicle lifting or loaded telescope movement is authorized.",
        ],
        "authorization": {"measurement_claim": False, "fit_acceptance": False,
                           "structural_design_approval": False, "weld_code_approval": False,
                           "manufacturing_release_authorized": False,
                           "vehicle_lifting_or_loaded_telescope_operation_authorized": False},
        "decision": "Exploratory rounded-geometry explicit-weld FEM only. Do not use for weld sizing, certification, fabrication release or vehicle lifting. Compare a second matched mesh before drawing conclusions.",
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if stress_rows:
        import csv
        with out_csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(stress_rows[0]))
            writer.writeheader()
            writer.writerows(stress_rows)
    return report


def run(out_json: Path | None = None, out_csv: Path | None = None) -> dict[str, Any]:
    import time
    t0 = time.time()
    mesh = fe.build_mesh()
    volumes = mesh_volumes(mesh)
    analytic = {
        "RHS_host_mm3": variant["geometry_metrics"]["rhs_cross_section_metal_area_mm2"] * 100.0,
        "saddle_mm3": variant["geometry_metrics"]["saddle_cross_section_area_mm2"] * (X1 - X0),
        "welds_mm3": variant["weld_layout"]["idealized_bead_volume_mm3"],
    }
    errors = {key: relative_error(volumes[key], analytic[key]) for key in analytic}
    print("ROUNDED_RADIUS_MM", R, "INTERFACE_GAP_MM", INTERFACE_GAP_MM, "RUNOUT_MM", RUNOUT)
    print("MESH_GRID", mesh["grid_shape"], "MAX_SIZE_MM", fe.MAX_SIZE)
    print("MESH_ACTIVE_ELEMENTS", len(mesh["conn"]), "NODES", len(mesh["node_xyz"]), "DOFS", 3 * len(mesh["node_xyz"]))
    print("MATERIAL_COUNTS", mesh["material_counts"])
    print("MATERIAL_VOLUMES_MM3", volumes)
    print("ANALYTIC_VOLUMES_MM3", analytic)
    print("VOLUME_ERRORS_PERCENT", errors)
    print("WELD_FRACTIONAL_ELEMENTS", mesh["fractional_weld_elements"])
    if RUN_PREFLIGHT_ONLY:
        report = build_report(mesh, [], [], time.time() - t0,
                              out_json or DEFAULT_JSON, out_csv or DEFAULT_CSV)
        print("PREFLIGHT_ONLY", report["volume_preflight"])
        return report
    if abs(errors["RHS_host_mm3"]) > 10.0 or abs(errors["saddle_mm3"]) > 10.0:
        raise RuntimeError("rounded parent-body mesh volume error exceeds 10%; improve mesh breaks/refinement before solving")
    stiffness = fe.assemble(mesh)
    fe.K = stiffness
    print("STIFFNESS_NNZ", stiffness.nnz)
    load_cases = []
    stress_rows = []
    for distribution in ("one_side_full", "symmetric_half_each"):
        displacement, metadata = fe.solve_case(mesh, stiffness, fe.F_HIGH, distribution)
        metadata["stress_summary"] = fe.stress_summary(mesh, displacement)
        load_cases.append(metadata)
        for load_name, load_value in (("base_1p229kN", fe.F_BASE), ("high_2p176kN", fe.F_HIGH)):
            scale = load_value / fe.F_HIGH
            for row in metadata["stress_summary"]:
                stress_rows.append({
                    "load_case": load_name,
                    "distribution": distribution,
                    "part": row["part"],
                    "region": row["region"],
                    "element_count": row["element_count"],
                    "von_mises_p95_MPa": row["von_mises_p95_MPa"] * scale,
                    "von_mises_p99_MPa": row["von_mises_p99_MPa"] * scale,
                    "von_mises_max_gauss_MPa": row["von_mises_max_gauss_MPa"] * scale,
                    "von_mises_max_element_centroid_xyz_mm": row["von_mises_max_element_centroid_xyz_mm"],
                    "weld_allowable_MPa": None if row["part"] == "fillet_weld_solid" else fe.ALLOWABLE_PROXY,
                    "weld_pass_fail": None,
                    "interpretation": "Elastic screening percentile/peak; not a weld code check or structural acceptance.",
                })
        print("SOLVED", distribution, "iterations", metadata["cg_iterations"],
              "residual", metadata["relative_residual"],
              "force_balance_percent", metadata["force_balance_error_percent"],
              "max_disp_mm", metadata["maximum_displacement_mm"])
    report = build_report(mesh, load_cases, stress_rows, time.time() - t0,
                          out_json or DEFAULT_JSON, out_csv or DEFAULT_CSV)
    print("REPORT", out_json or DEFAULT_JSON)
    print("STATUS", report["status"])
    print("VOLUME_PREFLIGHT", report["volume_preflight"])
    print("FEA_PERFORMED", True)
    print("MANUFACTURING_RELEASE", False)
    return report


if __name__ == "__main__":
    run()
