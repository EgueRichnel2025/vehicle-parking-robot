#!/usr/bin/env python3
"""Independent geometric audit of the V5 lift anchor against compact-V2 frame proxies."""
from __future__ import annotations

import json
import re
from pathlib import Path

import bmesh
import bpy

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend"
BUILDER = ROOT / "cad/robot/builders/build_robot_compact_v2.py"
OUT = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_geometry_audit_v1.json"


def bounds_mm(obj):
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return [[round(min(p[i] for p in points) * 1000.0, 4), round(max(p[i] for p in points) * 1000.0, 4)] for i in range(3)]


def topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "boundary_edges": sum(1 for e in bm.edges if len(e.link_faces) == 1),
        "non_manifold_edges": sum(1 for e in bm.edges if not e.is_manifold),
        "closed_manifold": all(e.is_manifold for e in bm.edges) and bool(bm.faces),
    }
    bm.free()
    return result


def intersect_1d(a, b):
    return max(0.0, min(a[1], b[1]) - max(a[0], b[0]))


def main():
    if not SCENE.exists() or not BUILDER.exists():
        raise FileNotFoundError("Required V5 scene or compact-V2 builder is missing")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    names = {
        "host_longeron": "Front_Compact_v2_deployed_03",
        "top_cover": "Front_Compact_v2_deployed_04",
        "end_crossmember": "Front_Compact_v2_deployed_06",
        "lower_anchor_plate": "V5_Lift_Fixed_Lower_Anchor_Plate",
    }
    objects = {key: bpy.data.objects[name] for key, name in names.items()}
    geom = {key: {"object": obj.name, "bounds_mm": bounds_mm(obj), "topology": topology(obj)} for key, obj in objects.items()}
    rail = geom["host_longeron"]["bounds_mm"]
    cap = geom["top_cover"]["bounds_mm"]
    tie = geom["end_crossmember"]["bounds_mm"]
    plate = geom["lower_anchor_plate"]["bounds_mm"]

    x_overlap = intersect_1d(rail[0], plate[0])
    y_overlap = intersect_1d(rail[1], plate[1])
    projected_overlap = x_overlap * y_overlap
    plate_area = (plate[0][1] - plate[0][0]) * (plate[1][1] - plate[1][0])
    rail_top_z = rail[2][1]
    plate_bottom_z = plate[2][0]
    tie_top_z = tie[2][1]
    cap_to_plate_x_gap = max(0.0, plate[0][0] - cap[0][1], cap[0][0] - plate[0][1])
    report = {
        "schema_version": "1.0",
        "study": "front_arm_v5_chassis_interface_geometry_audit_v1",
        "status": "nominal_geometry_reconstructed_physical_section_and_mounting_authority_unknown",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "source_builder": str(BUILDER.relative_to(ROOT)),
        "source_builder_line_check": {
            "uses_vtk_cube_source": "vtkCubeSource" in BUILDER.read_text(encoding="utf-8"),
            "rail_size_560_40_42_mm": bool(re.search(r"\(560,\s*40,\s*42\)", BUILDER.read_text(encoding="utf-8"))),
            "no_hollow_section_or_wall_thickness_parameter": not bool(re.search(r"wall_thickness|tube_wall|hollow_section", BUILDER.read_text(encoding="utf-8"), re.I)),
        },
        "components": geom,
        "anchor_interface": {
            "rail_top_plane_z_mm": round(rail_top_z, 4),
            "plate_bottom_plane_z_mm": round(plate_bottom_z, 4),
            "nominal_z_plane_difference_mm": round(plate_bottom_z - rail_top_z, 4),
            "projected_overlap_x_mm": round(x_overlap, 4),
            "projected_overlap_y_mm": round(y_overlap, 4),
            "projected_overlap_area_mm2": round(projected_overlap, 4),
            "plate_base_projected_area_mm2": round(plate_area, 4),
            "projected_overlap_fraction": round(projected_overlap / plate_area, 6) if plate_area else None,
            "plate_x_overhang_beyond_rail_end_mm": round(max(0.0, plate[0][1] - rail[0][1]), 4),
            "plate_y_margin_to_inboard_rail_edge_mm": round(plate[1][0] - rail[1][0], 4),
            "plate_y_margin_to_outboard_rail_edge_mm": round(rail[1][1] - plate[1][1], 4),
            "fastener_pattern_present": False,
            "contact_or_load_capacity_established": False,
        },
        "nearby_top_cover": {
            "x_gap_to_anchor_plate_mm": round(cap_to_plate_x_gap, 4),
            "overlaps_anchor_footprint": False,
        },
        "end_crossmember": {
            "top_plane_z_mm": round(tie_top_z, 4),
            "vertical_gap_to_anchor_plate_bottom_mm": round(plate_bottom_z - tie_top_z, 4),
            "projected_overlap_x_mm": round(intersect_1d(tie[0], plate[0]), 4),
            "projected_overlap_y_mm": round(intersect_1d(tie[1], plate[1]), 4),
            "can_be_counted_as_support": False,
        },
        "decision": {
            "host_can_be_treated_as_a_hollow_tube": False,
            "host_wall_thickness_known": False,
            "host_material_known": False,
            "anchor_connection_defined": False,
            "load_path_approved": False,
            "next_step": "measure_or_obtain_the_physical_host_section_and_material_then_define_permitted_attachment_zones_before_creating_a_saddle_or_fastener_pattern",
        },
        "limitations": [
            "All bounds are from nominal Blender scene meshes, not physical metrology or OEM drawings.",
            "The source compact-V2 builder creates the two longitudinal rails as VTK cube primitives 560x40x42mm; no hollow section or wall thickness is specified.",
            "The anchor overlap calculation is a 2D projected footprint at a nominal coplanar plane; it is not proof of contact, preload, friction, bearing area or strength.",
            "The end crossmember is 6mm below the anchor plate in the nominal model and is not credited as a support.",
            "No bolt, weld, material, stiffness, load, fatigue or manufacturing approval is included.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS", report["status"])
    print("RAIL", rail)
    print("PLATE", plate)
    print("PROJECTED_OVERLAP_MM2", report["anchor_interface"]["projected_overlap_area_mm2"])
    print("X_OVERHANG_MM", report["anchor_interface"]["plate_x_overhang_beyond_rail_end_mm"])
    print("CROSSMEMBER_VERTICAL_GAP_MM", report["end_crossmember"]["vertical_gap_to_anchor_plate_bottom_mm"])
    print("REPORT", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
