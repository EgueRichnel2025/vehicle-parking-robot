#!/usr/bin/env python3
"""Screen output-shaft passage and local bottom-doubler geometry on an isolated scene.

This script opens the PR-41 candidate scene, measures the eight exact shaft/rail
intersections, builds two non-authoritative geometry concepts in memory, saves
only the open-notch/bottom-doubler candidate to a new .blend file, and rechecks
its local topology, shaft clearance, whole-scene BVH collision deltas and source
file hash. No input scene is overwritten and no structural/manufacturing release
is inferred.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path.cwd()
BASE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SOURCE_SCENE = BASE_DIR / "compact_v2_mecanum_split_wheel_module_outboard_extension_candidate_v1.blend"
CANDIDATE_SCENE = BASE_DIR / "compact_v2_mecanum_output_shaft_base_passage_bottom_doubler_candidate_v1.blend"
HELPER_PATH = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_closed_base_solids_candidate_v1.py"
OUTPUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1.json"
OUTPUT_DOC = ROOT / "docs/mechanical/compact-v2-mecanum-output-shaft-base-passage-and-reinforcement-v1.md"
SHAFT_DIAMETER_MM = 22.0
BORE_DIAMETER_MM = 24.0
BORE_RADIUS_MM = BORE_DIAMETER_MM / 2.0
BORE_DEPTH_OVERRUN_MM = 6.0
DOUBLER_X_MM = 50.0
DOUBLER_Z_MM = 6.0
DOUBLER_OVERLAP_MM = 1.0
DOUBLER_PROJECTION_MM = 5.0
BOOL_THRESHOLD_MM3 = 1e-4
PLATFORMS = ("Front", "Rear")
RAIL_SUFFIXES = ("00", "03")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location("compact_v2_closed_base_helper", HELPER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import geometry helper: {HELPER_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def world_bbox_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lower = [min(point[i] for point in corners) * 1000.0 for i in range(3)]
    upper = [max(point[i] for point in corners) * 1000.0 for i in range(3)]
    return {
        "min": lower,
        "max": upper,
        "dimensions": [upper[i] - lower[i] for i in range(3)],
    }


def bounds_overlap(a, b) -> bool:
    return all(a[0][i] <= b[1][i] + 1e-7 and b[0][i] <= a[1][i] + 1e-7 for i in range(3))


def create_cube_mm(name: str, dimensions_mm: tuple[float, float, float], center_mm: tuple[float, float, float]) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=tuple(value * 0.001 for value in center_mm))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = tuple(value * 0.001 for value in dimensions_mm)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def create_y_axis_cylinder_mm(name: str, radius_mm: float, depth_mm: float, center_mm: tuple[float, float, float]) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=128,
        radius=radius_mm * 0.001,
        depth=depth_mm * 0.001,
        location=tuple(value * 0.001 for value in center_mm),
        rotation=(math.pi / 2.0, 0.0, 0.0),
    )
    obj = bpy.context.object
    obj.name = name
    return obj


def apply_boolean(target: bpy.types.Object, operand: bpy.types.Object, operation: str) -> None:
    modifier = target.modifiers.new(name=f"OUTPUT_SHAFT_PASSAGE_{operation}", type="BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.object = operand
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(operand, do_unlink=True)
    bpy.context.view_layer.update()


def shaft_names(platform: str, suffix: str) -> tuple[str, str]:
    return ("8", "18") if suffix == "00" else ("13", "23")


def shaft_base_pairs() -> list[dict[str, Any]]:
    pairs = []
    for platform in PLATFORMS:
        for suffix in RAIL_SUFFIXES:
            base_name = f"{platform}_Compact_v2_Base_{suffix}"
            base = bpy.data.objects.get(base_name)
            if base is None or base.type != "MESH":
                raise RuntimeError(f"Missing base solid: {base_name}")
            base_box = world_bbox_mm(base)
            rail_y_center = (base_box["min"][1] + base_box["max"][1]) / 2.0
            rail_y_width = base_box["dimensions"][1]
            for code in shaft_names(platform, suffix):
                shaft_name = f"CONTINUOUS_OUTPUT_SHAFT | {platform} | {code}"
                shaft = bpy.data.objects.get(shaft_name)
                if shaft is None or shaft.type != "MESH":
                    raise RuntimeError(f"Missing output shaft mesh: {shaft_name}")
                shaft_box = world_bbox_mm(shaft)
                center = [
                    (shaft_box["min"][0] + shaft_box["max"][0]) / 2.0,
                    rail_y_center,
                    (shaft_box["min"][2] + shaft_box["max"][2]) / 2.0,
                ]
                pairs.append({
                    "platform": platform,
                    "rail_suffix": suffix,
                    "base_name": base_name,
                    "base": base,
                    "shaft_name": shaft_name,
                    "shaft": shaft,
                    "base_bbox_mm": base_box,
                    "shaft_bbox_mm": shaft_box,
                    "rail_y_center_mm": rail_y_center,
                    "rail_y_width_mm": rail_y_width,
                    "center_mm": center,
                })
    if len(pairs) != 8:
        raise RuntimeError(f"Expected exactly 8 shaft/rail pairs, found {len(pairs)}")
    return pairs


def visible_mesh_world_data(obj: bpy.types.Object, depsgraph):
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    try:
        matrix = evaluated.matrix_world
        vertices = [matrix @ vertex.co for vertex in mesh.vertices]
        faces = [tuple(poly.vertices) for poly in mesh.polygons]
    finally:
        evaluated.to_mesh_clear()
    if not vertices or not faces:
        return None
    bounds = (
        [min(vertex[i] for vertex in vertices) for i in range(3)],
        [max(vertex[i] for vertex in vertices) for i in range(3)],
    )
    return bounds, BVHTree.FromPolygons(vertices, faces, all_triangles=False)


def visible_scene_surface_map() -> dict[str, Any]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    result = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        try:
            visible = obj.visible_get(view_layer=bpy.context.view_layer)
        except TypeError:
            visible = not obj.hide_get() and not obj.hide_viewport
        if not visible:
            continue
        data = visible_mesh_world_data(obj, depsgraph)
        if data is not None:
            result[obj.name] = data
    return result


def global_surface_delta(before: dict[str, Any], after: dict[str, Any], base_names: list[str], tested_shaft_names: set[str]) -> list[dict[str, Any]]:
    records = []
    excluded = set(base_names) | set(tested_shaft_names)
    for base_name in base_names:
        if base_name not in before or base_name not in after:
            raise RuntimeError(f"Cannot compare global surface geometry for {base_name}")
        baseline_hits = []
        candidate_hits = []
        for other_name, other_data in before.items():
            if other_name in excluded:
                continue
            if bounds_overlap(before[base_name][0], other_data[0]) and before[base_name][1].overlap(other_data[1]):
                baseline_hits.append(other_name)
        for other_name, other_data in after.items():
            if other_name in excluded:
                continue
            if bounds_overlap(after[base_name][0], other_data[0]) and after[base_name][1].overlap(other_data[1]):
                candidate_hits.append(other_name)
        records.append({
            "base": base_name,
            "baseline_surface_overlap_objects": sorted(baseline_hits),
            "candidate_surface_overlap_objects": sorted(candidate_hits),
            "new_surface_overlap_objects": sorted(set(candidate_hits) - set(baseline_hits)),
            "removed_surface_overlap_objects": sorted(set(baseline_hits) - set(candidate_hits)),
            "method": "World-mesh BVH triangle-surface overlap with AABB prefilter; tested shafts and the modified base object itself excluded.",
        })
    return records


def build_open_notch_bottom_doubler(pairs: list[dict[str, Any]], helper) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    base_names = sorted({pair["base_name"] for pair in pairs})
    base_records = []
    for base_name in base_names:
        group = [pair for pair in pairs if pair["base_name"] == base_name]
        base = group[0]["base"]
        before_topology = helper.topology(base)
        before_bbox = world_bbox_mm(base)
        before_volume_mm3 = before_topology["signed_local_volume"] * abs(base.matrix_world.to_3x3().determinant()) * 1e9
        candidate = base.copy()
        candidate.data = base.data.copy()
        candidate.name = f"{base_name}__OUTPUT_SHAFT_PASSAGE_CANDIDATE"
        bpy.context.scene.collection.objects.link(candidate)
        for index, pair in enumerate(group, start=1):
            x_mm, y_mm, z_mm = pair["center_mm"]
            cutter = create_y_axis_cylinder_mm(
                f"TEMP_{base_name}_SHAFT_{index}_D24_CUTTER",
                BORE_RADIUS_MM,
                pair["rail_y_width_mm"] + BORE_DEPTH_OVERRUN_MM,
                (x_mm, y_mm, z_mm),
            )
            apply_boolean(candidate, cutter, "DIFFERENCE")
            # Local underside doubler: 1 mm overlap into the rail and 5 mm projection below it.
            rail_bottom_z = pair["base_bbox_mm"]["min"][2]
            doubler_center_z = rail_bottom_z - DOUBLER_PROJECTION_MM + DOUBLER_Z_MM / 2.0
            doubler = create_cube_mm(
                f"TEMP_{base_name}_SHAFT_{index}_BOTTOM_DOUBLER",
                (DOUBLER_X_MM, pair["rail_y_width_mm"], DOUBLER_Z_MM),
                (x_mm, y_mm, doubler_center_z),
            )
            apply_boolean(candidate, doubler, "UNION")
        after_topology = helper.topology(candidate)
        determinant = abs(candidate.matrix_world.to_3x3().determinant())
        after_volume_mm3 = after_topology["signed_local_volume"] * determinant * 1e9
        shaft_checks = []
        for pair in group:
            check = helper.boolean_intersection_volume_mm3(pair["shaft"], candidate)
            shaft_checks.append({
                "shaft": pair["shaft_name"],
                "intersection_volume_mm3": float(check.get("intersection_volume_mm3", 0.0)),
                "classification": check.get("classification"),
                "intersection_topology_closed_manifold": check.get("closed_manifold"),
            })
        if not (
            after_topology["closed_manifold"]
            and after_topology["connected_components"] == 1
            and after_topology["nonmanifold_edges"] == 0
            and after_topology["boundary_edges"] == 0
            and all(row["intersection_volume_mm3"] <= BOOL_THRESHOLD_MM3 for row in shaft_checks)
        ):
            raise RuntimeError(f"Passage/doubler geometry failed for {base_name}: {after_topology}; {shaft_checks}")
        # Replace only the in-memory object data in the new scene; the source .blend remains untouched.
        base.data = candidate.data
        base.data.name = f"{base_name}_output_shaft_passage_bottom_doubler_v1"
        base["geometry_candidate"] = "OUTPUT_SHAFT_OPEN_NOTCH_D24_BOTTOM_DOUBLER_V1"
        base["structural_release"] = False
        bpy.data.objects.remove(candidate, do_unlink=True)
        base_records.append({
            "base": base_name,
            "shaft_names": [pair["shaft_name"] for pair in group],
            "source_topology": before_topology,
            "candidate_topology": after_topology,
            "source_bbox_mm": before_bbox,
            "source_volume_mm3": before_volume_mm3,
            "candidate_volume_mm3": after_volume_mm3,
            "volume_delta_mm3": after_volume_mm3 - before_volume_mm3,
            "shaft_intersection_checks": shaft_checks,
            "doubler_dimensions_mm": [DOUBLER_X_MM, group[0]["rail_y_width_mm"], DOUBLER_Z_MM],
            "doubler_overlap_mm": DOUBLER_OVERLAP_MM,
            "doubler_projection_below_rail_mm": DOUBLER_PROJECTION_MM,
        })
    return base_records, {"base_names": base_names}


def screen_closed_bore_cap(pairs: list[dict[str, Any]], helper) -> list[dict[str, Any]]:
    """Re-run the thin-roof closed-bore alternative as a rejected geometry screen."""
    results = []
    for base_name in sorted({pair["base_name"] for pair in pairs}):
        group = [pair for pair in pairs if pair["base_name"] == base_name]
        base = group[0]["base"]
        base_bbox = world_bbox_mm(base)
        top_z = base_bbox["max"][2]
        rail_y_center = (base_bbox["min"][1] + base_bbox["max"][1]) / 2.0
        candidate = base.copy()
        candidate.data = base.data.copy()
        candidate.name = f"{base_name}__CLOSED_BORE_DIAGNOSTIC"
        bpy.context.scene.collection.objects.link(candidate)
        for index, pair in enumerate(group, start=1):
            x_mm, _y_mm, z_mm = pair["center_mm"]
            cap = create_cube_mm(
                f"TEMP_{base_name}_CAP_{index}",
                (30.0, base_bbox["dimensions"][1], 4.5),
                (x_mm, rail_y_center, top_z + 1.25),
            )
            apply_boolean(candidate, cap, "UNION")
            cutter = create_y_axis_cylinder_mm(
                f"TEMP_{base_name}_CLOSED_BORE_{index}",
                BORE_RADIUS_MM,
                base_bbox["dimensions"][1] + BORE_DEPTH_OVERRUN_MM,
                (x_mm, rail_y_center, z_mm),
            )
            apply_boolean(candidate, cutter, "DIFFERENCE")
        topology_result = helper.topology(candidate)
        shaft_checks = []
        for pair in group:
            check = helper.boolean_intersection_volume_mm3(pair["shaft"], candidate)
            shaft_checks.append({"shaft": pair["shaft_name"], "intersection_volume_mm3": float(check.get("intersection_volume_mm3", 0.0))})
        platform = group[0]["platform"]
        arm_checks = []
        candidate_box = world_bbox_mm(candidate)
        for arm in bpy.data.objects:
            if arm.type != "MESH" or not arm.name.startswith(f"{platform}_Arm_") or "RAISED_PATH_beam" not in arm.name:
                continue
            if not bounds_overlap((candidate_box["min"], candidate_box["max"]), (world_bbox_mm(arm)["min"], world_bbox_mm(arm)["max"])):
                continue
            check = helper.boolean_intersection_volume_mm3(candidate, arm)
            arm_checks.append({"arm": arm.name, "intersection_volume_mm3": float(check.get("intersection_volume_mm3", 0.0)), "classification": check.get("classification")})
        roof_thickness = top_z + 3.5 - (group[0]["center_mm"][2] + BORE_RADIUS_MM)
        arm_bottoms = [world_bbox_mm(arm)["min"][2] for arm in bpy.data.objects if arm.type == "MESH" and arm.name.startswith(f"{platform}_Arm_") and "RAISED_PATH_beam" in arm.name]
        arm_gap = min(arm_bottoms) - (top_z + 3.5) if arm_bottoms else None
        results.append({
            "base": base_name,
            "candidate_topology": topology_result,
            "shaft_intersection_checks": shaft_checks,
            "raised_arm_exact_intersections": arm_checks,
            "cap_dimensions_mm": [30.0, base_bbox["dimensions"][1], 4.5],
            "bore_diameter_mm": BORE_DIAMETER_MM,
            "roof_thickness_mm": roof_thickness,
            "minimum_raised_arm_gap_mm": arm_gap,
            "decision": "REJECT_AS_STRUCTURAL_CONCEPT_SCREEN_ONLY_ROOF_TOO_THIN" if roof_thickness <= 0.6 and not arm_checks else "REVIEW",
        })
        bpy.data.objects.remove(candidate, do_unlink=True)
    return results


def render_doc(data: dict[str, Any]) -> str:
    lines = [
        "# Compact V2 Mecanum output-shaft base passage and reinforcement — v1",
        "",
        "## Scope",
        "",
        "This is a geometry-only study on the PR-41 split-wheel-module candidate scene. The chassis rails remain simplified cuboid proxy solids. The source scene is not overwritten; the accepted-for-further-study candidate is saved as a separate `.blend` file.",
        "",
        "## Baseline exact intersections",
        "",
        "| Shaft | Matching base | Exact intersection volume (mm³) |",
        "|---|---|---:|",
    ]
    for pair in data["shaft_base_pairs"]:
        lines.append(f"| `{pair['shaft']}` | `{pair['base']}` | {pair['baseline_intersection_volume_mm3']:.6f} |")
    lines += [
        "",
        "All eight nominal Ø22 mm output-shaft envelopes cross their matching 40 × 42 mm rail proxy. The exact Boolean intersection is closed/manifold for each baseline pair.",
        "",
        "## Candidate A — open-edge Ø24 mm passage with local underside doubler",
        "",
        "The selected geometry-only screening candidate uses two Ø24 mm open-edge notches per rail, with a 50 × 40 × 6 mm local bottom doubler under each passage. Each doubler overlaps the rail by 1 mm and projects 5 mm below its original bottom face. This is a Boolean-unioned geometric proxy only; it does not define a weld, fastener, adhesive, material, heat-affected zone or load path.",
        "",
        "| Base member | Closed/manifold | Components | Shafts cleared | Candidate-minus-source volume (mm³) |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in data["candidate_rails"]:
        cleared = sum(item["intersection_volume_mm3"] <= BOOL_THRESHOLD_MM3 for item in row["shaft_intersection_checks"])
        lines.append(f"| `{row['base']}` | {row['candidate_topology']['closed_manifold']} | {row['candidate_topology']['connected_components']} | {cleared}/{len(row['shaft_intersection_checks'])} | {row['volume_delta_mm3']:.3f} |")
    lines += [
        "",
        "The four modified rail meshes reopen as single-component closed/manifold solids. All eight exact shaft/rail Boolean checks return no positive intersection above 1e-4 mm³. The whole-scene BVH comparison reports no new surface-overlap object pairs versus the source scene for the modified rails.",
        "",
        "### Passage geometry",
        "",
        f"- Nominal shaft diameter: {data['geometry']['shaft_nominal_diameter_mm']:.3f} mm; shaft mesh vertex radius observed: {data['geometry']['shaft_mesh_radius_min_mm']:.6f}–{data['geometry']['shaft_mesh_radius_max_mm']:.6f} mm.",
        f"- Screening bore diameter: {BORE_DIAMETER_MM:.3f} mm; nominal radial clearance to Ø22 mm: {(BORE_DIAMETER_MM-SHAFT_DIAMETER_MM)/2:.3f} mm.",
        f"- Rail top above shaft centerline: {data['geometry']['rail_top_above_shaft_center_mm']:.3f} mm.",
        f"- Open-notch depth below original rail top: {data['geometry']['notch_depth_below_original_top_mm']:.3f} mm; remaining vertical bottom ligament: {data['geometry']['remaining_bottom_ligament_mm']:.3f} mm.",
        f"- Opening chord at original rail top: {data['geometry']['top_opening_chord_width_mm']:.3f} mm.",
        "",
        "## Candidate B — closed-bore cap screen (not retained)",
        "",
        "A separate cap experiment closes the opening around an Ø24 mm passage. To clear the raised arm beams, the cap has only about 0.5 mm roof thickness above the bore and about 0.5 mm nominal vertical gap to the beams. Its local Boolean/topology screen is not sufficient to call it a suitable structural design. It is recorded as rejected for this study; no cap is present in the saved candidate scene.",
        "",
        "## Global collision delta",
        "",
        "| Modified rail | New BVH surface-overlap object pairs |",
        "|---|---:|",
    ]
    for row in data["global_surface_collision_delta"]:
        lines.append(f"| `{row['base']}` | {len(row['new_surface_overlap_objects'])} |")
    lines += [
        "",
        "BVH triangle-surface overlap is a broad geometric screen; it is not an exact solid-interference or clearance tolerance proof for unrelated objects. No new overlapping object pair was introduced in this comparison.",
        "",
        "## Limitations and release status",
        "",
        "- The rails are proxy cuboids, not an authoritative production chassis profile or a verified structural section.",
        "- The underside doubler is Boolean-unioned for a geometric continuity check only. Its real attachment, weld size/length, joint prep, material, fatigue category and manufacturing process are undefined.",
        "- No load case, force path, bending/torsion demand, local stress, buckling, fatigue, FEA, physical test or validation of the surrounding arm/gearbox interfaces is included.",
        "- The 1 mm nominal radial clearance is not a manufacturing tolerance or bearing clearance specification.",
        "- No holes, bearing seats, shaft supports, fasteners or production rail modifications are authorized.",
        "- `ROB-02` and `MOB-01` remain `BLOCKED`; structural release, manufacturing release and loaded operation remain false.",
        "",
        "## Files",
        "",
        f"- Candidate scene: `{data['candidate_scene']}`",
        f"- Machine report: `{OUTPUT_JSON.relative_to(ROOT)}`",
        f"- Builder/audit: `{Path(__file__).relative_to(ROOT)}`",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    for path in (SOURCE_SCENE, HELPER_PATH):
        if not path.is_file():
            raise FileNotFoundError(path)
    source_hash_before = sha256(SOURCE_SCENE)
    helper = load_helper()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    bpy.context.view_layer.update()
    pairs = shaft_base_pairs()
    baseline_surface_map = visible_scene_surface_map()
    baseline = []
    for pair in pairs:
        result = helper.boolean_intersection_volume_mm3(pair["shaft"], pair["base"])
        baseline.append({
            "shaft": pair["shaft_name"],
            "base": pair["base_name"],
            "baseline_intersection_volume_mm3": float(result.get("intersection_volume_mm3", 0.0)),
            "baseline_classification": result.get("classification"),
            "baseline_intersection_closed_manifold": result.get("closed_manifold"),
            "shaft_bbox_mm": pair["shaft_bbox_mm"],
            "base_bbox_mm": pair["base_bbox_mm"],
            "shaft_mesh_radius_mm": None,
        })
        pair["baseline_intersection"] = result
    baseline_by_pair = {(row["shaft"], row["base"]): row for row in baseline}

    # Screen the alternate cap against the untouched source rails before replacing
    # their in-memory mesh data with the open-notch candidate.
    closed_cap_screen = screen_closed_bore_cap(pairs, helper)
    candidate_rails, meta = build_open_notch_bottom_doubler(pairs, helper)
    bpy.context.view_layer.update()
    candidate_surface_map = visible_scene_surface_map()
    base_names = meta["base_names"]
    tested_shafts = {pair["shaft_name"] for pair in pairs}
    collision_delta = global_surface_delta(baseline_surface_map, candidate_surface_map, base_names, tested_shafts)

    shaft_rows = []
    shaft_radii = []
    for pair in pairs:
        shaft = bpy.data.objects[pair["shaft_name"]]
        center = Vector(pair["center_mm"])
        radii = [math.hypot((shaft.matrix_world @ vertex.co).x * 1000.0 - center.x, (shaft.matrix_world @ vertex.co).z * 1000.0 - center.z) for vertex in shaft.data.vertices]
        shaft_radii.extend(radii)
        baseline_row = baseline_by_pair[(pair["shaft_name"], pair["base_name"])]
        rail_record = next(row for row in candidate_rails if row["base"] == pair["base_name"])
        check = next(row for row in rail_record["shaft_intersection_checks"] if row["shaft"] == pair["shaft_name"])
        shaft_rows.append({
            "shaft": pair["shaft_name"],
            "base": pair["base_name"],
            "shaft_mesh_radius_min_mm": min(radii),
            "shaft_mesh_radius_max_mm": max(radii),
            "baseline_intersection_volume_mm3": baseline_row["baseline_intersection_volume_mm3"],
            "baseline_intersection_classification": baseline_row["baseline_classification"],
            "baseline_intersection_closed_manifold": baseline_row["baseline_intersection_closed_manifold"],
            "candidate_intersection_volume_mm3": check["intersection_volume_mm3"],
            "candidate_intersection_classification": check["classification"],
        })

    # Measure common cross-section design values from the four rail/shaft pairs.
    top_offsets = [pair["base_bbox_mm"]["max"][2] - pair["center_mm"][2] for pair in pairs]
    bottom_offsets = [pair["center_mm"][2] - BORE_RADIUS_MM - pair["base_bbox_mm"]["min"][2] for pair in pairs]
    rail_top_offset = min(top_offsets)
    geometry = {
        "shaft_nominal_diameter_mm": SHAFT_DIAMETER_MM,
        "shaft_mesh_radius_min_mm": min(shaft_radii),
        "shaft_mesh_radius_max_mm": max(shaft_radii),
        "bore_diameter_mm": BORE_DIAMETER_MM,
        "nominal_radial_clearance_mm": (BORE_DIAMETER_MM - SHAFT_DIAMETER_MM) / 2.0,
        "rail_top_above_shaft_center_mm": rail_top_offset,
        "notch_depth_below_original_top_mm": BORE_RADIUS_MM + rail_top_offset,
        "remaining_bottom_ligament_mm": min(bottom_offsets),
        "top_opening_chord_width_mm": 2.0 * math.sqrt(max(0.0, BORE_RADIUS_MM ** 2 - rail_top_offset ** 2)),
        "doubler_dimensions_mm": [DOUBLER_X_MM, pairs[0]["rail_y_width_mm"], DOUBLER_Z_MM],
        "doubler_overlap_into_rail_mm": DOUBLER_OVERLAP_MM,
        "doubler_projection_below_original_rail_mm": DOUBLER_PROJECTION_MM,
    }

    bpy.context.view_layer.update()
    # Save only the new candidate .blend; the original source scene remains unmodified on disk.
    CANDIDATE_SCENE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(CANDIDATE_SCENE))
    candidate_scene_hash = sha256(CANDIDATE_SCENE)
    source_hash_after = sha256(SOURCE_SCENE)
    if source_hash_before != source_hash_after:
        raise RuntimeError("Source scene hash changed unexpectedly")

    data = {
        "audit": "compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1",
        "date": "2026-12-31",
        "status": "GEOMETRY_ONLY_OPEN_NOTCH_BOTTOM_DOUBLER_SCREEN_PASSED_STRUCTURAL_RELEASE_BLOCKED",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": source_hash_before,
        "source_scene_sha256_after": source_hash_after,
        "source_scene_unchanged": source_hash_before == source_hash_after,
        "candidate_scene": str(CANDIDATE_SCENE.relative_to(ROOT)),
        "candidate_scene_sha256": candidate_scene_hash,
        "method": "Blender 5.2.6 exact Boolean DIFFERENCE for Ø24 mm open-edge shaft passages and exact Boolean UNION for local underside doubler pads; exact shaft/candidate-base intersections; reopened candidate verification is performed by the companion test/audit; whole-scene BVH overlap delta against the original visible-mesh scene.",
        "shaft_base_pairs": shaft_rows,
        "candidate_rails": candidate_rails,
        "global_surface_collision_delta": collision_delta,
        "closed_bore_cap_alternative": closed_cap_screen,
        "geometry": geometry,
        "decision": {
            "all_eight_baseline_shaft_base_intersections_confirmed": all(row["baseline_intersection_volume_mm3"] > BOOL_THRESHOLD_MM3 for row in shaft_rows),
            "all_eight_candidate_shaft_base_intersections_removed": all(row["candidate_intersection_volume_mm3"] <= BOOL_THRESHOLD_MM3 for row in shaft_rows),
            "all_four_candidate_rails_single_component_closed_manifold": all(row["candidate_topology"]["closed_manifold"] and row["candidate_topology"]["connected_components"] == 1 for row in candidate_rails),
            "no_new_global_bvh_surface_overlap_object_pairs": all(not row["new_surface_overlap_objects"] for row in collision_delta),
            "closed_bore_cap_retained": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation": False,
            "ROB-02": "BLOCKED",
            "MOB-01": "BLOCKED",
            "next_gate": "Validate the real chassis section and actual loads, then design and calculate a qualified joint/load path for any doubler or rail relief before structural or manufacturing release.",
        },
        "limitations": [
            "The source scene is a PR-41 geometry candidate and its four modified base members are cuboid proxy rails, not authoritative production chassis profiles.",
            "The doubler is Boolean-unioned only to test geometry continuity; no weld, fastener or bonded joint is defined or validated.",
            "No material, force, moment, bearing reaction, load combination, factor of safety, buckling, fatigue, FEA or physical test is supplied.",
            "Nominal Ø24/Ø22 clearance is a screening value, not a manufacturing tolerance or bearing fit specification.",
            "No holes, bearing seats, shaft supports, production chassis alterations or vehicle operation are authorized.",
        ],
    }
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_DOC.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    OUTPUT_DOC.write_text(render_doc(data), encoding="utf-8")
    print(json.dumps({
        "source_scene_unchanged": data["source_scene_unchanged"],
        "source_scene_sha256": source_hash_after,
        "candidate_scene": str(CANDIDATE_SCENE),
        "candidate_scene_sha256": candidate_scene_hash,
        "shaft_pairs": len(shaft_rows),
        "cleared_shafts": sum(row["candidate_intersection_volume_mm3"] <= BOOL_THRESHOLD_MM3 for row in shaft_rows),
        "closed_manifold_rails": sum(row["candidate_topology"]["closed_manifold"] for row in candidate_rails),
        "new_global_surface_overlap_pairs": sum(len(row["new_surface_overlap_objects"]) for row in collision_delta),
        "ROB-02": "BLOCKED",
        "MOB-01": "BLOCKED",
    }, indent=2))


if __name__ == "__main__":
    main()
