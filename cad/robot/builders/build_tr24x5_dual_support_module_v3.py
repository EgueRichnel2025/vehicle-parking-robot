#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a V3 paired TR24x5 module with two 20/47 output bevel reductions.

The V2 assembly is retained untouched. V3 replaces the six schematic bevel
cylinders with smooth, toothless pitch-cone envelopes: the two lateral output
pairs become 20/47 at module 1.5, while the central input pair remains 20/20
at module 2.5. This is packaging geometry only, not a rated gear design.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2/tr24x5_dual_support_module_v2.blend"
BASE_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2/tr24x5_dual_support_module_v2.json"
GEAR_SCREEN = ROOT / "simulation/results/tr24x5_bevel_ratio_architectures_v1/tr24x5_bevel_ratio_architectures_v1.json"
CASE = "tr24x5_dual_support_module_v3"
OUT = ROOT / "cad/assemblies/vehicle-robot" / CASE
RENDER = OUT / "renders"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
META = OUT / f"{CASE}.json"
OUT.mkdir(parents=True, exist_ok=True)
RENDER.mkdir(parents=True, exist_ok=True)

GEAR_PLANE_Y = -263.0
GEAR_Z = 12.0
SCREW_X = (-440.0, 0.0)
PINION_TEETH = 20
GEAR_TEETH = 47
REDUCTION_MODULE = 1.5
REDUCTION_FACE = 8.0
CENTRAL_MODULE = 2.5
CENTRAL_TEETH = 20
CENTRAL_FACE = 10.0
CASE_RADIAL_CLEARANCE = 4.0
CASE_Y_LENGTH = 58.0
CROSS_SHAFT_LENGTH = 516.5
CROSS_SHAFT_LEFT = -478.25
CROSS_SHAFT_RIGHT = 38.25
END_RETAINER_CENTRES = (-476.75, 36.75)
MESH_SEGMENTS = 96


def material_by_name(name: str):
    material = bpy.data.materials.get(name)
    if material is None:
        material = bpy.data.materials.new(name)
        material.diffuse_color = (0.95, 0.58, 0.16, 1.0)
        material.metallic = 0.45
        material.roughness = 0.25
    return material


def bevel_pair_geometry(module: float, z_pinion: int, z_gear: int, face_width: float) -> dict:
    delta_p = math.atan2(z_pinion, z_gear)
    delta_g = math.pi / 2.0 - delta_p
    cone_distance = 0.5 * module * math.hypot(z_pinion, z_gear)
    if face_width <= 0 or face_width > cone_distance / 3.0:
        raise ValueError("bevel face width exceeds cone-distance / 3 screen")
    return {
        "module_mm": module,
        "teeth_pinion": z_pinion,
        "teeth_gear": z_gear,
        "ratio": z_gear / z_pinion,
        "pitch_cone_pinion_deg": math.degrees(delta_p),
        "pitch_cone_gear_deg": math.degrees(delta_g),
        "cone_distance_mm": cone_distance,
        "face_width_mm": face_width,
        "pitch_diameter_pinion_mm": module * z_pinion,
        "pitch_diameter_gear_mm": module * z_gear,
        "approx_outside_diameter_pinion_mm": module * z_pinion + 2.0 * module * math.cos(delta_p),
        "approx_outside_diameter_gear_mm": module * z_gear + 2.0 * module * math.cos(delta_g),
        "pinion_axial_base_offset_mm": cone_distance * math.cos(delta_p),
        "pinion_axial_face_length_mm": face_width * math.cos(delta_p),
        "gear_axial_base_offset_mm": cone_distance * math.cos(delta_g),
        "gear_axial_face_length_mm": face_width * math.cos(delta_g),
    }


def local_bevel_point(axis: str, outward_sign: int, slant_distance: float, radius: float, angle: float) -> tuple[float, float, float]:
    axial = outward_sign * slant_distance
    radial_a = radius * math.cos(angle)
    radial_b = radius * math.sin(angle)
    if axis == "X":
        return (axial, radial_a, radial_b)
    if axis == "Y":
        return (radial_a, axial, radial_b)
    raise ValueError(f"Unsupported bevel axis: {axis}")


def create_toothless_pitch_cone(
    name: str,
    axis: str,
    apex: tuple[float, float, float],
    outward_sign: int,
    module: float,
    teeth_pinion: int,
    teeth_gear: int,
    member: str,
    face_width: float,
    bore_diameter: float,
    material,
) -> bpy.types.Object:
    """Create an annular frustum whose outside follows the theoretical pitch cone."""
    if member not in ("pinion", "gear"):
        raise ValueError("member must be 'pinion' or 'gear'")
    delta_p = math.atan2(teeth_pinion, teeth_gear)
    delta = delta_p if member == "pinion" else math.pi / 2.0 - delta_p
    cone_distance = 0.5 * module * math.hypot(teeth_pinion, teeth_gear)
    t0, t1 = cone_distance - face_width, cone_distance
    bore_r = bore_diameter / 2.0
    vertices: list[tuple[float, float, float]] = []
    # Four circumferential rings: inner/outer radial boundary at both face planes.
    for t in (t0, t1):
        pitch_r = t * math.sin(delta)
        if pitch_r <= bore_r:
            raise ValueError(f"Bore is too large for {name}")
        for r in (pitch_r, bore_r):
            for i in range(MESH_SEGMENTS):
                theta = 2.0 * math.pi * i / MESH_SEGMENTS
                vertices.append(local_bevel_point(axis, outward_sign, t * math.cos(delta), r, theta))
    # ring index: station0 outer=0, station0 bore=1, station1 outer=2, station1 bore=3
    def idx(ring: int, i: int) -> int:
        return ring * MESH_SEGMENTS + (i % MESH_SEGMENTS)
    faces = []
    for i in range(MESH_SEGMENTS):
        j = (i + 1) % MESH_SEGMENTS
        faces.append((idx(0, i), idx(0, j), idx(2, j), idx(2, i)))  # pitch-cone outside
        faces.append((idx(1, j), idx(1, i), idx(3, i), idx(3, j)))  # bore wall
        faces.append((idx(0, j), idx(0, i), idx(1, i), idx(1, j)))  # inner annular face
        faces.append((idx(2, i), idx(2, j), idx(3, j), idx(3, i)))  # outer annular face
    mesh = bpy.data.meshes.new(name + " | toothless pitch-cone mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = apex
    obj.data.materials.append(material)
    obj["gear_type"] = "straight bevel gear blank; theoretical pitch-cone annulus only"
    obj["module_mm"] = module
    obj["teeth"] = teeth_pinion if member == "pinion" else teeth_gear
    obj["mating_teeth"] = teeth_gear if member == "pinion" else teeth_pinion
    obj["ratio"] = z_gear_ratio = teeth_gear / teeth_pinion
    obj["pitch_cone_angle_deg"] = math.degrees(delta)
    obj["cone_distance_mm"] = cone_distance
    obj["face_width_mm"] = face_width
    obj["bore_diameter_mm"] = bore_diameter
    obj["tooth_geometry"] = "not modelled"
    # The default surface follows the pitch cone exactly; this intentionally
    # avoids inventing involute teeth, backlash or a certified contact pattern.
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def create_pitch_circle_marker(name: str, axis: str, apex: tuple[float, float, float], outward_sign: int,
                               module: float, z_pinion: int, z_gear: int, member: str, material) -> bpy.types.Object:
    geo = bevel_pair_geometry(module, z_pinion, z_gear, REDUCTION_FACE if module == REDUCTION_MODULE else CENTRAL_FACE)
    if member == "pinion":
        delta = math.radians(geo["pitch_cone_pinion_deg"])
        outer_d = geo["approx_outside_diameter_pinion_mm"]
    else:
        delta = math.radians(geo["pitch_cone_gear_deg"])
        outer_d = geo["approx_outside_diameter_gear_mm"]
    cone_distance = geo["cone_distance_mm"]
    pitch_radius = cone_distance * math.sin(delta)
    outside_radius = outer_d / 2.0
    marker_radius = max(pitch_radius, outside_radius)
    axial = outward_sign * cone_distance * math.cos(delta)
    if axis == "Y":
        location = (apex[0], apex[1] + axial, apex[2])
        rotation = (math.pi / 2.0, 0.0, 0.0)
    else:
        location = (apex[0] + axial, apex[1], apex[2])
        rotation = (0.0, math.pi / 2.0, 0.0)
    bpy.ops.mesh.primitive_torus_add(
        major_segments=96, minor_segments=12,
        location=location, major_radius=marker_radius, minor_radius=0.55,
    )
    marker = bpy.context.object
    marker.name = name
    marker.rotation_euler = rotation
    marker.data.materials.append(material)
    marker["marker_status"] = "approximate outside-diameter ring; not gear teeth"
    return marker


def parent_world_preserved(obj: bpy.types.Object, parent: bpy.types.Object) -> None:
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world


def create_rod(name: str, a: tuple[float, float, float], b: tuple[float, float, float], radius: float, material):
    start, end = Vector(a), Vector(b)
    direction = end - start
    midpoint = (start + end) / 2.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=radius, depth=direction.length, location=midpoint)
    rod = bpy.context.object
    rod.name = name
    rod.rotation_mode = "QUATERNION"
    rod.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direction.normalized())
    rod.data.materials.append(material)
    for face in rod.data.polygons:
        face.use_smooth = True
    return rod


def create_wireframe_case(name: str, centre: tuple[float, float, float], dimensions: tuple[float, float, float], material):
    half = [value / 2.0 for value in dimensions]
    corners = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                corners.append((centre[0] + sx * half[0], centre[1] + sy * half[1], centre[2] + sz * half[2]))
    edges = []
    for i, p in enumerate(corners):
        for j, q in enumerate(corners):
            if j <= i:
                continue
            if sum(abs(p[k] - q[k]) > 1e-8 for k in range(3)) == 1:
                edges.append((p, q))
    rods = [create_rod(f"{name} | envelope edge {i+1:02d}", a, b, 0.65, material) for i, (a, b) in enumerate(edges)]
    return rods


def add_text(label: str, location: tuple[float, float, float], size: float = 6.5):
    curve = bpy.data.curves.new("Annotation | " + label, "FONT")
    curve.body = label
    curve.size = size
    curve.extrude = 0.02
    obj = bpy.data.objects.new("V3 annotation | " + label, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    material = bpy.data.materials.get("Steel | shaft and journals")
    if material:
        curve.materials.append(material)
    return obj


def update_crossshaft_and_retainers() -> dict:
    shaft = bpy.data.objects.get("Cross shaft | main bar Ø18 x 496")
    if shaft is None:
        raise RuntimeError("V2 cross-shaft main bar is missing")
    # The cylinder mesh is stored along its local Z axis and rotated onto
    # world X. Stretch local mesh Z, not the world-space dimensions property.
    # Setting dimensions.x here would scale the radial X dimension and leave
    # the actual shaft along the wrong axis.
    for vertex in shaft.data.vertices:
        vertex.co.z *= CROSS_SHAFT_LENGTH / 496.0
    shaft.data.update()
    shaft.location.x = -220.0
    shaft.name = "Cross shaft | main bar Ø18 x 516.5 V3 extended for bevel pinions"

    retainers = [obj for obj in bpy.data.objects if obj.name.startswith("Cross shaft | end retainer X")]
    if len(retainers) != 2:
        raise RuntimeError(f"Expected two cross-shaft end retainers, got {len(retainers)}")
    retainers.sort(key=lambda obj: obj.location.x)
    retainer_centres = []
    for obj, x, side in zip(retainers, END_RETAINER_CENTRES, ("left", "right")):
        # Appended detail-scene primitives contain their original placement in
        # mesh coordinates and keep an origin at (0,27,0). Translate vertices
        # rather than moving the object origin (which would double-translate).
        current_centre = sum(vertex.co.x for vertex in obj.data.vertices) / len(obj.data.vertices)
        shift = x - current_centre
        for vertex in obj.data.vertices:
            vertex.co.x += shift
        obj.data.update()
        obj.name = f"Cross shaft | {side} bevel pinion end retainer X{x:+.2f}"
        retainer_centres.append(x)
    return {
        "old_crossshaft_span_mm": 496.0,
        "new_crossshaft_span_mm": CROSS_SHAFT_LENGTH,
        "new_crossshaft_bounds_x_mm": [CROSS_SHAFT_LEFT, CROSS_SHAFT_RIGHT],
        "end_retainers_x_mm": retainer_centres,
        "extension_each_end_mm": 7.25,
        "bearing_stations_x_mm": [-420.0, -250.0, -236.0, -20.0],
    }


def create_v3_gears() -> dict:
    old_names = [
        "Screw 1 | TR24x5 stepped shaft | bevel gear blank m2.5 z20 schematic",
        "Screw 2 | TR24x5 stepped shaft | bevel gear blank m2.5 z20 schematic",
        "Cross shaft | left output bevel blank m2.5 z20",
        "Cross shaft | central input bevel blank m2.5 z20",
        "Cross shaft | right output bevel blank m2.5 z20",
        "Motor input | mating bevel gear blank m2.5 z20",
    ]
    for name in old_names:
        obj = bpy.data.objects.get(name)
        if obj is None:
            raise RuntimeError(f"V2 schematic bevel blank missing: {name}")
        bpy.data.objects.remove(obj, do_unlink=True)

    gear_material = material_by_name("Bevel gear | blank envelope only")
    gear_objects = []
    gear_pairs = []

    # Two lateral reductions: small pinions on the extended cross-shaft; large
    # output wheels on the two screw axes. Screw gear origins lie on the screw
    # axis so the V1 prescribed screw motion remains coaxial.
    for index, x in enumerate(SCREW_X):
        screw_label = "Screw 1" if index == 0 else "Screw 2"
        cross_label = "left" if index == 0 else "right"
        cross_sign = -1 if index == 0 else 1
        screw_obj = create_toothless_pitch_cone(
            f"V3 {screw_label} | output bevel wheel 47T m1.5 | toothless pitch cone",
            "Y", (x, GEAR_PLANE_Y, GEAR_Z), -1,
            REDUCTION_MODULE, PINION_TEETH, GEAR_TEETH, "gear", REDUCTION_FACE,
            18.5, gear_material,
        )
        screw_ring = create_pitch_circle_marker(
            f"V3 {screw_label} | 47T approximate outside-diameter rim",
            "Y", (x, GEAR_PLANE_Y, GEAR_Z), -1,
            REDUCTION_MODULE, PINION_TEETH, GEAR_TEETH, "gear", gear_material,
        )
        root_name = "ROOT | rotating TR24x5 screw | paired" if index == 0 else "ROOT | rotating TR24x5 screw"
        root = bpy.data.objects.get(root_name)
        if root is None:
            raise RuntimeError(f"Missing kinematic screw root {root_name}")
        parent_world_preserved(screw_obj, root)
        parent_world_preserved(screw_ring, root)

        pinion = create_toothless_pitch_cone(
            f"V3 Cross shaft | {cross_label} output pinion 20T m1.5 | toothless pitch cone",
            "X", (x, GEAR_PLANE_Y, GEAR_Z), cross_sign,
            REDUCTION_MODULE, PINION_TEETH, GEAR_TEETH, "pinion", REDUCTION_FACE,
            18.0, gear_material,
        )
        pinion_ring = create_pitch_circle_marker(
            f"V3 Cross shaft | {cross_label} 20T approximate outside-diameter rim",
            "X", (x, GEAR_PLANE_Y, GEAR_Z), cross_sign,
            REDUCTION_MODULE, PINION_TEETH, GEAR_TEETH, "pinion", gear_material,
        )
        gear_objects.extend((screw_obj, screw_ring, pinion, pinion_ring))
        gear_pairs.append({
            "pair": cross_label,
            "ratio": GEAR_TEETH / PINION_TEETH,
            "small_pinion": pinion.name,
            "large_wheel": screw_obj.name,
            "axis_intersection_mm": [x, GEAR_PLANE_Y, GEAR_Z],
            "pinion_outward_sign": cross_sign,
            "wheel_outward_sign": -1,
        })

    # Retain a 1:1 central bevel input stage. It carries the sum of the two
    # reduced branches but no longer performs the 2.35:1 reduction itself.
    central = create_toothless_pitch_cone(
        "V3 Cross shaft | central input bevel gear 20T m2.5 | 1to1 toothless pitch cone",
        "X", (-220.0, GEAR_PLANE_Y, GEAR_Z), 1,
        CENTRAL_MODULE, CENTRAL_TEETH, CENTRAL_TEETH, "gear", CENTRAL_FACE,
        18.0, gear_material,
    )
    central_ring = create_pitch_circle_marker(
        "V3 Cross shaft | central 20T approximate outside-diameter rim",
        "X", (-220.0, GEAR_PLANE_Y, GEAR_Z), 1,
        CENTRAL_MODULE, CENTRAL_TEETH, CENTRAL_TEETH, "gear", gear_material,
    )
    motor = create_toothless_pitch_cone(
        "V3 Motor input | mating bevel pinion 20T m2.5 | 1to1 toothless pitch cone",
        "Y", (-220.0, GEAR_PLANE_Y, GEAR_Z), -1,
        CENTRAL_MODULE, CENTRAL_TEETH, CENTRAL_TEETH, "pinion", CENTRAL_FACE,
        16.0, gear_material,
    )
    motor_ring = create_pitch_circle_marker(
        "V3 Motor input | 20T approximate outside-diameter rim",
        "Y", (-220.0, GEAR_PLANE_Y, GEAR_Z), -1,
        CENTRAL_MODULE, CENTRAL_TEETH, CENTRAL_TEETH, "pinion", gear_material,
    )
    gear_objects.extend((central, central_ring, motor, motor_ring))
    return {
        "removed_legacy_bevel_blanks": old_names,
        "new_gear_object_count": len(gear_objects),
        "new_gear_objects": [obj.name for obj in gear_objects],
        "lateral_reduction_pairs": gear_pairs,
        "central_input_pair": {
            "ratio": 1.0,
            "pinion_teeth": CENTRAL_TEETH,
            "gear_teeth": CENTRAL_TEETH,
            "module_mm": CENTRAL_MODULE,
            "face_width_mm": CENTRAL_FACE,
            "axis_intersection_mm": [-220.0, GEAR_PLANE_Y, GEAR_Z],
        },
        "tooth_model": "all gear bodies are smooth, toothless annular pitch-cone envelopes; outside-diameter rims are approximate markers only",
    }


def remove_legacy_right_angle_cases() -> None:
    for name in (
        "Synchronising drive | left right-angle gearbox envelope",
        "Synchronising drive | right right-angle gearbox envelope",
    ):
        obj = bpy.data.objects.get(name)
        if obj:
            bpy.data.objects.remove(obj, do_unlink=True)


def add_drive_envelopes() -> dict:
    housing_material = material_by_name("Housing | machined concept")
    radial_size = 1.5 * GEAR_TEETH + 2.0 * 1.5 * math.cos(math.radians(66.9476)) + 2.0 * CASE_RADIAL_CLEARANCE
    side_cases = []
    for side, x in zip(("left", "right"), SCREW_X):
        rods = create_wireframe_case(
            f"V3 {side} lateral gearbox guard envelope 79.67 x 58 x 79.67 (wireframe only)",
            (x, GEAR_PLANE_Y, GEAR_Z), (radial_size, CASE_Y_LENGTH, radial_size), housing_material,
        )
        side_cases.append({
            "side": side,
            "centre_mm": [x, GEAR_PLANE_Y, GEAR_Z],
            "outer_dimensions_mm": [radial_size, CASE_Y_LENGTH, radial_size],
            "wireframe_rod_count": len(rods),
        })
        add_text(f"{side.upper()} OUTPUT 20/47  |  i=2.35", (x - 42.0, GEAR_PLANE_Y - 3.0, 61.0), 5.2)
    add_text("CENTRAL INPUT 20/20  |  i=1.00", (-260.0, GEAR_PLANE_Y - 3.0, 68.0), 6.0)
    return {
        "side_cases": side_cases,
        "radial_size_mm": radial_size,
        "radial_clearance_each_side_mm": CASE_RADIAL_CLEARANCE,
        "case_to_foundation_top_gap_mm": 4.162667253854096,
        "construction": "12-edge wireframe guard envelope only; no solid housing walls, seals, fasteners or structural mounts are designed",
    }


def update_v3_metadata(gear_info: dict, shaft_info: dict, case_info: dict) -> dict:
    base = json.loads(BASE_META.read_text(encoding="utf-8"))
    screen = json.loads(GEAR_SCREEN.read_text(encoding="utf-8"))
    selected = next(
        item for item in screen["architectures"]
        if item["architecture_id"] == "reduction_at_two_lateral_outputs" and item["module_mm"] == 1.5
    )
    base.update({
        "study": CASE,
        "status": "V3_TWIN_20_47_SIDE_REDUCTIONS_WITH_TOOTHLESS_PITCH_CONE_ENVELOPES_NOT_GEAR_RATING",
        "parent_assembly": str(BASE.relative_to(ROOT)),
        "gear_architecture": {
            "overall_motor_to_screw_ratio": 2.35,
            "target_ratio": 2.342359224210625,
            "ratio_error_percent": 0.3262,
            "actual_integer_tooth_ratio": "47/20",
            "reduction_location": "two lateral output bevel meshes, one per screw",
            "lateral_output_pairs": {
                "pinion_teeth": 20,
                "gear_teeth": 47,
                "module_mm": 1.5,
                "face_width_mm": 8.0,
                "pitch_diameter_pinion_mm": 30.0,
                "pitch_diameter_gear_mm": 70.5,
                "approx_outside_diameter_gear_mm": 71.6746654923,
                "pitch_cone_pinion_deg": 23.052,
                "pitch_cone_gear_deg": 66.948,
                "cone_distance_mm": 38.279,
            },
            "central_input_pair": {
                "pinion_teeth": 20,
                "gear_teeth": 20,
                "module_mm": 2.5,
                "face_width_mm": 10.0,
                "ratio": 1.0,
            },
            "motor_peak_speed_rpm_at_8s_trajectory": 1504.893,
            "lift_time_at_1500rpm_limit_s": 8.026096,
            "gear_toothed_geometry": "not modelled; imported mesh objects are smooth annular pitch-cone envelopes",
        },
        "updated_drive_geometry": {
            **base["updated_drive_geometry"],
            "cross_shaft_length_mm": CROSS_SHAFT_LENGTH,
            "cross_shaft_bounds_x_mm": [CROSS_SHAFT_LEFT, CROSS_SHAFT_RIGHT],
            "cross_shaft_support_stations_x_mm": [-420.0, -250.0, -236.0, -20.0],
            "cross_shaft_gear_stations_x_mm": [-440.0, -220.0, 0.0],
            "cross_shaft_extension_each_end_vs_V2_mm": 7.25,
            "overall_motor_to_screw_ratio": 2.35,
            "lateral_reduction_module_mm": 1.5,
            "lateral_reduction_teeth": [20, 47],
        },
        "gear_integration": gear_info,
        "cross_shaft_extension": shaft_info,
        "geometry_audit_v3": {
            "cross_shaft_world_bounds_mm": {
                "x": [CROSS_SHAFT_LEFT, CROSS_SHAFT_RIGHT],
                "y": [GEAR_PLANE_Y - 9.0, GEAR_PLANE_Y + 9.0],
                "z": [GEAR_Z - 9.0, GEAR_Z + 9.0],
            },
            "cross_shaft_dimensions_mm": [CROSS_SHAFT_LENGTH, 18.0, 18.0],
            "end_retainer_centres_x_mm": list(END_RETAINER_CENTRES),
            "end_retainer_x_bounds_mm": [[CROSS_SHAFT_LEFT, CROSS_SHAFT_LEFT + 3.0], [CROSS_SHAFT_RIGHT - 3.0, CROSS_SHAFT_RIGHT]],
            "cross_shaft_support_stations_x_mm": [-420.0, -250.0, -236.0, -20.0],
            "lateral_gear_axis_intersections_mm": [[-440.0, GEAR_PLANE_Y, GEAR_Z], [0.0, GEAR_PLANE_Y, GEAR_Z]],
            "central_gear_axis_intersection_mm": [-220.0, GEAR_PLANE_Y, GEAR_Z],
            "lateral_gear_case_radial_size_mm": case_info["radial_size_mm"],
            "lateral_gear_case_y_length_mm": CASE_Y_LENGTH,
            "lateral_gear_case_to_foundation_top_gap_mm": case_info["case_to_foundation_top_gap_mm"],
            "audit_scope": "Blender mesh world-space bounds and first-pass pitch-cone envelope checks; not tolerance, contact, or structural validation",
        },
        "gear_guard_envelopes": case_info,
        "gear_architecture_screen": {
            "source": str(GEAR_SCREEN.relative_to(ROOT)),
            "selected_candidate": selected["architecture_id"] + " / module 1.5",
            "analytical_worst_arm_Lewis_MPa_reduction_mesh": next(
                load["reduction_mesh"]["Lewis_controlling_member_MPa"]
                for load in selected["load_cases"] if load["case_id"] == "analytical_worst_arm"
            ),
            "analytical_worst_arm_Lewis_MPa_central_1to1_mesh": next(
                load["central_1to1_mesh"]["Lewis_controlling_member_MPa"]
                for load in selected["load_cases"] if load["case_id"] == "analytical_worst_arm"
            ),
            "screen_status": "comparative Lewis/package screen only",
        },
        "files": {
            "blend": str(BLEND.relative_to(ROOT)),
            "glb": str(GLB.relative_to(ROOT)),
            "metadata": str(META.relative_to(ROOT)),
            "renders": [str((RENDER / "retracted.png").relative_to(ROOT)), str((RENDER / "full_lift.png").relative_to(ROOT))],
        },
    })
    base["limitations"] = list(base.get("limitations", [])) + [
        "The V3 lateral output gears are smooth, toothless pitch-cone annuli and outside-diameter marker rings. They do not contain involute/straight-bevel tooth profiles, root fillets, backlash or a manufacturable contact pattern.",
        "The 20/47 integer ratio is 2.35:1, 0.326% above the target 2.34236; at a 1500 rpm motor speed limit the ideal lift time is about 8.026 s.",
        "The cross-shaft span is increased from 496 to 516.5 mm to reach the new bevel pinion face planes. Its torsion, bending, critical speed, fatigue and support reactions must be recalculated for this new span.",
        "The two right-angle gearbox enclosures are shown as wireframe envelopes only; no case walls, seal design, fasteners, retention details or structural attachments are provided.",
        "Lewis values imported from the architecture screen are first-pass comparative screens, not ISO 10300/AGMA ratings or allowable-stress checks.",
        "The motor, braking, thermal duty and gear mesh efficiency remain unvalidated. No physical gear train has been manufactured or tested.",
    ]
    return base


def render_frame(scene: bpy.types.Scene, frame: int, filename: str) -> None:
    scene.frame_set(frame)
    scene.render.filepath = str(RENDER / filename)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    if not BASE.is_file() or not GEAR_SCREEN.is_file():
        raise FileNotFoundError("V2 base assembly and gear architecture screen are required")
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    scene = bpy.context.scene
    scene.frame_set(1)
    shaft_info = update_crossshaft_and_retainers()
    gear_info = create_v3_gears()
    remove_legacy_right_angle_cases()
    case_info = add_drive_envelopes()
    metadata = update_v3_metadata(gear_info, shaft_info, case_info)

    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 85
    scene.render.image_settings.file_format = "PNG"
    scene.frame_set(1)
    render_frame(scene, 1, "retracted.png")
    render_frame(scene, 36, "full_lift.png")
    scene.frame_set(36)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", export_animations=True, export_apply=True)
    META.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "blend": str(BLEND),
        "glb": str(GLB),
        "renders": [str(RENDER / "retracted.png"), str(RENDER / "full_lift.png")],
        "object_count": len(bpy.data.objects),
        "gear_info": gear_info,
        "shaft_info": shaft_info,
        "case_info": case_info,
        "status": metadata["status"],
    }, indent=2))


if __name__ == "__main__":
    main()
