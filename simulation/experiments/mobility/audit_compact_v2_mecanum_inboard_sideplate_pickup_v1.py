#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen the existing Mecanum side plate as a pickup for the enlarged pin bore."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.simulation.mecanum_inboard_sideplate_pickup import InboardSidePlatePickupScenario

SOURCE = ROOT / "simulation/results/compact_v2_mecanum_roller_support_architectures_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_inboard_sideplate_pickup_v1.json"


def main() -> None:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    geometry = source["wheel_geometry"]
    scenario = InboardSidePlatePickupScenario(
        roller_centreline_radius_mm=float(geometry["roller_centreline_radius_mm"]),
        side_plate_centre_y_mm=float(geometry["side_plate_centre_y_mm"]),
        side_plate_outer_radius_mm=float(geometry["side_plate_outer_radius_mm"]),
        tread_envelope_radius_mm=44.2,
    )
    values = scenario.as_report()
    passed = scenario.existing_outer_ligament_mm >= scenario.minimum_outer_ligament_mm
    new_bore_passed = scenario.existing_plate_passes_new_bore_screen
    status = (
        "EXISTING_SIDEPLATE_PASSES_SCREEN_FOR_ENLARGED_BORE"
        if new_bore_passed
        else "EXISTING_SIDEPLATE_FAILS_3MM_OUTER_LIGAMENT_SCREEN_FOR_ENLARGED_BORE"
    )
    report = {
        "audit": "compact_v2_mecanum_inboard_sideplate_pickup_v1",
        "status": status,
        "source_study": str(SOURCE.relative_to(ROOT)),
        "screening_basis": {
            "minimum_outer_ligament_mm": scenario.minimum_outer_ligament_mm,
            "existing_3p2mm_hole_passes_minimum_ligament_screen": passed,
            "redesigned_8p0885mm_bore_passes_minimum_ligament_screen": new_bore_passed,
            "screen_is_geometry_only_not_strength": True,
        },
        "geometry": values,
        "engineering_interpretation": [
            "The existing 3.2 mm axle hole retains approximately the 3 mm geometric outer-ligament screen.",
            "The 8.0885 mm redesign bore reduces the outer ligament below the same geometric screen.",
            "Growing the circular side plate enough to recover a 3 mm ligament would exceed the nominal 44.2 mm tread envelope.",
            "Moving only the plate hole inward would no longer align it with the straight roller axle; an offset pickup or independent carrier topology would be required.",
        ],
        "limitations": [
            "The 3 mm ligament is a geometric screening threshold carried forward from earlier packaging work; it is not a material allowable or strength criterion.",
            "No stress concentration, plate bending, bearing load, fatigue, bolt group, weld group, fastener preload, contact or nonlinear structural analysis is included.",
            "No local boss, offset lug, separate spider or carrier is modelled in this audit.",
            "No roller axis relocation is proposed or authorized.",
        ],
        "authorizations": {
            "roller_axis_relocation_authorized": False,
            "carrier_load_path_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
