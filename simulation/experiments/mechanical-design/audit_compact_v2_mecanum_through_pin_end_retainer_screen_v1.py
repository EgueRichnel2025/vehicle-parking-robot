#!/usr/bin/env python3
"""Screen standard external shaft retainers against the shared through-pin candidate.

Run with Blender's Python from the repository root. The candidate .blend is opened
read-only and is never saved by this audit.
"""
from __future__ import annotations

import hashlib
import json
import math
import statistics
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path.cwd()
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend"
PIN_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
SITE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_pin_keeper_cap_packaging_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_end_retainer_screen_v1.json"

# Manufacturer / standards-table dimensional envelopes. These are minimum
# packaging screens, not substitute calculations for a selected supplier part.
DIN471 = {
    "standard": "DIN 471 external circlip for shaft",
    "nominal_shaft_diameter_mm": 8.0,
    "groove_root_diameter_mm": 7.6,
    "groove_width_m_mm": 0.9,
    "minimum_edge_distance_n_mm": 0.6,
    "ring_thickness_s_mm": 0.8,
    "ring_width_b_mm": 1.5,
    "maximum_installed_outer_diameter_d4_mm": 14.7,
    "simplified_minimum_projection_m_plus_n_mm": 1.5,
    "source_urls": [
        "https://www.fabory.com/en/retaining-ring-din-471-steel-spring-steel/c/010101",
        "https://www.westfieldfasteners.co.uk/Standards/Circlips/DIN471.html",
    ],
    "source_note": "DIN 471 size 8 table: m=0.9, n=0.6, s=0.8, d2=7.6, d4 max=14.7 mm.",
}
DIN6799 = {
    "standard": "DIN 6799 retaining washer / clip, size 6",
    "compatible_shaft_diameter_range_mm": [7.0, 9.0],
    "groove_root_diameter_mm": 6.0,
    "groove_width_m_mm": 0.74,
    "minimum_edge_distance_n_mm": 1.2,
    "ring_thickness_s_mm": 0.7,
    "maximum_outer_diameter_d3_mm": 12.3,
    "simplified_minimum_projection_m_plus_n_mm": 1.94,
    "source_urls": ["https://www.springmakers.net/img/cms/CIRCLIPS%20DIN%206799_en.pdf"],
    "source_note": "DIN 6799 size 6 table: for shaft diameter 7–9 mm, groove d2=6, m=0.74, n=1.2, s=0.7, d3 max=12.3 mm.",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def build_carrier_bvhs(records: list[dict[str, Any]]) -> dict[str, BVHTree]:
    """Build world-space BVHs in metres for the 16 carrier proxy meshes."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    trees: dict[str, BVHTree] = {}
    for record in records:
        obj = bpy.data.objects.get(record["carrier"])
        if obj is None or obj.type != "MESH":
            raise RuntimeError(f"Missing carrier mesh: {record['carrier']}")
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            matrix = evaluated.matrix_world
            vertices = [matrix @ vertex.co for vertex in mesh.vertices]
            polygons = [tuple(poly.vertices) for poly in mesh.polygons]
            tree = BVHTree.FromPolygons(vertices, polygons, all_triangles=False)
            if tree is None:
                raise RuntimeError(f"Could not build BVH for {record['carrier']}")
            trees[record["carrier"]] = tree
        finally:
            evaluated.to_mesh_clear()
    return trees


def classify_shaft_pairs(end_records: list[dict[str, Any]], threshold_mm: float) -> dict[str, int]:
    pairs: dict[str, list[float]] = {}
    for record in end_records:
        pairs.setdefault(record["pin"], []).append(float(record["shaft_protrusion_beyond_carrier_mm"]))
    both = sum(len(values) == 2 and all(value >= threshold_mm for value in values) for values in pairs.values())
    one = sum(len(values) == 2 and sum(value >= threshold_mm for value in values) == 1 for values in pairs.values())
    neither = sum(len(values) == 2 and all(value < threshold_mm for value in values) for values in pairs.values())
    return {"shafts_with_both_ends_passing": both, "shafts_with_one_end_passing": one, "shafts_with_neither_end_passing": neither, "shafts_total": len(pairs)}


def screen_radial_seat(record: dict[str, Any], shaft: dict[str, Any], tree: BVHTree) -> dict[str, Any]:
    """Probe the carrier's actual outboard surface from just beyond the pin tip.

    The ring/washer would lie in a plane normal to the shaft. Twenty-four radial
    rays sample the carrier surface 5.5 mm from the pin axis, close to the
    respective catalogue retainers' outer radii. Rays start just outboard of
    the shaft tip and travel inward, so they encounter the external support face.
    """
    center = Vector(shaft["center_mm"]) * 0.001
    axis = Vector(shaft["axis"]).normalized()
    sign = float(record["outward_sign"])
    outward = axis * sign
    tip_station = float(shaft["negative_tip_station_mm"] if sign < 0 else shaft["positive_tip_station_mm"])
    tip = center + axis * (tip_station * 0.001)

    reference = Vector((1.0, 0.0, 0.0))
    if abs(reference.dot(outward)) > 0.9:
        reference = Vector((0.0, 1.0, 0.0))
    radial_u = (reference - outward * reference.dot(outward)).normalized()
    radial_v = outward.cross(radial_u).normalized()

    samples: list[dict[str, Any]] = []
    for index in range(24):
        angle = 2.0 * math.pi * index / 24.0
        radial_offset = (radial_u * math.cos(angle) + radial_v * math.sin(angle)) * 0.0055
        location, normal, _face_index, distance = tree.ray_cast(
            tip + outward * 0.0001 + radial_offset,
            -outward,
            0.020,
        )
        if location is None or normal is None:
            samples.append({"sample_index": index, "hit": False})
            continue
        dot = max(-1.0, min(1.0, abs(normal.normalized().dot(outward))))
        samples.append({
            "sample_index": index,
            "hit": True,
            "surface_normal_to_shaft_angle_deg": math.degrees(math.acos(dot)),
            "ray_distance_mm": distance * 1000.0,
        })

    hits = [sample for sample in samples if sample["hit"]]
    angles = [sample["surface_normal_to_shaft_angle_deg"] for sample in hits]
    distances = [sample["ray_distance_mm"] for sample in hits]
    return {
        "radial_probe_radius_mm": 5.5,
        "radial_probe_count": len(samples),
        "radial_probe_hits": len(hits),
        "radial_probe_misses": len(samples) - len(hits),
        "surface_normal_to_shaft_angle_min_deg": min(angles) if angles else None,
        "surface_normal_to_shaft_angle_median_deg": statistics.median(angles) if angles else None,
        "surface_normal_to_shaft_angle_max_deg": max(angles) if angles else None,
        "ray_distance_min_mm": min(distances) if distances else None,
        "ray_distance_max_mm": max(distances) if distances else None,
        "interpretation": "Mesh-ray orientation sample of the outboard carrier surface; not a machined-seat flatness, contact-pressure or tolerance proof.",
        "samples": samples,
    }


def standard_end_summary(end_records: list[dict[str, Any]], standard: dict[str, Any], key: str) -> dict[str, Any]:
    threshold = float(standard["simplified_minimum_projection_m_plus_n_mm"])
    values = [float(record["shaft_protrusion_beyond_carrier_mm"]) for record in end_records]
    passing = [record for record in end_records if float(record["shaft_protrusion_beyond_carrier_mm"]) >= threshold]
    return {
        "simplified_minimum_projection_mm": threshold,
        "ends_passing": len(passing),
        "ends_total": len(end_records),
        "ends_failing": len(end_records) - len(passing),
        "shafts": classify_shaft_pairs(end_records, threshold),
        "minimum_current_projection_mm": min(values),
        "maximum_current_projection_mm": max(values),
        "minimum_additional_extension_to_reach_threshold_mm": max(0.0, threshold - min(values)),
        "end_passes": [
            {
                "pin": record["pin"],
                "end": "NEG" if float(record["outward_sign"]) < 0 else "POS",
                "projection_mm": float(record["shaft_protrusion_beyond_carrier_mm"]),
                "passes_simplified_axial_envelope": float(record["shaft_protrusion_beyond_carrier_mm"]) >= threshold,
            }
            for record in end_records
        ],
        "standard_key": key,
    }


def main() -> None:
    for path in (SCENE, PIN_REPORT, SITE_REPORT):
        if not path.exists():
            raise FileNotFoundError(path)

    scene_hash_before = sha256(SCENE)
    pin_report_hash = sha256(PIN_REPORT)
    site_report_hash = sha256(SITE_REPORT)
    pin_data = load_json(PIN_REPORT)
    site_data = load_json(SITE_REPORT)

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    carrier_records = pin_data["carrier_records"]
    shafts = pin_data["shaft_records"]
    end_records = pin_data["pin_end_protrusion_records"]
    if len(carrier_records) != 16 or len(shafts) != 72 or len(end_records) != 144:
        raise RuntimeError("Unexpected source report coverage")

    trees = build_carrier_bvhs(carrier_records)
    shaft_by_pin = {record["source_pin"]: record for record in shafts}

    per_end: list[dict[str, Any]] = []
    for record in end_records:
        shaft = shaft_by_pin[record["pin"]]
        projection = float(record["shaft_protrusion_beyond_carrier_mm"])
        seat = screen_radial_seat(record, shaft, trees[record["carrier"]])
        per_end.append({
            "pin": record["pin"],
            "shaft_diameter_mm": float(shaft["diameter_mm"]),
            "shaft_length_mm": float(shaft["length_mm"]),
            "end": "NEG" if float(record["outward_sign"]) < 0 else "POS",
            "outward_sign": float(record["outward_sign"]),
            "carrier": record["carrier"],
            "carrier_outer_face_station_mm": float(record["carrier_outer_face_station_mm"]),
            "shaft_tip_station_mm": float(record["shaft_tip_station_mm"]),
            "shaft_protrusion_beyond_carrier_mm": projection,
            "din471_8_passes_axial_envelope": projection >= DIN471["simplified_minimum_projection_m_plus_n_mm"],
            "din6799_size6_passes_axial_envelope": projection >= DIN6799["simplified_minimum_projection_m_plus_n_mm"],
            "outboard_seat_probe": seat,
        })

    din471_summary = standard_end_summary(end_records, DIN471, "din471_size_8")
    din6799_summary = standard_end_summary(end_records, DIN6799, "din6799_size_6")

    seat_angles = [record["outboard_seat_probe"]["surface_normal_to_shaft_angle_median_deg"] for record in per_end]
    all_rays_hit = all(record["outboard_seat_probe"]["radial_probe_hits"] == 24 for record in per_end)
    if any(angle is None for angle in seat_angles):
        median_seat_angle = None
        seat_angle_range = None
    else:
        median_seat_angle = statistics.median(seat_angles)
        seat_angle_range = [min(seat_angles), max(seat_angles)]

    # Idealized non-parallel-plane mismatch across the standard's outside
    # diameter at 45 degrees; this is an illustration, not a contact model.
    seat_plane_angle = median_seat_angle
    plane_mismatch = {}
    if seat_plane_angle is not None:
        sin_angle = math.sin(math.radians(seat_plane_angle))
        for key, diameter in (
            ("din471_8", DIN471["maximum_installed_outer_diameter_d4_mm"]),
            ("din6799_size6", DIN6799["maximum_outer_diameter_d3_mm"]),
        ):
            plane_mismatch[key] = {
                "outside_diameter_mm": diameter,
                "idealized_axial_plane_offset_across_diameter_mm": diameter * sin_angle,
                "idealized_center_to_edge_offset_mm": 0.5 * diameter * sin_angle,
            }

    scene_hash_after = sha256(SCENE)
    report = {
        "audit": "compact_v2_mecanum_through_pin_end_retainer_screen_v1",
        "date": "2026-12-30",
        "status": "STANDARD_RETENTION_HARDWARE_SCREEN_COMPLETE_CARRIER_SEAT_AND_STRUCTURAL_RELEASE_BLOCKED",
        "source_candidate_scene": str(SCENE.relative_to(ROOT)),
        "source_pin_report": str(PIN_REPORT.relative_to(ROOT)),
        "source_site_report": str(SITE_REPORT.relative_to(ROOT)),
        "source_candidate_scene_sha256_before": scene_hash_before,
        "source_candidate_scene_sha256_after": scene_hash_after,
        "source_candidate_scene_unchanged": scene_hash_before == scene_hash_after,
        "source_pin_report_sha256": pin_report_hash,
        "source_site_report_sha256": site_report_hash,
        "counts": {"shafts": len(shafts), "pin_end_sites": len(end_records), "shared_side_carriers": len(carrier_records)},
        "source_geometry": {
            "shaft_diameter_min_mm": min(float(x["diameter_mm"]) for x in shafts),
            "shaft_diameter_max_mm": max(float(x["diameter_mm"]) for x in shafts),
            "shaft_length_min_mm": min(float(x["length_mm"]) for x in shafts),
            "shaft_length_max_mm": max(float(x["length_mm"]) for x in shafts),
            "projection_min_mm": min(float(x["shaft_protrusion_beyond_carrier_mm"]) for x in end_records),
            "projection_max_mm": max(float(x["shaft_protrusion_beyond_carrier_mm"]) for x in end_records),
            "projection_mean_mm": statistics.mean(float(x["shaft_protrusion_beyond_carrier_mm"]) for x in end_records),
            "shafts_are_unmodified_cylindrical_proxies": True,
        },
        "standards": {"din471_size_8": DIN471, "din6799_size6": DIN6799},
        "axial_packaging_summary": {"din471_size_8": din471_summary, "din6799_size6": din6799_summary},
        "outboard_carrier_seat_screen": {
            "method": "24 radial BVH rays per pin end, at radius 5.5 mm, from 0.1 mm beyond the shaft tip inward toward the actual outboard carrier surface; evaluated candidate scene only.",
            "ends_with_all_24_rays_hit": sum(x["outboard_seat_probe"]["radial_probe_hits"] == 24 for x in per_end),
            "ends_total": len(per_end),
            "all_radial_rays_hit": all_rays_hit,
            "median_of_per_end_median_normal_angles_deg": median_seat_angle,
            "per_end_median_normal_angle_range_deg": seat_angle_range,
            "interpretation": "The sampled outboard carrier face is oblique to the pin axes; a flat circlip/washer face normal to each pin cannot sit flush on this existing face. A coaxial seat or carrier redesign is required before a standard retainer can be meaningfully screened for bearing contact.",
            "idealized_inclined_plane_envelope": plane_mismatch,
        },
        "per_pin_end_records": per_end,
        "decision": {
            "din471_size_8_compatible_as_complete_current_geometry": False,
            "din6799_size6_compatible_as_complete_current_geometry": False,
            "standard_retainer_selected": False,
            "shaft_extension_selected": False,
            "coaxial_carrier_seat_selected": False,
            "threaded_end_or_nut_selected": False,
            "recommended_next_design_gate": "Redesign the shared carrier to provide a defined coaxial annular seat normal to every pin axis, then choose a shaft diameter/groove and extension from an actual supplier drawing and re-run axial, radial, tool-access and vehicle-global service checks.",
        },
        "authorizations": {
            "standard_retainer_selected": False,
            "pin_groove_or_thread_selected": False,
            "shaft_extension_selected": False,
            "coaxial_retainer_seat_selected": False,
            "carrier_redesign_released": False,
            "bearing_or_thrust_solution_selected": False,
            "material_allowables_selected": False,
            "measured_axial_load_available": False,
            "structural_fea_ready": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
        },
        "limitations": [
            "The DIN dimensions are a standard-table packaging screen, not a controlled purchase drawing or proof of supplier tolerances for a selected part.",
            "DIN 471 size 8 calls for an 8 mm nominal shaft and a 7.6 mm groove root; current proxy pins are approximately 7.889 mm and have no specified groove, tolerance, hardness or surface finish.",
            "DIN 6799 size 6 nominal shaft range covers 7–9 mm, but still requires a 6 mm groove and the axial envelope used here is simplified m+n only.",
            "The m+n axial envelopes omit tolerance stack, chamfers, installation clearance, retaining-ring deflection and supplier-specific assembly allowances.",
            "The 24-ray seat check samples proxy carrier mesh geometry; it is not a machined seat, flatness, contact patch, contact pressure or tolerance proof.",
            "Idealized plane mismatch calculations assume a single plane at the measured median obliquity; the actual carrier surface is irregular and not represented as a finished retainer seat.",
            "Tool approach, ring installation/removal sequence, vehicle-global obstacles, suspension motion, tolerances and deflection have not been checked.",
            "No measured axial load, material allowable, local groove/thread stress, fatigue, FEA, physical test, manufacturing process or operating qualification is available.",
            "Pin axial retention remains separate from roller/bushing retention and the roller axial-thrust path; those interfaces remain open.",
        ],
        "authorization_summary": "Geometry-only standard compatibility screen. ROB-02 and MOB-01 remain BLOCKED.",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "source_scene_unchanged": report["source_candidate_scene_unchanged"],
        "counts": report["counts"],
        "din471": {k: din471_summary[k] for k in ("ends_passing", "ends_total", "shafts")},
        "din6799": {k: din6799_summary[k] for k in ("ends_passing", "ends_total", "shafts")},
        "seat_angle_median_deg": median_seat_angle,
        "seat_angle_range_deg": seat_angle_range,
        "all_radial_rays_hit": all_rays_hit,
    }, indent=2))


if __name__ == "__main__":
    main()
