#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Quantify V3 base-foot proxy fit-up without changing or selecting geometry."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MANIFEST = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
DEFAULT_OUTPUT = ROOT / "simulation/results/tr24x5_v3_base_foot_fitup_sensitivity_v1/tr24x5_v3_base_foot_fitup_sensitivity_v1.json"


def bounds(centre: list[float], dimensions: list[float]) -> list[list[float]]:
    return [
        [centre[i] - dimensions[i] / 2 for i in range(3)],
        [centre[i] + dimensions[i] / 2 for i in range(3)],
    ]


def intersection_xy(a: list[list[float]], b: list[list[float]]) -> dict:
    low = [max(a[0][i], b[0][i]) for i in range(2)]
    high = [min(a[1][i], b[1][i]) for i in range(2)]
    dims = [max(0.0, high[i] - low[i]) for i in range(2)]
    return {
        "bounds_xy_mm": [low, high],
        "dimensions_xy_mm": dims,
        "area_mm2": round(dims[0] * dims[1], 3),
    }


def build(manifest: dict, manifest_path: Path = DEFAULT_MANIFEST) -> dict:
    geometry = manifest["geometry"]
    member_specs = geometry["base_frame_proxy_members"]
    foot_specs = geometry["base_foot_envelope_proxies"]
    floor_spec = geometry["studio_floor_reference"]
    markers = geometry["base_anchor_marker_references"]

    longitudinal = [m for m in member_specs if m["member_group"] == "longitudinal_base"]
    transverse = [m for m in member_specs if m["member_group"] == "transverse_base"]
    support_members = longitudinal + transverse
    if (len(longitudinal), len(transverse), len(foot_specs), len(markers)) != (2, 2, 2, 4):
        raise ValueError("Expected 2 longitudinal proxies, 2 transverse proxies, 2 foot proxies and 4 visual marker references")

    member_bounds = {m["member_id"]: bounds(m["centre_portal_xyz_mm"], m["envelope_dimensions_xyz_mm"]) for m in support_members}
    base_member_intersections = []
    for index, first in enumerate(support_members):
        for second in support_members[index + 1:]:
            a = member_bounds[first["member_id"]]
            b = member_bounds[second["member_id"]]
            lo = [max(a[0][i], b[0][i]) for i in range(3)]
            hi = [min(a[1][i], b[1][i]) for i in range(3)]
            dims = [max(0.0, hi[i] - lo[i]) for i in range(3)]
            if all(v > 0 for v in dims):
                base_member_intersections.append({
                    "member_ids": [first["member_id"], second["member_id"]],
                    "proxy_overlap_dimensions_xyz_mm": dims,
                    "proxy_overlap_volume_mm3": round(dims[0] * dims[1] * dims[2], 3),
                })
    for member in support_members:
        if any(v <= 0 for v in member["envelope_dimensions_xyz_mm"]):
            raise ValueError(f"Invalid base member envelope: {member['member_id']}")

    floor_bounds = bounds(floor_spec["centre_portal_xyz_mm"], floor_spec["envelope_dimensions_xyz_mm"])
    floor_top_z = floor_bounds[1][2]
    foot_records = []
    total_interferences = 0
    shifts = set()

    for foot in foot_specs:
        foot_id = foot["member_id"]
        current = bounds(foot["centre_portal_xyz_mm"], foot["envelope_dimensions_xyz_mm"])
        interactions = []
        associated = []
        for member in support_members:
            mb = member_bounds[member["member_id"]]
            lo = [max(current[0][i], mb[0][i]) for i in range(3)]
            hi = [min(current[1][i], mb[1][i]) for i in range(3)]
            dims = [max(0.0, hi[i] - lo[i]) for i in range(3)]
            if all(v > 0 for v in dims):
                total_interferences += 1
                associated.append(member)
                interactions.append({
                    "member_id": member["member_id"],
                    "member_group": member["member_group"],
                    "current_proxy_overlap_dimensions_xyz_mm": dims,
                    "current_proxy_overlap_bounds_xyz_mm": [lo, hi],
                    "current_proxy_overlap_volume_mm3": round(dims[0] * dims[1] * dims[2], 3),
                })
        if len(interactions) != 3:
            raise ValueError(f"Expected three current AABB interferences for {foot_id}; found {len(interactions)}")

        support_underside_z = min(member_bounds[m["member_id"]][0][2] for m in associated)
        dz = round(support_underside_z - current[1][2], 3)
        shifts.add(dz)
        candidate = [current[0].copy(), current[1].copy()]
        candidate[0][2] += dz
        candidate[1][2] += dz
        contacts = []
        for member in associated:
            mb = member_bounds[member["member_id"]]
            if abs(candidate[1][2] - mb[0][2]) > 1e-9:
                raise ValueError(f"Candidate top face is not coplanar with {member['member_id']} underside")
            patch = intersection_xy(candidate, mb)
            if patch["area_mm2"] <= 0:
                raise ValueError(f"Expected positive planar contact envelope for {foot_id} / {member['member_id']}")
            contacts.append({
                "member_id": member["member_id"],
                "member_group": member["member_group"],
                **patch,
                "interpretation": "NOMINAL_COPLANAR_ENVELOPE_PATCH_ONLY_NOT_A_DESIGNED_CONTACT_OR_LOAD_SHARE",
            })

        side = "left" if foot["centre_portal_xyz_mm"][0] < 0 else "right"
        side_markers = [m for m in markers if (m["centre_portal_xyz_mm"][0] < 0 if side == "left" else m["centre_portal_xyz_mm"][0] > 0)]
        marker_checks = []
        for marker in side_markers:
            marker_half_depth = marker["depth_mm"] / 2
            marker_bottom = marker["centre_portal_xyz_mm"][2] - marker_half_depth
            marker_checks.append({
                "marker_id": marker["marker_id"],
                "marker_vertical_bounds_z_mm": [marker_bottom, marker["centre_portal_xyz_mm"][2] + marker_half_depth],
                "clearance_above_candidate_foot_top_mm": round(marker_bottom - candidate[1][2], 3),
                "interpretation": "VISUAL_MARKER_REMAINS_AT_ITS_EXISTING_Z_AND_IS_NOT_RELOCATED_TO_THE_CANDIDATE_PLATE",
            })

        stage_overlap = max(0.0, floor_top_z - candidate[0][2])
        stage_overlap_volume = round(
            foot["envelope_dimensions_xyz_mm"][0]
            * foot["envelope_dimensions_xyz_mm"][1]
            * stage_overlap,
            3,
        )
        foot_records.append({
            "foot_member_id": foot_id,
            "current_bounds_xyz_mm": current,
            "current_interference_count": len(interactions),
            "current_interferences": interactions,
            "candidate_vertical_translation_z_mm": dz,
            "candidate_bounds_xyz_mm": candidate,
            "candidate_top_face_z_mm": candidate[1][2],
            "support_member_underside_z_mm": support_underside_z,
            "candidate_planar_contact_envelopes": contacts,
            "candidate_contact_patch_area_sum_mm2_not_additive": round(sum(x["area_mm2"] for x in contacts), 3),
            "visual_anchor_marker_checks": marker_checks,
            "decorative_floor_check": {
                "floor_top_z_mm": floor_top_z,
                "candidate_foot_bottom_z_mm": candidate[0][2],
                "signed_clearance_mm": round(candidate[0][2] - floor_top_z, 3),
                "vertical_overlap_mm": round(stage_overlap, 3),
                "proxy_overlap_volume_mm3": stage_overlap_volume,
                "interpretation": "DECORATIVE_SCENE_FLOOR_ONLY_NOT_A_PHYSICAL_SLAB_OR_SUPPORT_BOUNDARY",
            },
        })

    if len(shifts) != 1:
        raise ValueError(f"The two feet require inconsistent vertical translations: {sorted(shifts)}")
    common_shift = shifts.pop()
    return {
        "case": "tr24x5_v3_base_foot_fitup_sensitivity_v1",
        "status": "DIAGNOSTIC_ONLY_NO_CAD_CHANGE_NO_GEOMETRY_OR_JOINT_SELECTION",
        "source_manifest": str(manifest_path.resolve().relative_to(ROOT)) if manifest_path.resolve().is_relative_to(ROOT) else str(manifest_path),
        "coordinate_system": "PORTAL_XYZ_MM",
        "scope": "AABB-only vertical fit-up sensitivity for the two base-foot visual envelopes against the four base-frame visual envelopes.",
        "current_geometry_summary": {
            "base_foot_count": len(foot_specs),
            "base_support_member_count": len(support_members),
            "positive_volume_proxy_interference_count": total_interferences,
            "base_member_pairwise_proxy_interference_count": len(base_member_intersections),
            "base_member_pairwise_proxy_interferences": base_member_intersections,
            "current_foot_vertical_bounds_z_mm": sorted({tuple(bounds(f["centre_portal_xyz_mm"], f["envelope_dimensions_xyz_mm"])[i][2] for i in (0, 1)) for f in foot_specs}),
            "base_support_member_underside_z_mm": sorted({member_bounds[m["member_id"]][0][2] for m in support_members}),
        },
        "candidate_seating_scenario": {
            "scenario": "FOOT_ENVELOPE_TOP_FACE_COPLANAR_WITH_UNDERSIDES_OF_ASSOCIATED_BASE_MEMBER_PROXIES",
            "common_vertical_translation_z_mm": common_shift,
            "candidate_top_face_z_mm": round(foot_specs[0]["centre_portal_xyz_mm"][2] + foot_specs[0]["envelope_dimensions_xyz_mm"][2] / 2 + common_shift, 3),
            "selection_status": "NOT_SELECTED_NOT_A_PROPOSED_PLATE_DESIGN",
            "purpose": "Quantify one purely geometric way to remove the current 15 mm vertical AABB interpenetration by moving the envelopes until nominal face coincidence.",
            "feet": foot_records,
        },
        "global_constraints_and_warnings": [
            "This scenario only translates existing proxy envelopes; it does not define a real baseplate, member cut, weld, bolt, anchor, material, tolerance or load path.",
            "The base-frame member proxies still have their own four pairwise intersections; the candidate contact-patch areas are therefore not additive and cannot be used for load distribution.",
            "The candidate foot envelopes overlap the decorative studio floor by 4 mm in Z. The studio floor is not a physical slab; the visual scene datum would need separate treatment if this candidate were ever rendered.",
            "The four visual anchor markers remain at their current Z locations and sit 14.5 mm above the candidate foot top face; they are not relocated or converted into holes or anchors.",
            "A zero-gap AABB face coincidence is not proof of real contact, fit-up, weldability, bolt access, bearing pressure or structural capacity.",
            "No CAD source or manifest geometry is modified by this audit.",
        ],
        "decision": "KEEP_CURRENT_CAD_UNCHANGED_PENDING_REAL_BASE_FOOT_AND_FRAME_INTERFACE_DEFINITION",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = build(json.loads(args.manifest.read_text(encoding="utf-8")), args.manifest)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "current_interferences": result["current_geometry_summary"]["positive_volume_proxy_interference_count"],
        "candidate_dz_mm": result["candidate_seating_scenario"]["common_vertical_translation_z_mm"],
        "candidate_top_z_mm": result["candidate_seating_scenario"]["candidate_top_face_z_mm"],
        "decision": result["decision"],
    }, indent=2))


if __name__ == "__main__":
    main()
