#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Re-screen bevel-reduction locations using mean pitch diameter and V3 face widths.

Uses straight-bevel mean pitch diameter at mid-face for tooth forces.
Lewis root-bending screens and packaging remain first-pass estimates. Gear teeth, contact pattern, ratings and bearing
internal loads are explicitly outside the scope.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MOTOR_420 = ROOT / "simulation/results/motor_gearbox_sizing_v1.json"
MOTOR_720 = ROOT / "simulation/results/motor_gearbox_design_load_sizing_v1.json"
BEARING_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_shaft_bearing_detail_v1/tr24x5_shaft_bearing_detail_v1.json"
V2_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2/tr24x5_dual_support_module_v2.json"
OUT = ROOT / "simulation/results/tr24x5_bevel_ratio_architectures_v2"
OUT.mkdir(parents=True, exist_ok=True)

Z_PINION = 20
Z_GEAR = 47
TARGET_RATIO = 2.342359224210625
ETA_PATH = 0.85
ETA_PER_MESH = math.sqrt(ETA_PATH)
PHI_DEG = 20.0
MODULES_MM = (1.5, 2.0)
BASE_CENTRAL_MODULE_MM = 2.5
BASE_CENTRAL_TEETH = 20
BASE_CENTRAL_FACE_MM = 10.0
BASE_CENTRAL_PITCH_D_MM = 50.0
CLEARANCE_RADIAL_MM = 4.0
FOUNDATION_TOP_Z_MM = -32.0
GEAR_APEX = {"x": -440.0, "right_x": 0.0, "central_x": -220.0, "y": -263.0, "z": 12.0}


def lewis_factor(teeth: int) -> float:
    if teeth < 12:
        raise ValueError("this simplified Lewis screen requires at least 12 teeth")
    return 0.154 - 0.912 / teeth


def bevel_pair(module_mm: float, z1: int, z2: int, torque_large_gear_nm: float, face_width_mm: float | None = None) -> dict:
    if module_mm <= 0 or z1 < 12 or z2 < 12 or torque_large_gear_nm < 0:
        raise ValueError("invalid bevel pair inputs")
    ratio = z2 / z1
    delta1 = math.atan2(z1, z2)
    delta2 = math.pi / 2.0 - delta1
    cone_distance = 0.5 * module_mm * math.hypot(z1, z2)
    max_face = cone_distance / 3.0
    face = min(4.0 * module_mm, max_face) if face_width_mm is None else face_width_mm
    if face <= 0 or face > max_face + 1e-9:
        raise ValueError("face width exceeds the cone-distance / 3 first-pass limit")
    d1 = module_mm * z1
    d2 = module_mm * z2
    # Approximate outside diameter from the pitch diameter and normal addendum
    # projected onto each member's pitch-cone radial direction.
    da1 = d1 + 2.0 * module_mm * math.cos(delta1)
    da2 = d2 + 2.0 * module_mm * math.cos(delta2)
    # Straight-bevel tangential force is evaluated at the mean pitch diameter
    # at mid-face: dm = d - b*sin(delta). Do not use the outer pitch diameter.
    dm1 = d1 - face * math.sin(delta1)
    dm2 = d2 - face * math.sin(delta2)
    if dm1 <= 0 or dm2 <= 0:
        raise ValueError("mean pitch diameter must remain positive")
    ft = 2.0 * torque_large_gear_nm / (dm2 / 1000.0)
    phi = math.radians(PHI_DEG)
    radial_pinion = ft * math.tan(phi) * math.cos(delta1)
    axial_pinion = ft * math.tan(phi) * math.sin(delta1)
    radial_gear = ft * math.tan(phi) * math.cos(delta2)
    axial_gear = ft * math.tan(phi) * math.sin(delta2)
    sigma_pinion = ft / (face * module_mm * lewis_factor(z1))
    sigma_gear = ft / (face * module_mm * lewis_factor(z2))
    return {
        "module_mm": module_mm,
        "teeth_pinion": z1,
        "teeth_gear": z2,
        "ratio": ratio,
        "pitch_cone_pinion_deg": math.degrees(delta1),
        "pitch_cone_gear_deg": math.degrees(delta2),
        "cone_distance_mm": cone_distance,
        "face_width_mm": face,
        "face_width_limit_mm_cone_distance_over_3": max_face,
        "pitch_diameter_pinion_mm": d1,
        "pitch_diameter_gear_mm": d2,
        "mean_pitch_diameter_pinion_mm": dm1,
        "mean_pitch_diameter_gear_mm": dm2,
        "tangential_force_reference": "mean pitch diameter at mid-face: dm = d - face_width*sin(pitch_cone_angle)",
        "approx_outside_diameter_pinion_mm": da1,
        "approx_outside_diameter_gear_mm": da2,
        "pinion_axial_base_offset_mm": cone_distance * math.cos(delta1),
        "pinion_axial_face_length_mm": face * math.cos(delta1),
        "gear_axial_base_offset_mm": cone_distance * math.cos(delta2),
        "gear_axial_face_length_mm": face * math.cos(delta2),
        "torque_on_large_gear_Nm": torque_large_gear_nm,
        "tangential_tooth_force_N": ft,
        "pinion_radial_force_N": radial_pinion,
        "pinion_axial_force_N": axial_pinion,
        "gear_radial_force_N": radial_gear,
        "gear_axial_force_N": axial_gear,
        "Lewis_factor_pinion": lewis_factor(z1),
        "Lewis_factor_gear": lewis_factor(z2),
        "Lewis_root_bending_pinion_MPa": sigma_pinion,
        "Lewis_root_bending_gear_MPa": sigma_gear,
        "Lewis_controlling_member_MPa": max(sigma_pinion, sigma_gear),
        "resultant_tooth_force_N": math.sqrt(ft**2 + radial_pinion**2 + axial_pinion**2),
        "tooth_form_status": "smooth bevel pitch-cone envelope only; no teeth or manufacturing geometry",
    }


def _axial_gap(interval_a: tuple[float, float], interval_b: tuple[float, float]) -> float:
    a0, a1 = sorted(interval_a)
    b0, b1 = sorted(interval_b)
    if a1 <= b0:
        return b0 - a1
    if b1 <= a0:
        return a0 - b1
    return -min(a1, b1) + max(a0, b0)


def build() -> dict:
    motor420 = json.loads(MOTOR_420.read_text(encoding="utf-8"))
    motor720 = json.loads(MOTOR_720.read_text(encoding="utf-8"))
    bearing_meta = json.loads(BEARING_META.read_text(encoding="utf-8"))
    v2_meta = json.loads(V2_META.read_text(encoding="utf-8"))
    gear_plane = float(v2_meta["updated_drive_geometry"]["gear_plane_y_mm"])
    screw_fixed_housing_y = (-337.0, -301.0)  # 36 mm shared 7204 cartridge envelope
    motor_input_nu_housing_y = (-323.0, -301.0)  # 22 mm NU204 housing envelope
    cross_central_housing_x = (-261.0, -225.0)  # 36 mm shared 7204 cartridge envelope
    cross_nu_left_housing_x = (-431.0, -409.0)
    cross_nu_right_housing_x = (-31.0, -9.0)
    foundation_top = FOUNDATION_TOP_Z_MM

    pair420 = float(motor420["load_only_case"]["design_output_torque_Nm_pair_after_service_factor"])
    pair720 = float(motor720["load_only_design_case"]["design_output_torque_pair_Nm_after_service_factor"])
    damping_pair = float(motor720["uncalibrated_damping_sensitivity"]["rows"][-1]["design_output_torque_pair_Nm_after_service_factor"])
    screw_analytical = float(json.loads((ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json").read_text(encoding="utf-8"))["wedge_actuator"]["two_wedge_screw_torque_Nm"]) / 2.0
    load_cases = [
        {"case_id": "mujoco_420kg_sf2", "name": "MuJoCo 420 kg/roue, SF=2 inclus", "pair_output_torque_Nm": pair420, "per_screw_torque_Nm": pair420 / 2.0, "status": "lower nominal simulation envelope"},
        {"case_id": "mujoco_720kg_sf2", "name": "MuJoCo 720 kg/roue, SF=2 inclus", "pair_output_torque_Nm": pair720, "per_screw_torque_Nm": pair720 / 2.0, "status": "single rigid corner design-load sensitivity"},
        {"case_id": "analytical_worst_arm", "name": "Analytique, 60 % sur chaque vis", "pair_output_torque_Nm": 2.0 * screw_analytical, "per_screw_torque_Nm": screw_analytical, "status": "conservative wedge/thread friction envelope; no extra motor SF"},
        {"case_id": "mujoco_720kg_damping002_sf2", "name": "MuJoCo 720 kg + damping 0,02, SF=2 inclus", "pair_output_torque_Nm": damping_pair, "per_screw_torque_Nm": damping_pair / 2.0, "status": "uncalibrated MJCF damping sensitivity only"},
    ]

    results = []
    for module in MODULES_MM:
        ratio_pair = bevel_pair(module, Z_PINION, Z_GEAR, 1.0, face_width_mm=8.0)
        eta = ETA_PER_MESH
        pinion_delta = math.radians(ratio_pair["pitch_cone_pinion_deg"])
        gear_delta = math.radians(ratio_pair["pitch_cone_gear_deg"])
        pinion_outer_axial = ratio_pair["pinion_axial_base_offset_mm"]
        pinion_inner_axial = pinion_outer_axial - ratio_pair["pinion_axial_face_length_mm"]
        gear_outer_axial = ratio_pair["gear_axial_base_offset_mm"]
        gear_inner_axial = gear_outer_axial - ratio_pair["gear_axial_face_length_mm"]
        gear_case_radial_size = ratio_pair["approx_outside_diameter_gear_mm"] + 2.0 * CLEARANCE_RADIAL_MM
        gear_case_bottom_z = 12.0 - gear_case_radial_size / 2.0
        gear_case_to_plate_gap = gear_case_bottom_z - foundation_top
        shaft_left_outer_x = -440.0 - pinion_outer_axial
        shaft_right_outer_x = 0.0 + pinion_outer_axial
        required_cross_span = shaft_right_outer_x - shaft_left_outer_x
        current_cross_span = 496.0
        cross_extension_each = (required_cross_span - current_cross_span) / 2.0
        # Pinion axis runs outboard on both ends; the large gear projects back
        # toward the fixed screw-cartridge envelope along -Y.
        lateral_pinion_left_interval = (-440.0 - pinion_outer_axial, -440.0 - pinion_inner_axial)
        lateral_pinion_right_interval = (pinion_inner_axial, pinion_outer_axial)
        lateral_large_gear_interval_y = (gear_plane - gear_outer_axial, gear_plane - gear_inner_axial)
        left_cross_gap = _axial_gap(lateral_pinion_left_interval, cross_nu_left_housing_x)
        right_cross_gap = _axial_gap(lateral_pinion_right_interval, cross_nu_right_housing_x)
        lateral_screw_gap = _axial_gap(lateral_large_gear_interval_y, screw_fixed_housing_y)

        central_motor_pinion_interval_y = (gear_plane - pinion_outer_axial, gear_plane - pinion_inner_axial)
        central_cross_large_gear_interval_x = (-220.0 + gear_inner_axial, -220.0 + gear_outer_axial)
        central_motor_nu_gap = _axial_gap(central_motor_pinion_interval_y, motor_input_nu_housing_y)
        central_cross_fixed_gap = _axial_gap(central_cross_large_gear_interval_x, cross_central_housing_x)

        for architecture in ("reduction_at_central_input", "reduction_at_two_lateral_outputs"):
            topology_rows = []
            for case in load_cases:
                t_screw = float(case["per_screw_torque_Nm"])
                if architecture == "reduction_at_two_lateral_outputs":
                    # One 20/47 pair per screw; central 20/20 stage remains 1:1.
                    branch_torque_crossshaft = t_screw / (ratio_pair["ratio"] * eta)
                    crossshaft_total_torque = 2.0 * branch_torque_crossshaft
                    reduction_mesh = bevel_pair(module, Z_PINION, Z_GEAR, t_screw, face_width_mm=8.0)
                    central_1to1 = bevel_pair(BASE_CENTRAL_MODULE_MM, BASE_CENTRAL_TEETH, BASE_CENTRAL_TEETH, crossshaft_total_torque, face_width_mm=BASE_CENTRAL_FACE_MM)
                    motor_torque = crossshaft_total_torque / eta
                    output_1to1 = None
                    output_pair = reduction_mesh
                else:
                    # One central 20/47 pair drives both screws; each output
                    # branch retains its existing 20/20 1:1 bevel pair.
                    branch_torque_crossshaft = t_screw / eta
                    crossshaft_total_torque = 2.0 * branch_torque_crossshaft
                    reduction_mesh = bevel_pair(module, Z_PINION, Z_GEAR, crossshaft_total_torque, face_width_mm=8.0)
                    central_1to1 = None
                    output_1to1 = bevel_pair(BASE_CENTRAL_MODULE_MM, BASE_CENTRAL_TEETH, BASE_CENTRAL_TEETH, t_screw, face_width_mm=BASE_CENTRAL_FACE_MM)
                    motor_torque = crossshaft_total_torque / (ratio_pair["ratio"] * eta)
                    output_pair = None
                topology_rows.append({
                    "case_id": case["case_id"],
                    "per_screw_output_torque_Nm": t_screw,
                    "total_pair_output_torque_Nm": case["pair_output_torque_Nm"],
                    "crossshaft_torque_total_Nm": crossshaft_total_torque,
                    "motor_input_torque_Nm_at_peak": motor_torque,
                    "motor_peak_speed_rpm_for_8s_trajectory": 640.38 * ratio_pair["ratio"],
                    "motor_peak_power_W": motor_torque * (640.38 * ratio_pair["ratio"]) * 2.0 * math.pi / 60.0,
                    "reduction_mesh": reduction_mesh,
                    "central_1to1_mesh": central_1to1,
                    "two_output_1to1_meshes": output_1to1,
                })
            if architecture == "reduction_at_two_lateral_outputs":
                minimum_clearance = min(left_cross_gap, right_cross_gap, lateral_screw_gap, gear_case_to_plate_gap)
                required_plate_drop = max(0.0, 2.0 - gear_case_to_plate_gap)
                geometry = {
                    "reduction_location": "two lateral output bevel meshes, one per screw",
                    "small_pinions_on_crossshaft": True,
                    "large_gears_on_screw_shafts": True,
                    "central_motor_input_bevel_pair_remains_1to1": True,
                    "side_gear_case_outer_radial_size_mm": gear_case_radial_size,
                    "side_gear_case_y_length_mm": 58.0,
                    "side_gear_case_centre_z_mm": 12.0,
                    "side_gear_case_bottom_z_mm": gear_case_bottom_z,
                    "side_gear_case_to_current_foundation_top_gap_mm": gear_case_to_plate_gap,
                    "foundation_drop_required_for_2mm_case_clearance_mm": required_plate_drop,
                    "crossshaft_existing_span_mm": current_cross_span,
                    "crossshaft_required_span_mm": required_cross_span,
                    "crossshaft_end_extension_required_each_mm": cross_extension_each,
                    "left_cross_pinion_axial_interval_x_mm": list(lateral_pinion_left_interval),
                    "right_cross_pinion_axial_interval_x_mm": list(lateral_pinion_right_interval),
                    "screw_large_gear_axial_interval_y_mm": list(lateral_large_gear_interval_y),
                    "left_pinion_to_cross_NU204_housing_clearance_mm": left_cross_gap,
                    "right_pinion_to_cross_NU204_housing_clearance_mm": right_cross_gap,
                    "large_screw_gear_to_fixed_7204_cartridge_clearance_mm": lateral_screw_gap,
                    "minimum_screened_clearance_mm": minimum_clearance,
                    "passes_axial_housing_clearance": min(left_cross_gap, right_cross_gap, lateral_screw_gap) > 0,
                    "passes_current_foundation_clearance": gear_case_to_plate_gap >= 0,
                    "requires_crossshaft_extension": cross_extension_each > 0,
                    "required_crossshaft_span_status": "shaft extension is a design change; bearing stations remain unchanged in this first pass",
                }
            else:
                minimum_clearance = min(central_motor_nu_gap, central_cross_fixed_gap, gear_case_to_plate_gap)
                geometry = {
                    "reduction_location": "single central motor-to-crossshaft bevel mesh",
                    "small_pinion_on_motor_input_shaft": True,
                    "large_gear_on_crossshaft": True,
                    "two_lateral_output_bevel_pairs_remain_1to1": True,
                    "central_gear_case_outer_radial_size_mm": gear_case_radial_size,
                    "central_gear_case_bottom_z_mm": gear_case_bottom_z,
                    "central_gear_case_to_current_foundation_top_gap_mm": gear_case_to_plate_gap,
                    "central_pinion_axial_interval_y_mm": list(central_motor_pinion_interval_y),
                    "central_large_gear_axial_interval_x_mm": list(central_cross_large_gear_interval_x),
                    "central_pinion_to_motor_NU204_housing_clearance_mm": central_motor_nu_gap,
                    "central_gear_to_cross_7204_cartridge_clearance_mm": central_cross_fixed_gap,
                    "minimum_screened_clearance_mm": minimum_clearance,
                    "passes_axial_housing_clearance": min(central_motor_nu_gap, central_cross_fixed_gap) > 0,
                    "passes_current_foundation_clearance": gear_case_to_plate_gap >= 0,
                    "requires_motor_NU204_relocation": central_motor_nu_gap < 0,
                }
            results.append({
                "architecture_id": architecture,
                "module_mm": module,
                "teeth_pinion": Z_PINION,
                "teeth_gear": Z_GEAR,
                "ratio": ratio_pair["ratio"],
                "ratio_error_percent_vs_target": (ratio_pair["ratio"] / TARGET_RATIO - 1.0) * 100.0,
                "face_width_mm": ratio_pair["face_width_mm"],
                "pitch_pair_geometry": ratio_pair,
                "geometry_screen": geometry,
                "load_cases": topology_rows,
                "screening_status": "candidate for next CAD only" if geometry["passes_axial_housing_clearance"] and (geometry.get("passes_current_foundation_clearance", False)) else "requires packaging changes before next CAD",
            })

    return {
        "study": "tr24x5_bevel_ratio_architectures_v2",
        "status": "MEAN_PITCH_DIAMETER_STRAIGHT_BEVEL_FORCE_SCREEN_AND_PACKAGING_NOT_ISO10300_AGMA_OR_COMPONENT_SELECTION",
        "sources": {
            "motor_420kg": str(MOTOR_420.relative_to(ROOT)),
            "motor_720kg": str(MOTOR_720.relative_to(ROOT)),
            "bearing_geometry": str(BEARING_META.relative_to(ROOT)),
            "integrated_V2_geometry": str(V2_META.relative_to(ROOT)),
        },
        "assumptions": {
            "target_overall_reduction": TARGET_RATIO,
            "tooth_count_pair": [Z_PINION, Z_GEAR],
            "actual_bevel_ratio": Z_GEAR / Z_PINION,
            "ratio_error_percent": (Z_GEAR / Z_PINION / TARGET_RATIO - 1.0) * 100.0,
            "motor_nominal_speed_rpm": 1500.0,
            "screw_peak_speed_rpm_at_8s": 640.38,
            "motor_peak_speed_rpm_at_47_20": 640.38 * Z_GEAR / Z_PINION,
            "lift_time_s_if_motor_peak_limited_to_1500rpm": 8.0 * (640.38 * Z_GEAR / Z_PINION) / 1500.0,
            "combined_path_efficiency_assumption": ETA_PATH,
            "per_bevel_mesh_efficiency_assumption": ETA_PER_MESH,
            "pressure_angle_deg_assumed": PHI_DEG,
            "tangential_force_method": "Ft = 2*T/dm using the mean pitch diameter dm = d - face_width*sin(pitch_cone_angle), per straight-bevel engineering references",
            "modules_swept_mm": list(MODULES_MM),
            "face_width_rule": "8 mm for both swept modules; below cone distance / 3 in both candidates",
            "approximate_addendum_rule": "outside diameter = module × teeth + 2 × module × cos(pitch-cone angle)",
            "gear_case_radial_clearance_each_side_mm": CLEARANCE_RADIAL_MM,
            "existing_foundation_top_z_mm": foundation_top,
        },
        "load_cases": load_cases,
        "architectures": results,
        "limitations": [
            "The 20/47 straight-bevel pair is an integer-tooth approximation to the target 2.34236 ratio; its actual ratio is 2.35 (+0.326%).",
            "Pitch-cone and outside-diameter calculations are first-pass geometry only; addendum, dedendum, root fillet, profile shift, crowning and mounting distance are not fully specified.",
            "Lewis tooth-root bending is a comparative screen, not ISO 10300 or AGMA 2003 rating. No pitting, scuffing, micropitting, wear, life, material, heat treatment or dynamic factors are included.",
            "The 85% total path efficiency is inherited as an assumption and split equally across two bevel meshes; actual gear efficiencies are not measured.",
            "The load cases are different model envelopes. The 420 kg and 720 kg MuJoCo cases include service factor 2 in pair output torque; the analytical 3.423 Nm per-screw case does not include an additional motor service factor.",
            "Axial gaps are first-order projections of pitch-cone face geometry against existing support housing envelopes. The conical blanks and cases have not been collision-tested as detailed solids.",
            "The two reduced output meshes require the cross-shaft to extend beyond the current 496 mm physical span; this changes shaft bending, torsion, critical speed, support reactions and retention details.",
            "The 2 mm radial-case-to-foundation gap is only a packaging target and is not a tolerance, deflection or fastener-clearance margin.",
            "The NU204 distal screw support minimum-load issue, bearing preload/internal load sharing, lubrication, shaft stress, gearbox stiffness and foundation strength remain unresolved.",
            "No motor/reducer supplier curve, braking analysis, thermal duty, physical prototype or vehicle-lifting validation is included.",
        ],
    }


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_bevel_ratio_architectures_v2.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    flat = []
    for architecture in data["architectures"]:
        geo = architecture["geometry_screen"]
        for load in architecture["load_cases"]:
            flat.append({
                "architecture_id": architecture["architecture_id"],
                "module_mm": architecture["module_mm"],
                "ratio": architecture["ratio"],
                "case_id": load["case_id"],
                "per_screw_output_torque_Nm": load["per_screw_output_torque_Nm"],
                "motor_input_torque_Nm": load["motor_input_torque_Nm_at_peak"],
                "motor_peak_speed_rpm": load["motor_peak_speed_rpm_for_8s_trajectory"],
                "motor_peak_power_W": load["motor_peak_power_W"],
                "reduction_mesh_Ft_N": load["reduction_mesh"]["tangential_tooth_force_N"],
                "reduction_mesh_pinion_Lewis_MPa": load["reduction_mesh"]["Lewis_root_bending_pinion_MPa"],
                "reduction_mesh_gear_Lewis_MPa": load["reduction_mesh"]["Lewis_root_bending_gear_MPa"],
                "reduction_mesh_controlling_Lewis_MPa": load["reduction_mesh"]["Lewis_controlling_member_MPa"],
                "central_1to1_Ft_N": None if load["central_1to1_mesh"] is None else load["central_1to1_mesh"]["tangential_tooth_force_N"],
                "central_1to1_Lewis_MPa": None if load["central_1to1_mesh"] is None else load["central_1to1_mesh"]["Lewis_controlling_member_MPa"],
                "geometry_min_clearance_mm": geo["minimum_screened_clearance_mm"],
                "geometry_pass_axial": geo["passes_axial_housing_clearance"],
                "geometry_pass_foundation": geo.get("passes_current_foundation_clearance", False),
            })
    with (OUT / "bevel_ratio_architecture_loads.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(flat[0]))
        writer.writeheader(); writer.writerows(flat)


def main() -> None:
    data = build()
    write_outputs(data)
    brief = []
    for row in data["architectures"]:
        geo = row["geometry_screen"]
        analytic = next(x for x in row["load_cases"] if x["case_id"] == "analytical_worst_arm")
        mujoco = next(x for x in row["load_cases"] if x["case_id"] == "mujoco_720kg_sf2")
        brief.append({
            "architecture": row["architecture_id"],
            "module": row["module_mm"],
            "ratio": row["ratio"],
            "face_width_mm": row["face_width_mm"],
            "outer_diameter_large_gear_mm": row["pitch_pair_geometry"]["approx_outside_diameter_gear_mm"],
            "analytical_reduction_mesh_Lewis_MPa": analytic["reduction_mesh"]["Lewis_controlling_member_MPa"],
            "analytical_central_1to1_Lewis_MPa": None if analytic["central_1to1_mesh"] is None else analytic["central_1to1_mesh"]["Lewis_controlling_member_MPa"],
            "720kg_motor_torque_Nm": mujoco["motor_input_torque_Nm_at_peak"],
            "motor_peak_speed_rpm": mujoco["motor_peak_speed_rpm_for_8s_trajectory"],
            "minimum_geometric_clearance_mm": geo["minimum_screened_clearance_mm"],
            "passes_axial_clearance": geo["passes_axial_housing_clearance"],
            "passes_foundation_clearance": geo.get("passes_current_foundation_clearance", False),
            "status": row["screening_status"],
        })
    print(json.dumps({"assumptions": data["assumptions"], "candidates": brief, "outputs": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
