#!/usr/bin/env python3
"""Energy and phase screen for the TR24x5 wedge-lift safety-catch integration.

Analytical envelope only: uses the preceding unverified hydraulic model and
an illustrative rack pitch/clearance. Not a dynamic contact or strength model.
"""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE_CASE = "tr24x5_hydraulic_damper_quasisteady_v1"
CASE = "tr24x5_capture_integration_sequence_v1"
SOURCE = ROOT / "simulation/results" / SOURCE_CASE / f"{SOURCE_CASE}.json"
OUT = ROOT / "simulation/results" / CASE
G = 9.81
LOAD_N = 7063.2
LOAD_VERIFIED = False
WEDGE_ANGLE_DEG = 8.0
VERTICAL_LIFT_MM = 40.0
WEDGE_TRAVEL_MM = VERTICAL_LIFT_MM / math.tan(math.radians(WEDGE_ANGLE_DEG))
SCREW_LEAD_MM = 5.0
RACK_PITCH_MM = 8.0
FLANK_CLEARANCE_MM = 0.25
CAPTURE_DROP_MM = RACK_PITCH_MM + FLANK_CLEARANCE_MM
ABSORBER_STROKE_MM = 20.0
PLATEAU_FACTORS = [1.0, 1.25, 1.5]

def capture_row(hydraulic, factor):
    residual_energy = hydraulic["residual_kinetic_energy_J"]
    energy_at_latch = residual_energy + LOAD_N * CAPTURE_DROP_MM / 1000.0
    absorber_stroke_m = ABSORBER_STROKE_MM / 1000.0
    required_mean_force = LOAD_N + energy_at_latch / absorber_stroke_m
    plateau_force = factor * required_mean_force
    net_force = plateau_force - LOAD_N
    stopping_distance = energy_at_latch / net_force
    mass = LOAD_N / G
    initial_speed = hydraulic["residual_velocity_m_s"]
    capture_speed = math.sqrt(initial_speed**2 + 2*G*CAPTURE_DROP_MM/1000.0)
    return {
        "hydraulic_piston_area_mm2": hydraulic["piston_area_mm2"],
        "hydraulic_orifice_diameter_mm": hydraulic["orifice_diameter_mm"],
        "residual_velocity_m_s": initial_speed,
        "residual_kinetic_energy_J": residual_energy,
        "rack_pitch_mm": RACK_PITCH_MM,
        "flank_clearance_mm": FLANK_CLEARANCE_MM,
        "capture_drop_mm": CAPTURE_DROP_MM,
        "absorber_stroke_mm": ABSORBER_STROKE_MM,
        "plateau_factor": factor,
        "load_N": LOAD_N,
        "load_verified": LOAD_VERIFIED,
        "single_catch_takes_full_load": True,
        "energy_at_latch_J": energy_at_latch,
        "speed_at_latch_m_s": capture_speed,
        "required_mean_absorber_force_kN": required_mean_force/1000.0,
        "ideal_constant_force_plateau_kN": plateau_force/1000.0,
        "ideal_stop_distance_mm": stopping_distance*1000.0,
        "stroke_utilization": stopping_distance/absorber_stroke_m,
        "stops_within_stroke": stopping_distance <= absorber_stroke_m*(1+1e-10),
    }

def main():
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert source["load_verified"] is False
    assert len(source["results"]) == 9
    rows = [capture_row(h, f) for h in source["results"] for f in PLATEAU_FACTORS]
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / f"{CASE}.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    worst_energy_case = max(source["results"], key=lambda r:r["residual_kinetic_energy_J"])
    worst = [r for r in rows if r["hydraulic_piston_area_mm2"] == worst_energy_case["piston_area_mm2"]
             and r["hydraulic_orifice_diameter_mm"] == worst_energy_case["orifice_diameter_mm"]]
    ideal_row = next(r for r in worst if r["plateau_factor"] == 1.0)
    recommended_visual_row = next(r for r in worst if r["plateau_factor"] == 1.5)
    summary = {
        "study": CASE,
        "status": "KINEMATIC_AND_ENERGY_ENVELOPE_ONLY_NOT_DYNAMIC_VALIDATION",
        "source_hydraulic_case": SOURCE_CASE,
        "load_N": LOAD_N,
        "load_verified": LOAD_VERIFIED,
        "equivalent_mass_kg": LOAD_N/G,
        "single_catch_fault_case": True,
        "equal_load_sharing_assumed": False,
        "wedge": {
            "angle_deg": WEDGE_ANGLE_DEG,
            "vertical_lift_mm": VERTICAL_LIFT_MM,
            "horizontal_travel_mm": WEDGE_TRAVEL_MM,
            "screw_lead_mm": SCREW_LEAD_MM,
            "ideal_screw_turns_for_full_travel": WEDGE_TRAVEL_MM/SCREW_LEAD_MM,
        },
        "safety_catch": {
            "rack_pitch_mm": RACK_PITCH_MM,
            "flank_clearance_mm": FLANK_CLEARANCE_MM,
            "illustrative_max_capture_drop_mm": CAPTURE_DROP_MM,
            "absorber_stroke_mm": ABSORBER_STROKE_MM,
            "tooth_count_for_40mm_lift_including_end_margins": 8,
            "tooth_pitch_is_selected": False,
        },
        "worst_hydraulic_input": worst_energy_case,
        "worst_energy_cases_by_plateau_factor": worst,
        "energy_balance_case": ideal_row,
        "visual_force_envelope_case": recommended_visual_row,
        "sweep": {"hydraulic_cases": 9, "plateau_factors": PLATEAU_FACTORS, "case_count": len(rows)},
        "phases": [
            {"name":"retracted","frame":1,"carriage_lift_mm":0.0,"catch_carrier_lift_mm":0.0,"wedge_advance_mm":0.0,"absorber_compression_mm":0.0},
            {"name":"full_lift","frame":36,"carriage_lift_mm":40.0,"catch_carrier_lift_mm":40.0,"wedge_advance_mm":WEDGE_TRAVEL_MM,"absorber_compression_mm":0.0},
            {"name":"pawl_capture","frame":60,"carriage_lift_mm":40.0-CAPTURE_DROP_MM,"catch_carrier_lift_mm":40.0-CAPTURE_DROP_MM,"wedge_advance_mm":WEDGE_TRAVEL_MM-CAPTURE_DROP_MM/math.tan(math.radians(WEDGE_ANGLE_DEG)),"absorber_compression_mm":0.0},
            {"name":"absorber_bottomed","frame":96,"carriage_lift_mm":40.0-CAPTURE_DROP_MM-ABSORBER_STROKE_MM,"catch_carrier_lift_mm":40.0-CAPTURE_DROP_MM,"wedge_advance_mm":WEDGE_TRAVEL_MM-CAPTURE_DROP_MM/math.tan(math.radians(WEDGE_ANGLE_DEG)),"absorber_compression_mm":ABSORBER_STROKE_MM},
            {"name":"static_hold","frame":120,"carriage_lift_mm":40.0-CAPTURE_DROP_MM-ABSORBER_STROKE_MM,"catch_carrier_lift_mm":40.0-CAPTURE_DROP_MM,"wedge_advance_mm":WEDGE_TRAVEL_MM-CAPTURE_DROP_MM/math.tan(math.radians(WEDGE_ANGLE_DEG)),"absorber_compression_mm":ABSORBER_STROKE_MM},
        ],
        "interpretation": [
            "During normal lift, the wedge advances 284.6 mm at 8 degrees and raises the roller carriage 40 mm.",
            "The vertical rack-and-pawl carrier follows the carriage during lift; the illustrative pitch is 8 mm.",
            "On drive release, the wedge retreats by the 8.25 mm capture drop divided by tan(8 degrees), then the pawl carrier is held by the rack.",
            "The lift carriage then travels a further 20 mm relative to the held catch carrier, compressing the energy absorber until positive shoulders meet.",
            "After absorber bottom-out, the static path is carriage -> positive stop shoulders -> catch carrier -> pawl -> fixed rack -> support frame; the absorber is not a static lock."
        ],
        "limitations": [
            "The 7,063.2 N load and P/g equivalent mass are unverified hypothetical inputs from the earlier hydraulic screen.",
            "The 8 mm rack pitch and 0.25 mm clearance are illustrative layout values, not selected tooth geometry or guaranteed capture gap.",
            "The absorber is represented by an ideal constant-force envelope; no pressure state, real valve curve, temperature, seal friction, rebound or dynamic force peak is modeled.",
            "The kinematic phase sequence is prescribed motion, not a contact solver, multibody dynamics or a force-validated mechanism simulation.",
            "Lead screw thread form, full threaded length, nut engagement, gearbox, bearings and synchronizing shaft packaging are not validated in this assembly.",
            "No detailed tooth stress, pawl pivot bending, contact fatigue, guide bearing load, end-stop impact, chassis load path, FEA or physical test.",
            "No component selection, manufacturing release, safety qualification or vehicle lifting authorization."
        ],
        "results": rows
    }
    (OUT / f"{CASE}.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"wedge_travel={WEDGE_TRAVEL_MM:.3f}mm; screw_turns={WEDGE_TRAVEL_MM/SCREW_LEAD_MM:.2f}")
    print(f"capture_drop={CAPTURE_DROP_MM:.2f}mm; absorber_stroke={ABSORBER_STROKE_MM:.1f}mm")
    print(f"worst residual energy={worst_energy_case['residual_kinetic_energy_J']:.3f}J")
    for r in worst:
        print(f"factor={r['plateau_factor']:.2f}; E={r['energy_at_latch_J']:.2f}J; "
              f"Fmean={r['required_mean_absorber_force_kN']:.2f}kN; "
              f"plateau={r['ideal_constant_force_plateau_kN']:.2f}kN; "
              f"stop={r['ideal_stop_distance_mm']:.2f}mm")

if __name__ == "__main__":
    main()
