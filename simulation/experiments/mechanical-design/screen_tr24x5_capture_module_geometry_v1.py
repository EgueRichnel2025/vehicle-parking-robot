#!/usr/bin/env python3
"""Preliminary geometry sensitivity for a single-catch module; not a strength design."""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_capture_module_geometry_screen_v1"
SOURCE_CASE = "tr24x5_single_catch_endstop_energy_v1"
SOURCE = ROOT / "simulation/results" / SOURCE_CASE / f"{SOURCE_CASE}.json"
OUT = ROOT / "simulation/results" / CASE
STATIC_LOAD_N = 7063.2
# Upper-envelope reference from the ideal 1.5x dissipative plateau case.
# It is not a measured impact peak or a rated design load.
CAPTURE_REFERENCE_N = 65532.26371103356
WIDTHS_MM = [40.0, 50.0, 60.0, 70.0, 80.0]
ROOT_DEPTHS_MM = [12.0, 16.0, 20.0, 24.0, 28.0]
OVERHANGS_MM = [2.0, 3.0, 4.0, 5.0]
PIN_DIAMETERS_MM = [16.0, 20.0, 24.0, 28.0, 32.0]
EAR_THICKNESSES_MM = [10.0, 12.0, 16.0, 20.0]
SHOE_SIZES_MM = [(40.0, 20.0), (50.0, 25.0), (60.0, 25.0), (80.0, 30.0), (100.0, 40.0)]

def tooth_root(force, width, depth, overhang):
    return {
        "reference_load_N": force,
        "width_mm": width,
        "root_depth_mm": depth,
        "overhang_mm": overhang,
        "root_moment_Nmm": force * overhang,
        "nominal_bending_MPa": 6.0 * force * overhang / (width * depth**2),
        "nominal_rectangular_shear_MPa": 1.5 * force / (width * depth),
    }

def pin_shear(force, diameter):
    area = 2.0 * math.pi * diameter**2 / 4.0
    return {
        "reference_load_N": force,
        "pin_diameter_mm": diameter,
        "ideal_double_shear_area_mm2": area,
        "nominal_average_double_shear_MPa": force / area,
        "pin_bending_checked": False,
    }

def ear_bearing(force, diameter, thickness):
    return {
        "reference_load_N": force,
        "pin_diameter_mm": diameter,
        "ear_thickness_mm": thickness,
        "two_ear_equal_share_nominal_MPa": force / (2.0 * diameter * thickness),
        "single_ear_fault_nominal_MPa": force / (diameter * thickness),
        "equal_sharing_verified": False,
    }

def main():
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    max_case = source["worst_ideal_plateau_case"]
    assert math.isclose(max_case["ideal_constant_force_plateau_kN"] * 1000.0,
                        CAPTURE_REFERENCE_N, rel_tol=1e-10)
    roots = [tooth_root(CAPTURE_REFERENCE_N, b, h, e)
             for b in WIDTHS_MM for h in ROOT_DEPTHS_MM for e in OVERHANGS_MM]
    pins = [pin_shear(CAPTURE_REFERENCE_N, d) for d in PIN_DIAMETERS_MM]
    ears = [ear_bearing(CAPTURE_REFERENCE_N, d, t)
            for d in PIN_DIAMETERS_MM for t in EAR_THICKNESSES_MM]
    shoes = [{
        "reference_load_N": CAPTURE_REFERENCE_N,
        "shoe_width_mm": w, "shoe_length_mm": l,
        "projected_area_mm2": w*l,
        "nominal_average_projected_pressure_MPa": CAPTURE_REFERENCE_N/(w*l),
        "uniform_contact_assumed": True,
    } for w,l in SHOE_SIZES_MM]
    # Visual envelope candidate only, chosen to link the geometry study to a Blender mock-up.
    visual_candidate = {
        "tooth_width_mm": 60.0, "tooth_root_depth_mm": 20.0, "tooth_overhang_mm": 3.0,
        "pivot_pin_diameter_mm": 24.0, "clevis_ear_thickness_mm": 12.0,
        "contact_shoe_mm": [60.0, 25.0],
    }
    visual_root = tooth_root(CAPTURE_REFERENCE_N, visual_candidate["tooth_width_mm"],
                             visual_candidate["tooth_root_depth_mm"], visual_candidate["tooth_overhang_mm"])
    visual_pin = pin_shear(CAPTURE_REFERENCE_N, visual_candidate["pivot_pin_diameter_mm"])
    visual_ear = ear_bearing(CAPTURE_REFERENCE_N, visual_candidate["pivot_pin_diameter_mm"],
                             visual_candidate["clevis_ear_thickness_mm"])
    visual_shoe = next(row for row in shoes if row["shoe_width_mm"] == 60 and row["shoe_length_mm"] == 25)
    rows = []
    rows.extend({"subassembly":"tooth_root", **r} for r in roots)
    rows.extend({"subassembly":"pivot_pin", **r} for r in pins)
    rows.extend({"subassembly":"clevis_ear", **r} for r in ears)
    rows.extend({"subassembly":"contact_shoe", **r} for r in shoes)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / f"{CASE}.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=sorted({k for row in rows for k in row}))
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "study": CASE,
        "status": "PRELIMINARY_GEOMETRY_SENSITIVITY_ONLY_NO_COMPONENT_SELECTED",
        "source_energy_screen": SOURCE_CASE,
        "static_load_N": STATIC_LOAD_N,
        "capture_reference_force_N": CAPTURE_REFERENCE_N,
        "capture_reference_definition": "largest ideal constant-force plateau in 324-case energy screen; not a measured or rated impact peak",
        "load_verified": False,
        "single_catch_takes_full_reference_force": True,
        "equal_load_sharing_assumed": False,
        "method": {
            "tooth_root_bending": "sigma = 6 F e / (b h^2), rectangular cantilever approximation",
            "tooth_root_shear": "tau_max = 1.5 F / (b h)",
            "pivot_pin_shear": "F divided by two ideal equal shear planes; pin bending not included",
            "clevis_bearing": "projected area; both equal-ear sharing and one-ear fault shown",
            "shoe_pressure": "uniform projected pressure; actual contact patch is not represented",
        },
        "sweep": {
            "tooth_widths_mm": WIDTHS_MM, "tooth_root_depths_mm": ROOT_DEPTHS_MM,
            "tooth_overhangs_mm": OVERHANGS_MM, "pin_diameters_mm": PIN_DIAMETERS_MM,
            "ear_thicknesses_mm": EAR_THICKNESSES_MM, "shoe_sizes_mm": SHOE_SIZES_MM,
            "tooth_root_case_count": len(roots), "pin_case_count": len(pins),
            "clevis_case_count": len(ears), "shoe_case_count": len(shoes),
        },
        "visualization_envelope_candidate_not_selected": visual_candidate,
        "visualization_candidate_screen": {
            "tooth_root": visual_root, "pivot_pin": visual_pin,
            "clevis_ear": visual_ear, "contact_shoe": visual_shoe,
        },
        "extremes": {
            "minimum_root_bending_case": min(roots, key=lambda r:r["nominal_bending_MPa"]),
            "maximum_root_bending_case": max(roots, key=lambda r:r["nominal_bending_MPa"]),
            "minimum_pin_shear_case": min(pins, key=lambda r:r["nominal_average_double_shear_MPa"]),
            "maximum_single_ear_bearing_case": max(ears, key=lambda r:r["single_ear_fault_nominal_MPa"]),
            "minimum_shoe_pressure_case": min(shoes, key=lambda r:r["nominal_average_projected_pressure_MPa"]),
        },
        "limitations": [
            "The reference force is an idealized plateau from an energy-balance screen, not a real dynamic peak, measured load, or rated design load.",
            "The 7,063.2 N static load and 720 kg equivalent mass remain unverified assumptions.",
            "All formulae are elementary nominal screens; stress concentrations, plasticity, contact nonlinearity and fatigue are absent.",
            "Pin bending, pin-hole clearance, ear tear-out, net section, prying, welds, fasteners, support flexibility and chassis response are not checked.",
            "Equal load sharing between clevis ears is not guaranteed; a single-ear arithmetic fault case is displayed but not a full fault simulation.",
            "No material, allowable stress, factor of safety, heat treatment or manufacturing process is selected.",
            "No FEA, physical test, independent review, safety qualification, manufacturing or vehicle lifting authorization."
        ],
        "results": {"tooth_roots": roots, "pins": pins, "clevis_ears": ears, "shoes": shoes},
    }
    (OUT / f"{CASE}.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"reference={CAPTURE_REFERENCE_N/1000:.3f}kN; roots={len(roots)} pins={len(pins)} ears={len(ears)} shoes={len(shoes)}")
    print("visualization candidate:", json.dumps(summary["visualization_candidate_screen"], sort_keys=True))
    print("min root bending:", json.dumps(summary["extremes"]["minimum_root_bending_case"], sort_keys=True))
    print("max single-ear bearing:", json.dumps(summary["extremes"]["maximum_single_ear_bearing_case"], sort_keys=True))

if __name__ == "__main__":
    main()
