#!/usr/bin/env python3
"""First-order toe-weld and ISO7379/M5 load-transfer sensitivity for V8.

No weld-code acceptance, no structural release and no vehicle operation allowed.
The weld group model assumes the full side load is carried by one toe seam and
credits no bearing/contact/friction between the U saddle and the RHS.
"""
from __future__ import annotations
import csv, json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from front_arm_v8_rounded_joint_geometry_v1 import upper_u_path

ACTUATOR = ROOT / "simulation/results/twin_rail_v2_actuator_force_screen_v1.json"
TOE_REPORT = ROOT / "cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1.json"
LEGACY_C_REPORT = ROOT / "simulation/results/front_arm_v8_c_weld_group_screen_v1.json"
OUT_JSON = ROOT / "simulation/results/front_arm_v8_toe_weld_transfer_screen_v1.json"
OUT_CSV = ROOT / "simulation/results/front_arm_v8_toe_weld_transfer_screen_v1.csv"

act = json.loads(ACTUATOR.read_text(encoding="utf-8"))
toe_report = json.loads(TOE_REPORT.read_text(encoding="utf-8"))
legacy_c = json.loads(LEGACY_C_REPORT.read_text(encoding="utf-8"))
F_BASE = 1228.831542077611
F_HIGH = float(act["scenarios"]["interface_summary"]["I1"]["conservative_screen"]["candidate_rated_thrust_with_service_factor_2_N"])
LOADS = [
    ("legacy_base_1p229kN", F_BASE, "Historical V2/V6 comparison load; not recalibrated to the final mechanism."),
    ("legacy_high_2p176kN", F_HIGH, "Historical I1 sensitivity: mu=0.30, slope 5 deg, hypothetical 500 N lateral tip load, 2 s and service factor 2; not a measured stall/stop force."),
]
TOES = (28.0, 30.0, 32.0)
LENGTHS = (12.0, 16.0, 22.0)
LEGS = (2.5, 3.0, 3.5)
RUNOUT = 3.0
TAPER_MIN_SCALE = 0.02
LOAD_X = 18.0
LOAD_Z = 44.5
OUTER_FACE_Y = 50.0
RHS_FLAT_Y = 38.0
E_Y_CASES = (12.0, 16.75)

# Legacy fastener assumptions are carried forward only as a sensitivity model.
SHOULDER_D = 6.451  # ISO 7379 DS6.5 lower dimensional bound, mm
SHOULDER_RP02 = 1100.0  # MPa, class 12.9 proxy
SHOULDER_SHEAR_COMPARATOR = 0.58 * SHOULDER_RP02 / 2.0
SHOULDER_BEND_COMPARATOR = SHOULDER_RP02 / 2.0
SHOULDER_LEVER = 9.8 / 2.0
STRAP_T = 9.8
STRAP_L = 40.0
SLOT_L = 7.2
THREAD_D = 5.0
THREAD_P = 0.8
THREAD_ENGAGEMENT = 9.5
M5_PROOF_LOAD = 13800.0
PRELOAD_FRACTION = 0.50
S355_FY = 355.0
S355_SHEAR_COMPARATOR = S355_FY / math.sqrt(3.0) / 2.0
PILOT_D = 4.2
PILOT_RADIUS = PILOT_D / 2.0
PILOT_DEPTH = 9.5
MOUNT_X = 18.0
MOUNT_Z = 44.5
SADDLE_OUTER_Y = 50.0
SADDLE_X0 = 3.0
SADDLE_X1 = 25.0
SADDLE_TOP_Z = 56.0


def taper_scale(x: float, x0: float, x1: float, runout: float = RUNOUT) -> float:
    ramp = min(1.0, max(0.0, (x - x0) / runout), max(0.0, (x1 - x) / runout))
    return TAPER_MIN_SCALE + (1.0 - TAPER_MIN_SCALE) * ramp


def weighted_straight_line(length: float, runout: float = RUNOUT, samples: int = 20000) -> dict:
    """Area-weighted line properties; triangular section scales in both legs.

    The current CAD taper scales both non-anchor triangle vertices by s, so
    its cross-sectional area is proportional to s^2, not s.
    """
    x0 = LOAD_X - length / 2.0
    x1 = LOAD_X + length / 2.0
    dx = length / samples
    weighted = []
    for i in range(samples):
        x = x0 + (i + 0.5) * dx
        scale = taper_scale(x, x0, x1, runout)
        weighted.append((x, scale * scale))
    effective_length = sum(w * dx for _, w in weighted)
    xbar = sum(x * w * dx for x, w in weighted) / effective_length
    inertia = sum((x - xbar) ** 2 * w * dx for x, w in weighted)
    full_start = x0 + runout
    full_end = x1 - runout
    return {
        "x0_mm": x0,
        "x1_mm": x1,
        "xbar_mm": xbar,
        "area_weighted_effective_length_mm": effective_length,
        "area_weighted_I_mm3": inertia,
        "full_section_length_mm": length - 2.0 * runout,
        "max_moment_arm_at_full_section_mm": max(abs(full_start - xbar), abs(full_end - xbar)),
    }


def toe_weld_group(load: float, toe_z: float, length: float, leg: float, e_y: float, share: float, tapered: bool = True) -> dict:
    x0 = LOAD_X - length / 2.0
    x1 = LOAD_X + length / 2.0
    if tapered:
        props = weighted_straight_line(length)
    else:
        props = {
            "x0_mm": x0, "x1_mm": x1, "xbar_mm": LOAD_X,
            "area_weighted_effective_length_mm": length,
            "area_weighted_I_mm3": length ** 3 / 12.0,
            "full_section_length_mm": length,
            "max_moment_arm_at_full_section_mm": length / 2.0,
        }
    F = load * share
    e_z = LOAD_Z - toe_z
    M_y = F * e_z
    M_z = F * e_y
    throat = leg / math.sqrt(2.0)
    arm = props["max_moment_arm_at_full_section_mm"]
    q_direct = F / props["area_weighted_effective_length_mm"]
    q_z = M_y * arm / props["area_weighted_I_mm3"]
    q_normal = abs(M_z * arm / props["area_weighted_I_mm3"])
    q_shear = math.hypot(q_direct, q_z)
    tau = q_shear / throat
    sigma = q_normal / throat
    vm = math.sqrt(sigma * sigma + 3.0 * tau * tau)
    gross_throat_area = throat * props["area_weighted_effective_length_mm"]
    return {
        "per_side_load_N": F,
        "toe_z_mm": toe_z,
        "weld_length_per_side_mm": length,
        "runout_each_end_mm": RUNOUT if tapered else 0.0,
        "full_section_length_mm": props["full_section_length_mm"],
        "area_weighted_effective_length_mm": props["area_weighted_effective_length_mm"],
        "leg_mm_assumed_not_selected": leg,
        "geometric_throat_mm": throat,
        "equivalent_throat_area_mm2": gross_throat_area,
        "load_line_to_weld_root_ez_mm": e_z,
        "outer_face_to_RHS_toe_ey_mm": e_y,
        "M_y_Nmm": M_y,
        "M_z_Nmm": M_z,
        "line_group_I_mm3": props["area_weighted_I_mm3"],
        "direct_shear_line_force_N_per_mm": q_direct,
        "in_plane_moment_line_force_N_per_mm": q_z,
        "out_of_plane_normal_line_force_N_per_mm": q_normal,
        "peak_shear_indicator_MPa": tau,
        "peak_normal_indicator_MPa": sigma,
        "peak_von_mises_indicator_MPa": vm,
        "allowable_MPa": None,
        "screen_pass": None,
        "method_note": "One straight seam per side carries the entire side load; no RHS/saddle bearing, friction or roof contact is credited. Area-weighted line-group distribution follows the CAD tapered triangular bead proxy (area scales with taper_scale^2). This is not an AWS/EN weld-code calculation.",
    }


def legacy_c_group(load: float, leg: float, e_y: float, share: float = 1.0, samples_per_segment: int = 400) -> dict:
    x0, x1, z0, z1 = 3.0, 25.0, 18.0, 39.5
    segs = []
    dx = (x1 - x0) / samples_per_segment
    x = [x0 + (i + 0.5) * dx for i in range(samples_per_segment)]
    segs.append([(v, z0, dx) for v in x])
    dz = (z1 - z0) / samples_per_segment
    z = [z0 + (i + 0.5) * dz for i in range(samples_per_segment)]
    segs.append([(x0, v, dz) for v in z])
    segs.append([(x1, v, dz) for v in z])
    pts = [p for seg in segs for p in seg]
    L = sum(p[2] for p in pts)
    xb = sum(x * dl for x, _, dl in pts) / L
    zb = sum(z * dl for _, z, dl in pts) / L
    I = sum((x - xb) ** 2 * dl for x, _, dl in pts)
    J = sum(((x - xb) ** 2 + (z - zb) ** 2) * dl for x, z, dl in pts)
    F = load * share
    M_y = F * (LOAD_Z - zb)
    M_z = F * e_y
    qd = F / L
    a = leg / math.sqrt(2.0)
    worst = None
    for x, z, dl in pts:
        dxp, dzp = x - xb, z - zb
        qx = qd - M_y * dzp / J
        qz = M_y * dxp / J
        qn = M_z * dxp / I
        tau = math.hypot(qx, qz) / a
        sigma = abs(qn) / a
        vm = math.sqrt(sigma * sigma + 3.0 * tau * tau)
        item = (vm, tau, sigma, x, z)
        if worst is None or item[0] > worst[0]:
            worst = item
    return {
        "weld_length_per_side_mm": L,
        "centroid_X_mm": xb,
        "centroid_Z_mm": zb,
        "line_group_J_mm3": J,
        "line_group_Iz_mm3": I,
        "peak_von_mises_indicator_MPa": worst[0],
        "peak_shear_indicator_MPa": worst[1],
        "peak_normal_indicator_MPa": worst[2],
        "hotspot_XZ_mm": [worst[3], worst[4]],
        "allowable_MPa": None,
        "screen_pass": None,
        "note": "Legacy 65 mm per-side C-shaped line group, no taper weighting. Same elastic line-weld assumptions and eY used as the toe-only comparison; not a code design.",
    }


def shoulder_fastener(load: float, share: float) -> dict:
    P = load * share
    A = math.pi * SHOULDER_D ** 2 / 4.0
    W = math.pi * SHOULDER_D ** 3 / 32.0
    tau = P / A
    sigma_b = P * SHOULDER_LEVER / W
    vm = math.sqrt(sigma_b ** 2 + 3.0 * tau ** 2)
    bearing = P / (STRAP_T * SHOULDER_D)
    tear_area = 2.0 * ((STRAP_L - SLOT_L) / 2.0) * STRAP_T
    return {
        "load_per_fastener_N": P,
        "shoulder_diameter_mm_assumed": SHOULDER_D,
        "shoulder_shear_area_mm2": A,
        "shoulder_shear_MPa": tau,
        "shoulder_bending_lever_mm_assumed": SHOULDER_LEVER,
        "shoulder_bending_MPa": sigma_b,
        "shoulder_combined_von_mises_MPa": vm,
        "shoulder_shear_comparator_MPa_proxy": SHOULDER_SHEAR_COMPARATOR,
        "shoulder_bending_comparator_MPa_proxy": SHOULDER_BEND_COMPARATOR,
        "shoulder_combined_utilization_vs_bending_comparator": vm / SHOULDER_BEND_COMPARATOR,
        "strap_slot_bearing_MPa_proxy": bearing,
        "strap_bearing_comparator_MPa_proxy": S355_FY / 2.0,
        "strap_two_plane_tearout_MPa_proxy": P / tear_area,
        "strap_shear_comparator_MPa_proxy": S355_SHEAR_COMPARATOR,
        "screen_pass": None,
        "note": "Legacy ISO 7379 DS6.5/M5 class 12.9 proxy with 9.8 mm strap and 4.9 mm lever. Does not resolve shoulder-root concentration, thread-root support, prying, preload scatter, fatigue or actual supplier tolerances.",
    }


def thread_shear_area(d: float, pitch: float, engagement: float) -> float:
    n = 1.0 / pitch
    d2 = d - 0.649519 * pitch
    return math.pi * n * engagement * d * (1.0 / (2.0 * n) + 0.57735 * (d - d2))


def point_segment_distance(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    den = dx * dx + dz * dz
    t = 0.0 if den == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / den))
    q = (a[0] + t * dx, a[1] + t * dz)
    return math.dist(p, q), q


def m5_geometry(toe_z: float) -> dict:
    profile = upper_u_path(76.0, 88.0, 4.5, toe_z, 20)
    blind_end = (SADDLE_OUTER_Y - PILOT_DEPTH, MOUNT_Z)
    d, nearest = min((point_segment_distance(blind_end, a, b) for a, b in zip(profile, profile[1:])), key=lambda x: x[0])
    radial_ligament = d - PILOT_RADIUS
    lower_edge = MOUNT_Z - PILOT_RADIUS - toe_z
    upper_edge = SADDLE_TOP_Z - (MOUNT_Z + PILOT_RADIUS)
    x_end = min(MOUNT_X - SADDLE_X0, SADDLE_X1 - MOUNT_X) - PILOT_RADIUS
    return {
        "pilot_diameter_mm_scenario": PILOT_D,
        "blind_depth_mm_scenario": PILOT_DEPTH,
        "hole_axis_start_y_mm": SADDLE_OUTER_Y,
        "hole_axis_end_y_mm": blind_end[0],
        "hole_center_x_mm": MOUNT_X,
        "hole_center_z_mm": MOUNT_Z,
        "toe_z_mm": toe_z,
        "distance_from_pilot_lower_edge_to_toe_mm": lower_edge,
        "distance_from_pilot_upper_edge_to_saddle_top_mm": upper_edge,
        "minimum_X_edge_distance_after_radius_mm": x_end,
        "blind_end_center_to_inner_U_profile_mm": d,
        "nearest_inner_profile_point_yz_mm": list(nearest),
        "estimated_radial_ligament_to_inner_cavity_mm": radial_ligament,
        "thread_engagement_mm_assumed": THREAD_ENGAGEMENT,
        "nominal_plate_thickness_mm_assumed": 12.0,
        "nominal_remaining_bottom_wall_mm_if_uniform_12mm": 12.0 - PILOT_DEPTH,
        "geometry_note": "The inner-profile ligament is a 2D cross-section distance from the blind-hole end centre to the RHS-facing U boundary, less pilot radius. It assumes the unmeasured 4.5 mm RHS corner/profile and is not a thread-stripping, fatigue or manufacturing tolerance check.",
    }


def main():
    weld_rows = []
    for load_id, F, basis in LOADS:
        for distribution, share in (("one_side_full", 1.0), ("symmetric_half_each", 0.5)):
            for toe in TOES:
                for length in LENGTHS:
                    for leg in LEGS:
                        for e_y in E_Y_CASES:
                            row = toe_weld_group(F, toe, length, leg, e_y, share, tapered=True)
                            row.update({"load_case": load_id, "distribution": distribution, "load_N_total": F,
                                        "basis": basis, "eY_case_mm": e_y, "weld_path_total_both_sides_mm": 2.0 * length})
                            weld_rows.append(row)

    fastener_rows = []
    for load_id, F, basis in LOADS:
        for distribution, share in (("one_side_full", 1.0), ("symmetric_half_each", 0.5)):
            for fastener_share, label in ((1.0, "one_fastener_takes_side_load"), (0.5, "two_fasteners_share_side_load")):
                result = shoulder_fastener(F * share, fastener_share)
                result.update({"load_case": load_id, "distribution": distribution, "fastener_case": label,
                               "basis": basis, "side_load_share": share, "fastener_share": fastener_share})
                fastener_rows.append(result)

    # Thread preload sensitivity; it is not a service-load capacity calculation.
    t_area = thread_shear_area(THREAD_D, THREAD_P, THREAD_ENGAGEMENT)
    t_preload = PRELOAD_FRACTION * M5_PROOF_LOAD
    t_capacity = t_area * S355_SHEAR_COMPARATOR
    thread = {
        "thread": "M5x0.8 internal thread in S355 proxy",
        "engagement_mm_nominal": THREAD_ENGAGEMENT,
        "thread_shear_area_mm2_approx": t_area,
        "shear_capacity_at_S355_comparator_N": t_capacity,
        "M5_class12p9_proof_load_N_reference": M5_PROOF_LOAD,
        "preload_fraction_sensitivity": PRELOAD_FRACTION,
        "preload_N_sensitivity_not_recommendation": t_preload,
        "average_thread_shear_stress_MPa": t_preload / t_area,
        "utilization_vs_S355_shear_comparator": t_preload / t_capacity,
        "screen_pass": None,
        "note": "Preload-only sensitivity inherited from the V7 screen; no torque is prescribed. It does not cover lateral shear/bending-induced thread flank load, tap runout, thread tolerances, loosening or fatigue.",
    }

    m5_rows = [m5_geometry(toe) for toe in TOES]

    # Historical 130 mm C-shaped group comparator from the same line-group theory.
    legacy_rows = []
    for load_id, F, basis in LOADS:
        for distribution, share in (("one_side_full", 1.0), ("symmetric_half_each", 0.5)):
            for leg in LEGS:
                r = legacy_c_group(F, leg, 12.0, share)
                r.update({"load_case": load_id, "distribution": distribution, "load_N_total": F,
                          "load_per_side_N": F * share, "leg_mm_assumed_not_selected": leg, "eY_mm": 12.0,
                          "basis": basis})
                legacy_rows.append(r)

    # Compare the representative short toe candidate with the historical C group.
    rep = next(r for r in weld_rows if r["load_case"] == "legacy_high_2p176kN" and r["distribution"] == "one_side_full" and r["toe_z_mm"] == 30.0 and r["weld_length_per_side_mm"] == 22.0 and r["leg_mm_assumed_not_selected"] == 3.0 and r["eY_case_mm"] == 12.0)
    old = next(r for r in legacy_rows if r["load_case"] == "legacy_high_2p176kN" and r["distribution"] == "one_side_full" and r["leg_mm_assumed_not_selected"] == 3.0)

    # Correct taper-volume integration for the current tapered triangular mesh.
    scale_min = TAPER_MIN_SCALE
    taper_effective_length = lambda L: L - 2.0 * RUNOUT + 2.0 * RUNOUT * (1.0 + scale_min + scale_min ** 2) / 3.0
    bead_volume_rows = []
    for case in toe_report["cases"]:
        length = float(case["weld_path_length_per_side_mm"])
        effective_len = taper_effective_length(length)
        mesh_vols = [x["volume_mm3"] for x in case["topology"]["welds"]]
        bead_volume_rows.append({
            "case": case["id"],
            "path_length_per_side_mm": length,
            "runout_each_end_mm": RUNOUT,
            "taper_min_scale": scale_min,
            "full_section_length_mm": length - 2 * RUNOUT,
            "area_weighted_effective_length_mm": effective_len,
            "triangle_area_mm2": 4.5,
            "corrected_ideal_volume_per_side_mm3": 4.5 * effective_len,
            "mesh_volume_per_side_mm3": sum(mesh_vols) / 2.0,
            "previous_reported_volume_per_side_mm3": 4.5 * (length - RUNOUT),
            "previous_report_overstatement_pct_vs_corrected_ideal": (4.5 * (length - RUNOUT) / (4.5 * effective_len) - 1.0) * 100.0,
        })

    # Group summaries by toe height / length at the high, one-side-full, leg-3, eY=12 case.
    summary_grid = []
    for toe in TOES:
        for length in LENGTHS:
            r = next(x for x in weld_rows if x["load_case"] == "legacy_high_2p176kN" and x["distribution"] == "one_side_full" and x["toe_z_mm"] == toe and x["weld_length_per_side_mm"] == length and x["leg_mm_assumed_not_selected"] == 3.0 and x["eY_case_mm"] == 12.0)
            summary_grid.append({"toe_z_mm": toe, "weld_length_per_side_mm": length,
                                 "total_path_both_sides_mm": 2 * length,
                                 "weld_VM_indicator_MPa_high_one_side_leg3_eY12": r["peak_von_mises_indicator_MPa"],
                                 "full_section_length_mm": r["full_section_length_mm"],
                                 "effective_length_mm": r["area_weighted_effective_length_mm"]})

    report = {
        "schema_version": "1.0",
        "study": "front_arm_v8_toe_weld_transfer_screen_v1",
        "status": "first_order_weld_group_and_fastener_transfer_screen_no_code_pass_fail",
        "inputs": {
            "source_toe_geometry_report": str(TOE_REPORT.relative_to(ROOT)),
            "source_legacy_C_weld_group_report": str(LEGACY_C_REPORT.relative_to(ROOT)),
            "source_actuator_report": str(ACTUATOR.relative_to(ROOT)),
            "loads_N": [{"id": n, "load_N": f, "basis": b} for n, f, b in LOADS],
            "toe_positions_mm": list(TOES),
            "weld_lengths_per_side_mm": list(LENGTHS),
            "weld_legs_mm_assumed_not_selected": list(LEGS),
            "runout_each_end_mm": RUNOUT,
            "taper_min_scale_in_CAD_proxy": TAPER_MIN_SCALE,
            "weld_root_line_Y_mm": RHS_FLAT_Y,
            "M5_load_patch_outer_face_Y_mm": OUTER_FACE_Y,
            "eY_nominal_mm": OUTER_FACE_Y - RHS_FLAT_Y,
            "eY_sensitivity_mm": list(E_Y_CASES),
            "M5_load_line_Z_mm": LOAD_Z,
            "physical_measurement": False,
        },
        "method": {
            "toe_weld_group": "One straight longitudinal toe seam per side; shear direct plus moment about Y from the vertical load eccentricity and normal line force from moment about Z due to Y offset. Area-weighted line-group properties use the CAD taper_scale^2 profile. Maximum evaluated at the end of the full-section region.",
            "critical_assumption": "The whole side load is transferred through one toe seam; no direct compression bearing, friction or roof/sidewall contact between the U saddle and RHS is credited. Real contact may redistribute loads but is not defined because physical clearance/fit is unknown.",
            "fastener": "Legacy ISO 7379 DS6.5/M5 class 12.9 proxy; same 4.9 mm shoulder lever, 9.8 mm cap strap and 7.2 mm slot as the V7 screen. It is a continuity sensitivity, not a validated representation of the updated CAD assembly.",
            "thread": "Preload-only internal M5 thread stripping sensitivity in S355 proxy; not an external lateral-load/thread-flank capacity check.",
        },
        "toe_weld_rows": weld_rows,
        "fastener_rows": fastener_rows,
        "thread_preload_sensitivity": thread,
        "m5_geometry_by_toe": m5_rows,
        "legacy_C_weld_group_rows": legacy_rows,
        "comparison_representative_case": {
            "case": "toe Z=30 mm, 22 mm per side, 3 mm leg proxy, eY=12 mm, high one-side-full load",
            "toe_only_weld_VM_indicator_MPa": rep["peak_von_mises_indicator_MPa"],
            "legacy_C_weld_VM_indicator_MPa_same_line_group_assumptions": old["peak_von_mises_indicator_MPa"],
            "toe_only_to_legacy_C_indicator_ratio": rep["peak_von_mises_indicator_MPa"] / old["peak_von_mises_indicator_MPa"],
            "toe_only_path_length_both_sides_mm": 44.0,
            "legacy_C_path_length_both_sides_mm": 130.0,
            "method_comparison_note": "The toe-only case uses the area-weighted CAD taper scale^2; the historical C-group comparator follows the earlier uniform line-sampling implementation and does not weight rounded end run-outs. Both use the same nominal load, leg, eccentricity and elastic line-group method, but their end treatments are not identical. Treat the ratio as a sensitivity comparison, not a strict code-equivalent comparison.",
            "interpretation": "The weld-only toe seam is much more sensitive to load eccentricity than the longer C-group with two end returns. This is a stop signal for the toe-only architecture under the all-load-through-weld assumption, not a code failure or proof of the real contact-sharing joint.",
        },
        "short_toe_summary_grid": summary_grid,
        "taper_volume_correction": {
            "area_scales_as": "taper_scale^2 because the CAD proxy scales both non-anchor triangle vertices linearly",
            "effective_length_formula_mm": "L - 2*r + 2*r*(1+s0+s0^2)/3",
            "runout_mm": RUNOUT,
            "minimum_scale": TAPER_MIN_SCALE,
            "cases": bead_volume_rows,
            "decision": "The previous toe detail report used 4.5*(L-runout) for each bead, which overestimated this linearly scaled triangular taper volume. The corrected analytic integration and the saved Blender mesh volumes agree within mesh discretization.",
        },
        "limitations": [
            "The 1.229 kN and 2.176 kN values are historical action sensitivities; actual actuator rated/stall/stop/impact load is unknown.",
            "Line-weld group is elastic, first-order and not an AWS/EN code design; no filler-metal/base-metal allowable is assigned.",
            "The full load-through-one-toe-seam assumption omits possible compression bearing at the saddle/RHS seat; contact pressure, friction and load-sharing are unknown.",
            "No local RHS wall bending, burn-through, distortion, HAZ, weld toe concentration, defects, fatigue or residual stress.",
            "The 2.5/3.0/3.5 mm weld legs are sensitivity axes only; the 3 mm CAD proxy is not a selected weld size.",
            "ISO 7379 DS6.5/M5 class 12.9 is a carried-over proxy, not a confirmed purchased part or certificate; shoulder-root, prying and thread load distribution are simplified.",
            "M5 internal thread check is preload-only; no installation torque, locking, thread fatigue, service axial tension or lateral thread-flank model.",
            "The blind-hole ligament distance is a 2D nominal profile screen, not a 3D tolerance/defect/manufacturing validation.",
            "No physical metrology, weld procedure/WPS/PQR, second-solver benchmark, FEA of the toe-only geometry, proof test or vehicle test.",
        ],
        "authorization": {
            "weld_leg_selected": False,
            "weld_code_check_completed": False,
            "M5_fastener_selected_and_certified": False,
            "M5_torque_or_preload_specified": False,
            "fit_accepted": False,
            "structural_design_approved": False,
            "FEA_authorized": False,
            "manufacturing_release_authorized": False,
            "vehicle_lifting_authorized": False,
        },
        "decision": "Do not progress the toe-only weld as the selected attachment. Its first-order weld-group sensitivity is much higher than the prior C-shaped path when the side load and eccentricity are forced through that seam alone. Next compare reintroduced short end returns / external ears or a defined bearing/contact path, then obtain the real actuator force, measured saddle/RHS fit and certified fastener/weld details before FEA.",
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    flat_rows = []
    for row in weld_rows:
        flat_rows.append({k: row.get(k) for k in ("load_case", "distribution", "load_N_total", "per_side_load_N", "toe_z_mm", "weld_length_per_side_mm", "weld_path_total_both_sides_mm", "leg_mm_assumed_not_selected", "eY_case_mm", "load_line_to_weld_root_ez_mm", "area_weighted_effective_length_mm", "peak_shear_indicator_MPa", "peak_normal_indicator_MPa", "peak_von_mises_indicator_MPa", "allowable_MPa", "screen_pass")})
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(flat_rows[0].keys()))
        writer.writeheader(); writer.writerows(flat_rows)

    print("STATUS", report["status"])
    print("WELD_ROWS", len(weld_rows), "FASTENER_ROWS", len(fastener_rows), "M5_GEOMETRY", len(m5_rows))
    print("REPRESENTATIVE_COMPARISON", json.dumps(report["comparison_representative_case"], sort_keys=True))
    print("M5_THREAD", json.dumps(thread, sort_keys=True))
    print("M5_GEOMETRY", json.dumps(m5_rows, sort_keys=True))
    print("SHORT_TOE_SUMMARY", json.dumps(summary_grid, sort_keys=True))
    print("TAPER_VOLUME", json.dumps(bead_volume_rows, sort_keys=True))
    print("REPORT", OUT_JSON)
    print("CSV", OUT_CSV)


if __name__ == "__main__":
    main()
