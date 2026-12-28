#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recompute torque-only D2 Mecanum shear-key demand on the latest temporary geometry."""
from __future__ import annotations
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TORQUE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1.json"
BASE_KEY_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
FILLET_BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3.json"
FILLET_VALIDATION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3_validation.json"
TRANSITION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_relief_transition_mechanical_geometry_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_d2_integral_shear_key_structural_demand_v1.json"
MISSION_CSV = ROOT / "simulation/results/hardware_runtime_closed_loop_v1.csv"

TORQUE_MULTIPLIERS = (1.0, 1.5, 2.0)
ENGAGED_KEY_COUNTS = (1, 2, 4, 9)
D2_CASE = {
    "dimension_state_id": "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO",
    "male_radial_delta_mm": 0.15,
    "male_tangential_delta_mm": 0.15,
    "male_projection_delta_mm": 0.10,
    "female_radial_delta_mm": -0.15,
    "female_tangential_delta_mm": -0.15,
    "female_depth_delta_mm": -0.10,
}
TRANSITION_PARAMETER_MM = 0.190


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def extract_reversals(values: list[float], zero_tolerance: float = 1e-8) -> list[float]:
    """Return turning points after removing numerical zero noise and plateaus."""
    compact = []
    for value in values:
        value = 0.0 if abs(value) < zero_tolerance else float(value)
        if not compact or abs(value - compact[-1]) > 1e-12:
            compact.append(value)
    if len(compact) <= 2:
        return compact
    result = [compact[0]]
    for index in range(1, len(compact) - 1):
        before = compact[index] - compact[index - 1]
        after = compact[index + 1] - compact[index]
        if before * after < 0:
            result.append(compact[index])
    result.append(compact[-1])
    return result


def rainflow_four_point(values: list[float]) -> list[dict]:
    """Four-point rainflow count; residual ranges are half cycles."""
    stack: list[float] = []
    cycles: list[dict] = []
    for point in extract_reversals(values):
        stack.append(point)
        while len(stack) >= 3:
            newer_range = abs(stack[-1] - stack[-2])
            older_range = abs(stack[-2] - stack[-3])
            if newer_range < older_range:
                break
            mean = (stack[-2] + stack[-3]) / 2.0
            if len(stack) == 3:
                cycles.append({"range": older_range, "mean": mean, "count": 0.5})
                stack.pop(0)
            else:
                cycles.append({"range": older_range, "mean": mean, "count": 1.0})
                last = stack.pop()
                stack.pop()
                stack.pop()
                stack.append(last)
    for left, right in zip(stack, stack[1:]):
        cycles.append({"range": abs(right - left), "mean": (left + right) / 2.0, "count": 0.5})
    return cycles


def mission_torque_spectrum(geometry: dict) -> dict:
    """Extract one nominal mission's recorded wheel torque and convert cycle ranges to section proxies."""
    wheel_names = (
        "front_platform_W1", "front_platform_W2", "front_platform_W3", "front_platform_W4",
        "rear_platform_W1", "rear_platform_W2", "rear_platform_W3", "rear_platform_W4",
    )
    with MISSION_CSV.open(newline="", encoding="utf-8") as stream:
        rows = [row for row in csv.DictReader(stream) if row["case"] == "nominal_full_closed_loop_mission"]
    if not rows:
        raise RuntimeError("Nominal mission time-series rows are missing")
    output = {}
    for wheel in wheel_names:
        field = wheel + "_output_torque_nm"
        samples = [(float(row["time_s"]), float(row[field]), row["mission_phase"]) for row in rows if row.get(field, "").strip()]
        if len(samples) < 3:
            raise RuntimeError(f"Insufficient wheel torque time-series samples for {wheel}")
        times = [item[0] for item in samples]
        values = [item[1] for item in samples]
        intervals = [b - a for a, b in zip(times, times[1:])]
        if max(intervals) - min(intervals) > 1e-9:
            raise RuntimeError(f"Nonuniform sample interval in active torque segment for {wheel}")
        cycles = rainflow_four_point(values)
        cycle_bins = {"<0.05": 0.0, "0.05-0.10": 0.0, "0.10-0.25": 0.0, "0.25-0.50": 0.0, "0.50-1.00": 0.0, "1.00-2.00": 0.0, ">=2.00": 0.0}
        for cycle in cycles:
            value = cycle["range"]
            if value < 0.05: bucket = "<0.05"
            elif value < 0.10: bucket = "0.05-0.10"
            elif value < 0.25: bucket = "0.10-0.25"
            elif value < 0.50: bucket = "0.25-0.50"
            elif value < 1.00: bucket = "0.50-1.00"
            elif value < 2.00: bucket = "1.00-2.00"
            else: bucket = ">=2.00"
            cycle_bins[bucket] += cycle["count"]
            force_range = value * 1000.0 / geometry["key_pitch_radius_mm"]
            cycle["one_key_nominal_force_range_n"] = force_range
            cycle["one_key_average_flank_pressure_range_mpa"] = force_range / geometry["projected_flank_bearing_area_mm2"]
            cycle["one_key_nominal_root_shear_range_mpa"] = force_range / geometry["root_shear_area_mm2"]
            cycle["one_key_nominal_root_bending_range_uniform_flank_mpa"] = (
                force_range * geometry["uniform_flank_pressure_centroid_from_root_mm"]
                / geometry["rectangular_root_section_modulus_mm3"]
            )
        output[wheel] = {
            "sample_count": len(samples),
            "sample_interval_s": statistics.median(intervals),
            "recorded_active_segment_start_s": times[0],
            "recorded_active_segment_end_s": times[-1],
            "recorded_active_segment_duration_s": times[-1] - times[0],
            "mission_phases_with_torque_samples": sorted(set(item[2] for item in samples)),
            "minimum_torque_nm": min(0.0 if abs(value) < 1e-8 else value for value in values),
            "maximum_torque_nm": max(values),
            "torque_sign_reversals": sum(1 for left, right in zip(values, values[1:]) if left * right < 0),
            "mean_torque_nm": statistics.mean(values),
            "rms_torque_nm": math.sqrt(statistics.mean(value * value for value in values)),
            "turning_point_count_after_zero_noise_cleanup": len(extract_reversals(values)),
            "rainflow_cycle_count_equivalent": sum(item["count"] for item in cycles),
            "rainflow_full_cycles": sum(item["count"] == 1.0 for item in cycles),
            "rainflow_half_cycles": sum(item["count"] == 0.5 for item in cycles),
            "rainflow_range_histogram_equivalent_cycles": cycle_bins,
            "rainflow_cycles": cycles,
        }
    return {
        "status": "ONE_SIMULATED_NOMINAL_MISSION_SPECTRUM_EXTRACTED_NOT_LIFE_PREDICTION",
        "source_csv": str(MISSION_CSV.relative_to(ROOT)),
        "source_csv_sha256": sha256(MISSION_CSV),
        "mission": "nominal_full_closed_loop_mission",
        "full_mission_logged_rows": len(rows),
        "full_mission_start_time_s": float(rows[0]["time_s"]),
        "full_mission_end_time_s": float(rows[-1]["time_s"]),
        "full_mission_row_interval_s": 0.02,
        "torque_channels_are_sparse": True,
        "interpretation": "Torque-channel entries are only recorded in the active drive segment (TRANSPORT). Blank values in other phases are not replaced with zero. This is one synthetic software mission, not a measured hardware duty cycle or lifetime spectrum.",
        "wheels": output,
    }


def make_case(torque_nm: float, multiplier: float, engaged: int, geometry: dict) -> dict:
    force_n = torque_nm * multiplier * 1000.0 / (engaged * geometry["key_pitch_radius_mm"])
    bearing_pressure = force_n / geometry["projected_flank_bearing_area_mm2"]
    root_shear = force_n / geometry["root_shear_area_mm2"]
    distributed_moment = force_n * geometry["uniform_flank_pressure_centroid_from_root_mm"]
    distributed_bending = distributed_moment / geometry["rectangular_root_section_modulus_mm3"]
    tip_moment = force_n * geometry["male_projection_mm"]
    tip_bending = tip_moment / geometry["rectangular_root_section_modulus_mm3"]
    vm_distributed = math.sqrt(distributed_bending**2 + 3.0 * root_shear**2)
    vm_tip = math.sqrt(tip_bending**2 + 3.0 * root_shear**2)
    return {
        "torque_multiplier": multiplier,
        "applied_wheel_output_torque_nm": torque_nm * multiplier,
        "keys_assumed_engaged": engaged,
        "equal_share_assumption": True,
        "tangential_force_per_key_n": force_n,
        "average_projected_flank_pressure_mpa": bearing_pressure,
        "average_root_direct_shear_mpa": root_shear,
        "root_bending_moment_uniform_flank_nmm": distributed_moment,
        "nominal_root_bending_stress_uniform_flank_mpa": distributed_bending,
        "root_bending_moment_tip_edge_bound_nmm": tip_moment,
        "nominal_root_bending_stress_tip_edge_bound_mpa": tip_bending,
        "nominal_root_von_mises_uniform_flank_mpa": vm_distributed,
        "nominal_root_von_mises_tip_edge_bound_mpa": vm_tip,
        "local_peak_stress_mpa": None,
        "interpretation": "Torque-only nominal section-demand proxies. Equal key sharing is hypothetical; uniform flank pressure is an average-area assumption. The tip-edge moment is a lever-arm bound, not a predicted contact distribution. These are not local peak stresses or capacities.",
    }


def main() -> None:
    torque_data = read_json(TORQUE_REPORT)
    base_key = read_json(BASE_KEY_REPORT)
    fillet_build = read_json(FILLET_BUILD_REPORT)
    fillet_validation = read_json(FILLET_VALIDATION_REPORT)
    transition = read_json(TRANSITION_REPORT)

    if fillet_validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_ONLY":
        raise RuntimeError("Latest R0.175 candidate has not passed its independent geometry reopen validation")
    if transition.get("status") != "D2_RELIEF_TRANSITION_GEOMETRIC_SUPPORT_SCREEN_COMPLETE_NOT_STRUCTURAL":
        raise RuntimeError("D2/P0 relief transition geometry audit is missing or has an unexpected status")
    if transition.get("source_scene_unchanged") is not True:
        raise RuntimeError("The D2 geometry audit did not preserve its source scene")

    torque_input = torque_data["torque_input"]
    wheel_torques = torque_input["per_wheel_peak_torque_nm"]
    mission_torque_nm = max(float(value) for value in wheel_torques.values())
    if abs(mission_torque_nm - float(torque_input["screening_torque_nm_used_for_all_groups"])) > 1e-10:
        raise RuntimeError("Torque input does not match the upstream per-wheel mission peaks")

    base_geo = base_key["geometry"]
    fillet_geo = fillet_build["geometry"]
    d2_geo = transition["geometry"]
    summary = transition["summary_by_transition"][str(TRANSITION_PARAMETER_MM)]

    radial_length = float(base_geo["key_radial_length_mm"]) + D2_CASE["male_radial_delta_mm"]
    tangential_width = float(base_geo["key_tangential_width_mm"]) + D2_CASE["male_tangential_delta_mm"]
    projection = float(base_geo["key_projection_into_side_plate_mm"]) + D2_CASE["male_projection_delta_mm"]
    female_radial = float(base_geo["mortise_radial_length_mm"]) + D2_CASE["female_radial_delta_mm"]
    female_tangential = float(base_geo["mortise_tangential_width_mm"]) + D2_CASE["female_tangential_delta_mm"]
    female_depth = float(base_geo["mortise_depth_mm"]) + D2_CASE["female_depth_delta_mm"]
    pitch_radius = float(base_geo["key_pitch_radius_mm"])
    total_keys = int(base_key["counts"]["keys_per_interface"])
    q_start = float(summary["actual_fill_start_q_mm"])
    straight_engagement = projection - q_start

    if abs(radial_length - female_radial) > 1e-9 or abs(tangential_width - female_tangential) > 1e-9:
        raise RuntimeError("D2 zero-clearance male/female section dimensions do not match")
    if straight_engagement <= 0 or abs(female_depth - projection) > 1e-9:
        raise RuntimeError("D2 engagement depth is inconsistent with the current projection/female depth")
    if d2_geo["D2_straight_slot_mm"] != [radial_length, tangential_width]:
        raise RuntimeError("D2 transition report does not match the reconstructed male dimensions")

    bearing_area = radial_length * straight_engagement
    root_shear_area = radial_length * tangential_width
    section_modulus = radial_length * tangential_width**2 / 6.0
    centroid = (q_start + projection) / 2.0
    geometry = {
        "source_base_geometry_candidate": base_key["audit"],
        "latest_root_fillet_candidate": fillet_build["audit"],
        "dimension_state": D2_CASE["dimension_state_id"],
        "relief_transition_parameter_mm": TRANSITION_PARAMETER_MM,
        "actual_fill_start_q_mm": q_start,
        "key_pitch_radius_mm": pitch_radius,
        "key_count_per_interface": total_keys,
        "key_radial_length_mm": radial_length,
        "key_tangential_width_mm": tangential_width,
        "male_projection_mm": projection,
        "female_main_mortise_radial_length_mm": female_radial,
        "female_main_mortise_tangential_width_mm": female_tangential,
        "female_main_mortise_depth_mm": female_depth,
        "straight_flank_engagement_below_fill_transition_mm": straight_engagement,
        "nominal_side_clearance_per_side_mm": 0.0,
        "projected_flank_bearing_area_mm2": bearing_area,
        "root_shear_area_mm2": root_shear_area,
        "rectangular_root_section_modulus_mm3": section_modulus,
        "uniform_flank_pressure_centroid_from_root_mm": centroid,
        "tip_edge_lever_arm_mm": projection,
        "source_root_fillet_radius_mm": float(fillet_geo["root_fillet_radius_mm"]),
        "source_root_fillet_segments": int(fillet_geo["root_fillet_segments"]),
        "note_on_d2_geometry": "D2 is an in-memory anisotropic scaling of the validated R0.175 source coupon (male +0.15 mm radial/tangential and +0.10 mm axial projection); it is not a separately saved or structurally qualified CAD candidate. The source polygon mesh fillet is scaled with the coupon; local curvature and stress concentration are not established by this section model.",
    }

    scenarios = []
    for multiplier in TORQUE_MULTIPLIERS:
        rows = [make_case(mission_torque_nm, multiplier, engaged, geometry) for engaged in ENGAGED_KEY_COUNTS if engaged <= total_keys]
        for row in rows:
            reconstructed = row["tangential_force_per_key_n"] * row["keys_assumed_engaged"] * pitch_radius
            expected = row["applied_wheel_output_torque_nm"] * 1000.0
            if abs(reconstructed - expected) > 1e-8:
                raise RuntimeError("Per-key forces do not satisfy torque equilibrium")
        scenarios.append({
            "torque_multiplier": multiplier,
            "applied_wheel_output_torque_nm": mission_torque_nm * multiplier,
            "assumed_key_engagement_cases": rows,
        })

    per_wheel = []
    for wheel, torque in sorted(wheel_torques.items()):
        per_wheel.append({
            "wheel": wheel,
            "nominal_mission_peak_wheel_output_torque_nm": float(torque),
            "one_key_force_n": float(torque) * 1000.0 / pitch_radius,
            "one_key_average_projected_flank_pressure_mpa": float(torque) * 1000.0 / pitch_radius / bearing_area,
            "nine_key_equal_share_force_n": float(torque) * 1000.0 / (total_keys * pitch_radius),
            "nine_key_equal_share_average_projected_flank_pressure_mpa": float(torque) * 1000.0 / (total_keys * pitch_radius) / bearing_area,
        })

    vertical_context = torque_data.get("vehicle_load_context", {})
    report = {
        "audit": "compact_v2_mecanum_d2_integral_shear_key_structural_demand_v1",
        "status": "D2_TORQUE_ONLY_STRUCTURAL_DEMAND_SCREEN_COMPLETE_NOT_CAPACITY",
        "sources": {
            "wheel_torque_and_load_context": str(TORQUE_REPORT.relative_to(ROOT)),
            "wheel_torque_mission_source": str(Path("simulation/results/hardware_runtime_closed_loop_v1.json")),
            "base_integral_key_geometry": str(BASE_KEY_REPORT.relative_to(ROOT)),
            "root_fillet_candidate_geometry": str(FILLET_BUILD_REPORT.relative_to(ROOT)),
            "root_fillet_independent_validation": str(FILLET_VALIDATION_REPORT.relative_to(ROOT)),
            "D2_transition_geometry": str(TRANSITION_REPORT.relative_to(ROOT)),
            "nominal_mission_torque_time_series": str(MISSION_CSV.relative_to(ROOT)),
        },
        "source_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in (TORQUE_REPORT, BASE_KEY_REPORT, FILLET_BUILD_REPORT, FILLET_VALIDATION_REPORT, TRANSITION_REPORT)},
        "baseline_torque": {
            "nominal_mission_peak_wheel_output_torque_nm": mission_torque_nm,
            "per_wheel_peak_torque_nm": {k: float(v) for k, v in wheel_torques.items()},
            "wheel_output_torque_limit_configured": bool(torque_input["wheel_output_torque_limit_configured"]),
            "configured_wheel_output_torque_limit_nm": torque_input.get("configured_wheel_output_torque_limit_nm"),
            "interpretation": "Maximum simulated closed-loop mission traction-demand torque only. It is not a rated, stall, current-limited, transient or verified upper-bound torque. The same full wheel torque is applied to one key-interface group as a conservative load-path placeholder; no split between two sides or faces is credited.",
        },
        "geometry": geometry,
        "method": {
            "torque_equilibrium": "T_wheel = n_engaged * F_key * r_pitch",
            "per_key_force": "F_key = T_wheel / (n_engaged * r_pitch)",
            "average_projected_flank_pressure": "p_avg = F_key / (key_radial_length * straight_flank_engagement)",
            "average_root_direct_shear": "tau_avg = F_key / (key_radial_length * key_tangential_width)",
            "rectangular_root_bending": "sigma_b = F_key * lever_arm / (key_radial_length * key_tangential_width^2 / 6)",
            "uniform_flank_pressure_centroid": "lever_arm = (q_fill_start + male_projection) / 2",
            "tip_edge_bound": "lever_arm = male_projection",
            "nominal_combined_vm_proxy": "sqrt(sigma_b^2 + 3*tau_avg^2); section-average only, not local stress",
            "units": "N, mm, N/mm² = MPa, N·mm",
        },
        "scenario_axes": {
            "torque_multipliers": list(TORQUE_MULTIPLIERS),
            "engaged_key_counts": list(ENGAGED_KEY_COUNTS),
            "equal_sharing_within_each_assumed_engagement_count": True,
            "multipliers_are_not_safety_factors": True,
            "warning": "The number of engaged keys and equal sharing are sensitivity assumptions. The zero nominal side clearance does not establish simultaneous contact; real load sharing needs tolerance-aware nonlinear contact and compliance.",
        },
        "per_wheel_nominal_demand": per_wheel,
        "mission_torque_spectrum": mission_torque_spectrum(geometry),
        "scenarios": scenarios,
        "vertical_and_multiaxial_load_context": {
            "front_platform_wheel_normal_load_n": vertical_context.get("front_platform_wheel_normal_load_n"),
            "rear_platform_wheel_normal_load_n": vertical_context.get("rear_platform_wheel_normal_load_n"),
            "front_normal_load_status": "Provisional reaction from the synthetic vehicle-support model; not yet mapped through roller, pin, bearing, side plate and shear-key load path.",
            "rear_normal_load_status": "Provisional reaction from the synthetic vehicle-support model; not yet mapped through roller, pin, bearing, side plate and shear-key load path.",
            "vertical_load_allocated_to_keys": False,
            "lateral_force_allocated_to_keys": False,
            "bending_prying_load_allocated_to_keys": False,
            "combined_load_case_available": False,
        },
        "fatigue_status": {
            "one_synthetic_nominal_mission_torque_history_available": True,
            "one_mission_rainflow_count_extracted": True,
            "full_service_torque_spectrum_available": False,
            "cycle_count_for_design_life_known": False,
            "reversals_and_impact_spectrum_defined": False,
            "material_s_n_or_strain_life_data_selected": False,
            "mean_stress_correction_selected": False,
            "local_stress_concentration_factor_known": False,
            "fatigue_life_cycles": None,
            "fatigue_damage_or_life_prediction": None,
            "fatigue_life_status": "ONE_MISSION_SPECTRUM_ONLY_LIFE_NOT_CALCULABLE_INPUTS_MISSING",
        },
        "material_status": {
            "material_selected": False,
            "alloy_or_grade": None,
            "temper_or_heat_treatment": None,
            "manufacturing_process": None,
            "material_allowables": None,
            "yield_strength_mpa": None,
            "ultimate_strength_mpa": None,
            "shear_allowable_mpa": None,
            "bearing_allowable_mpa": None,
            "fatigue_data": None,
        },
        "required_inputs_before_strength_or_fatigue": [
            {"input": "Verified wheel-output torque envelope", "needed_data": "Continuous, peak, stall, regenerative and current-limited torque; gear ratio/efficiency; controller limits and transient duration.", "priority": "CRITICAL", "current_status": "Only simulated mission demand is available; no configured wheel torque limit."},
            {"input": "Physical torque load path", "needed_data": "Determine which side/interface carries torque, any opposite-face sharing, preload/friction contribution and the reaction into carrier/spindle/bearings.", "priority": "CRITICAL", "current_status": "Full torque per interface is a conservative placeholder, not a verified load path."},
            {"input": "Tolerance and contact sequence", "needed_data": "Measured/controlled key and mortise sizes, position, orientation, runout, flatness, thermal fit and elastic compliance; determine real engaged-key count and edge contact.", "priority": "CRITICAL", "current_status": "D2 has zero nominal straight-side clearance; equal key engagement is unproved."},
            {"input": "Material and process", "needed_data": "Certified alloy/grade, temper/heat treatment, stock/build orientation, surface condition, hardness, yield/ultimate/shear/bearing allowables and batch variability.", "priority": "CRITICAL", "current_status": "No material or manufacturing process selected."},
            {"input": "Combined wheel loads", "needed_data": "Resolved tangential/radial roller forces, vertical reaction transfer, lateral force, overturning moment, bearing reactions and shock cases.", "priority": "CRITICAL", "current_status": "Provisional front/rear normal loads exist but are not allocated to the key interface."},
            {"input": "Duty and fatigue spectrum", "needed_data": "Required design life, starts/stops, torque reversals, transient overloads, dwell, cycle rate and mission histogram.", "priority": "HIGH", "current_status": "No cycle spectrum or target life."},
            {"input": "Tribology and environment", "needed_data": "Lubrication/contamination, corrosion, wear pair, temperature range and allowable backlash growth.", "priority": "HIGH", "current_status": "Not specified."},
        ],
        "next_analysis_gate": [
            "Freeze a physical load path and the side-to-side torque allocation.",
            "Obtain a verified wheel-drive torque envelope and multiaxial wheel contact resultants.",
            "Select material/process and certified strength and fatigue data.",
            "Build a 3D nonlinear contact FEA of the actual filleted key/mortise pair with contact, friction and tolerance cases; converge root and flank-edge meshes.",
            "Correlate the model with a representative instrumented torsion/contact test before making any structural release decision.",
        ],
        "limitations": [
            "This report recomputes only torque-induced per-key demand; it is not a complete combined load case.",
            "Average projected flank pressure is not a Hertz pressure or a resolved nonlinear contact pressure.",
            "Root shear, bending and von Mises values are nominal section proxies; the true fillet stress concentration and local peaks are unknown.",
            "The D2 geometry is a temporary anisotropically transformed coupon, not a separately released saved CAD design.",
            "No load-sharing, side-to-side distribution, tolerance stack, friction, preload, contact nonlinearity, wear or impact is solved.",
            "The rainflow output covers one synthetic nominal mission's sparse recorded drive segment only; it is not a service-life spectrum and does not establish fatigue damage or life.",
            "No material, allowable, factor of safety, strength capacity, fatigue life or design life is established.",
            "No structural, manufacturing or loaded-operation release is authorized.",
        ],
        "authorizations": {
            "source_torque_traceable": True,
            "D2_geometry_reconciled_to_source_reports": True,
            "torque_equilibrium_verified": True,
            "per_key_demand_sensitivity_completed": True,
            "local_contact_pressure_validated": False,
            "root_local_stress_validated": False,
            "material_allowables_selected": False,
            "fatigue_validated": False,
            "joint_strength_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    one_key = scenarios[-1]["assumed_key_engagement_cases"][0]
    nine_keys = scenarios[-1]["assumed_key_engagement_cases"][-1]
    print(f"D2: {radial_length:.3f} x {tangential_width:.3f} x {projection:.3f} mm; q_start={q_start:.3f} mm; bearing area={bearing_area:.4f} mm2")
    print(f"2x torque one-key: F={one_key['tangential_force_per_key_n']:.3f} N, p_avg={one_key['average_projected_flank_pressure_mpa']:.3f} MPa, tau_avg={one_key['average_root_direct_shear_mpa']:.3f} MPa, sigma_b={one_key['nominal_root_bending_stress_uniform_flank_mpa']:.3f} MPa, tip-bound sigma_b={one_key['nominal_root_bending_stress_tip_edge_bound_mpa']:.3f} MPa")
    print(f"2x torque nine-key equal share: F={nine_keys['tangential_force_per_key_n']:.3f} N, p_avg={nine_keys['average_projected_flank_pressure_mpa']:.3f} MPa")


if __name__ == "__main__":
    main()
