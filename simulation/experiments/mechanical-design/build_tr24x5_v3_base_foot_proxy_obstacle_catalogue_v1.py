#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export proxy-only AABB reference envelopes from the TR24x5 V3 CAD manifest."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1"
OUT_JSON = OUT_DIR / "tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1.json"
OUT_CSV = OUT_DIR / "tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1.csv"


def finite_vector(values: Any, label: str) -> list[float]:
    if not isinstance(values, list) or len(values) != 3:
        raise ValueError(f"{label} must be a 3-element vector")
    result = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise ValueError(f"{label} contains a non-finite or non-numeric value")
        result.append(float(value))
    return result


def envelope_record(item: dict[str, Any], category: str) -> dict[str, Any]:
    identifier = item.get("member_id")
    centre = finite_vector(item.get("centre_portal_xyz_mm"), f"{identifier}.centre")
    dimensions = finite_vector(item.get("envelope_dimensions_xyz_mm"), f"{identifier}.dimensions")
    if any(value <= 0 for value in dimensions):
        raise ValueError(f"{identifier} envelope dimensions must be positive")
    half = [value / 2.0 for value in dimensions]
    bounds_min = [centre[i] - half[i] for i in range(3)]
    bounds_max = [centre[i] + half[i] for i in range(3)]
    return {
        "id": identifier,
        "category": category,
        "member_group": item.get("member_group", category),
        "geometry_authority": "SCHEMATIC_PROXY_ONLY",
        "centre_portal_xyz_mm": centre,
        "envelope_dimensions_xyz_mm": dimensions,
        "bounds_min_xyz_mm": bounds_min,
        "bounds_max_xyz_mm": bounds_max,
        "source_reference": str(SOURCE.relative_to(ROOT)),
        "physical_geometry_confirmed": False,
        "eligible_for_clearance_pass": False,
    }


def build() -> dict[str, Any]:
    manifest = json.loads(SOURCE.read_text(encoding="utf-8"))
    geometry = manifest.get("geometry", {})
    frame_members = geometry.get("base_frame_proxy_members", [])
    foot_envelopes = geometry.get("base_foot_envelope_proxies", [])
    if len(frame_members) != 7 or len(foot_envelopes) != 2:
        raise ValueError("V3 CAD proxy inventory drift: expected 7 frame members and 2 base-foot envelopes")
    records = [envelope_record(item, "BASE_FRAME_MEMBER_PROXY") for item in frame_members]
    records.extend(envelope_record(item, "BASE_FOOT_ENVELOPE_PROXY") for item in foot_envelopes)
    ids = [item["id"] for item in records]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate proxy member identifiers in V3 CAD manifest")
    result = {
        "schema": "tr24x5_v3_base_foot_proxy_obstacle_catalogue_v1",
        "status": "REFERENCE_ONLY_NOT_FOR_CLEARANCE_PASS",
        "source_manifest": str(SOURCE.relative_to(ROOT)),
        "coordinate_frame": "V3_PORTAL_GLOBAL",
        "units": "mm",
        "record_count": len(records),
        "frame_member_proxy_count": len(frame_members),
        "base_foot_envelope_proxy_count": len(foot_envelopes),
        "records": records,
        "limitations": [
            "All records are AABBs of schematic CAD proxy envelopes, not real selected structural sections or verified as-built geometry.",
            "These records can help prepare a later access-envelope survey but must not be entered as verified physical obstructions.",
            "geometry_authority remains SCHEMATIC_PROXY_ONLY and eligible_for_clearance_pass is false for every record.",
            "The catalogue excludes decorative studio floor and visual anchor markers because neither is a verified physical obstruction or installed anchor.",
        ],
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with OUT_CSV.open("w", encoding="utf-8", newline="") as handle:
        fields = ["id", "category", "member_group", "geometry_authority", "centre_x_mm", "centre_y_mm", "centre_z_mm", "min_x_mm", "min_y_mm", "min_z_mm", "max_x_mm", "max_y_mm", "max_z_mm", "physical_geometry_confirmed", "eligible_for_clearance_pass", "source_reference"]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for item in records:
            writer.writerow({
                "id": item["id"], "category": item["category"], "member_group": item["member_group"],
                "geometry_authority": item["geometry_authority"],
                "centre_x_mm": item["centre_portal_xyz_mm"][0], "centre_y_mm": item["centre_portal_xyz_mm"][1], "centre_z_mm": item["centre_portal_xyz_mm"][2],
                "min_x_mm": item["bounds_min_xyz_mm"][0], "min_y_mm": item["bounds_min_xyz_mm"][1], "min_z_mm": item["bounds_min_xyz_mm"][2],
                "max_x_mm": item["bounds_max_xyz_mm"][0], "max_y_mm": item["bounds_max_xyz_mm"][1], "max_z_mm": item["bounds_max_xyz_mm"][2],
                "physical_geometry_confirmed": "false", "eligible_for_clearance_pass": "false", "source_reference": item["source_reference"],
            })
    print(f"Wrote {len(records)} proxy-only AABB records; physical geometry remains unverified")
    return result


if __name__ == "__main__":
    build()
