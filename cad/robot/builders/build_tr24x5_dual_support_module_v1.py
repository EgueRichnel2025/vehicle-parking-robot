#!/usr/bin/env python3
"""Paired TR24x5 wheel-support cassettes around one reference tyre.

The scene is a mirrored, prescribed-kinematics packaging study. The shared
synchronising shaft and right-angle gearbox envelopes are schematic only.
This is not a contact-dynamics, structural, manufacturing, or safety validation.
"""
from __future__ import annotations

import importlib.util
import json
import math
import subprocess
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BASE_SCRIPT = ROOT / "cad/robot/builders/build_tr24x5_lift_safety_integration_v1.py"
CASE = "tr24x5_dual_support_module_v1"
OUT = ROOT / "cad/assemblies/vehicle-robot" / CASE
STATES = OUT / "states"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
VIDEO = OUT / f"{CASE}.mp4"
META = OUT / f"{CASE}.json"

spec = importlib.util.spec_from_file_location("base_tr24x5_builder", BASE_SCRIPT)
base = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(base)

def collection(name):
    return base.COL[name]

def add_box(name, dims, loc, material, group, parent=None, bevel=0.0):
    return base.add_box(name, dims, loc, material, group, parent, bevel)

def add_cylinder(name, radius, depth, loc, material, group, axis="Z", parent=None):
    return base.add_cylinder(name, radius, depth, loc, material, group, axis, parent)

def descendants_of(roots):
    found = []
    seen = set(roots)
    queue = list(roots)
    while queue:
        parent = queue.pop(0)
        for child in list(parent.children):
            if child not in seen:
                seen.add(child)
                found.append(child)
                queue.append(child)
    return found

def mirror_module(roots, excluded):
    """Duplicate four cassette roots through a mirror plane at tyre centre x=-220."""
    mirror = bpy.data.objects.new("ROOT | mirrored second support arm", None)
    collection("00_Roots").objects.link(mirror)
    # x' = -440 - x: reflection through x=-220 mm.
    mirror.location = (-440.0, 0.0, 0.0)
    mirror.scale = (-1.0, 1.0, 1.0)

    source_objects = [o for o in descendants_of(roots) if o not in excluded]
    ordered = list(roots) + sorted(source_objects, key=lambda o: object_depth(o, roots))
    mapping = {}
    for source in ordered:
        clone = source.copy()
        if source.data:
            clone.data = source.data.copy()
        clone.name = source.name + " | paired"
        for col in source.users_collection:
            col.objects.link(clone)
        if source in roots:
            clone.parent = mirror
        else:
            clone.parent = mapping[source.parent]
        clone.matrix_basis = source.matrix_basis.copy()
        mapping[source] = clone

        # Reflection flips the visual helix handedness. Undo the local X mirror
        # for the paired helix so both physical screws remain right-hand concepts.
        if source.name == "TR24x5 screw | 5 mm lead visual helix":
            clone.scale.x *= -1.0
    return mirror, mapping

def object_depth(obj, roots):
    depth = 0
    parent = obj.parent
    while parent and parent not in roots:
        depth += 1
        parent = parent.parent
    return depth

def make_shared_frame_and_drive():
    # Two transverse ties connect the paired arm roots. Their dimensions are
    # visual envelopes only and have not been structurally sized.
    for idx, y in enumerate((-520.0, -180.0), start=1):
        add_box(
            f"Paired module | common transverse frame tie {idx}",
            (520.0, 52.0, 28.0), (-220.0, y, 18.0),
            base.M["frame2"], "01_Fixed_Structure", None, 1.2
        )

    # Both TR24x5 screw axes are parallel to Y. A transverse shaft and two
    # right-angle gearbox envelopes show the intended synchronisation path.
    add_box(
        "Synchronising drive | left right-angle gearbox envelope",
        (64.0, 58.0, 58.0), (-440.0, -260.0, 18.0),
        base.M["frame"], "02_TR24x5_Drive", None, 1.0
    )
    add_box(
        "Synchronising drive | right right-angle gearbox envelope",
        (64.0, 58.0, 58.0), (0.0, -260.0, 18.0),
        base.M["frame"], "02_TR24x5_Drive", None, 1.0
    )
    add_cylinder(
        "Synchronising drive | transverse shaft schematic",
        9.0, 440.0, (-220.0, -260.0, 18.0),
        base.M["steel"], "02_TR24x5_Drive", "X", None
    )
    add_box(
        "Synchronising drive | centre gearbox envelope",
        (82.0, 76.0, 72.0), (-220.0, -260.0, 18.0),
        base.M["frame2"], "02_TR24x5_Drive", None, 1.2
    )
    add_cylinder(
        "Synchronising drive | motor input coupling",
        10.0, 82.0, (-220.0, -339.0, 24.0),
        base.M["steel"], "02_TR24x5_Drive", "Y", None
    )
    add_box(
        "Synchronising drive | geared motor envelope",
        (100.0, 76.0, 70.0), (-220.0, -390.0, 32.0),
        base.M["frame"], "02_TR24x5_Drive", None, 1.5
    )

def animate_pair(primary, paired):
    phases = base.DATA["phases"]
    frames = [p["frame"] for p in phases]
    lift_values = [p["carriage_lift_mm"] for p in phases]
    catch_values = [p["catch_carrier_lift_mm"] for p in phases]
    wedge_values = [p["wedge_advance_mm"] for p in phases]
    base.animate(*primary[:4], primary[4])
    # Duplicate kinematics on the reflected side. Local Y/Z translations match.
    base.key_location(paired["lift"], [(frames[i], (0, 0, lift_values[i])) for i in range(len(frames))])
    base.key_location(paired["catch"], [(frames[i], (0, 0, catch_values[i])) for i in range(len(frames))])
    base.key_location(paired["wedge"], [(frames[i], (0, wedge_values[i]-base.WEDGE_TRAVEL, 0)) for i in range(len(frames))])

    angles = [(1, 0.0), (36, 2*math.pi*base.DATA["wedge"]["ideal_screw_turns_for_full_travel"]),
              (48, 2*math.pi*base.DATA["wedge"]["ideal_screw_turns_for_full_travel"]),
              (60, 2*math.pi*base.DATA["wedge"]["ideal_screw_turns_for_full_travel"]),
              (120, 2*math.pi*base.DATA["wedge"]["ideal_screw_turns_for_full_travel"])]
    base.key_rotation(paired["screw"], [(f, -a) for f, a in angles])
    pawl_frames = [(1, 0.0), (36, math.radians(-3.0)), (48, math.radians(-3.0)),
                   (60, 0.0), (120, 0.0)]
    base.key_rotation(paired["pawl"], pawl_frames)

def add_pair_hud(scene, cam):
    label = base.make_hud(cam)
    label.data.body = "PAIRED TR24x5 SUPPORT MODULE  |  MIRRORED TWO-ARM STUDY"
    return label

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    STATES.mkdir(parents=True, exist_ok=True)
    scene = base.setup_scene()
    fixed, lift, wedge, catch, roller_x, roller_z = base.build_geometry()

    # The tyre is a single reference body centred at x=-220 mm. Keep it outside
    # the mirrored arm hierarchy so the paired rollers contact the same tyre.
    wheel_root = base.add_empty("ROOT | single reference tyre")
    for name in ("Reference tyre | 195 mm width", "Reference rim | visual only"):
        obj = bpy.data.objects[name]
        world = obj.matrix_world.copy()
        obj.parent = wheel_root
        obj.matrix_world = world

    excluded = {bpy.data.objects["Reference tyre | 195 mm width"],
                bpy.data.objects["Reference rim | visual only"]}
    primary_roots = [fixed, lift, wedge, catch]
    mirror, mapping = mirror_module(primary_roots, excluded)
    paired = {
        "fixed": mapping[fixed],
        "lift": mapping[lift],
        "wedge": mapping[wedge],
        "catch": mapping[catch],
        "screw": mapping[bpy.data.objects["ROOT | rotating TR24x5 screw"]],
        "pawl": mapping[bpy.data.objects["Pawl pivot | animated"]],
    }

    make_shared_frame_and_drive()
    cam = base.setup_camera(scene)
    cam.location = (980.0, -1160.0, 890.0)
    target = Vector((-220.0, -120.0, 185.0))
    cam.rotation_euler = (target-cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 1450.0
    label = add_pair_hud(scene, cam)

    pawl = bpy.data.objects["Pawl pivot | animated"]
    animate_pair((fixed, lift, wedge, catch, pawl), paired)

    scene.frame_set(36)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=str(GLB), export_format="GLB",
        export_animations=True, export_frame_range=True
    )

    scene.render.resolution_percentage = 70
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = str(STATES / "frame_")
    scene.frame_start = 1
    scene.frame_end = 120
    bpy.ops.render.render(animation=True)
    subprocess.run([
        "/usr/bin/ffmpeg", "-y", "-framerate", "24", "-i",
        str(STATES / "frame_%04d.png"), "-c:v", "libx264",
        "-pix_fmt", "yuv420p", "-crf", "23", str(VIDEO)
    ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for frame_path in STATES.glob("frame_*.png"):
        frame_path.unlink()

    phase_labels = {
        "retracted": "01 | RETRACTED — TWO SUPPORT ARMS",
        "full_lift": "02 | POWERED LIFT — TWO SYNCHRONISED WEDGES",
        "pawl_capture": "03 | PAIRED SAFETY CATCHES — FAULT SCENARIO",
        "absorber_bottomed": "04 | ABSORBER STROKE — TWO SIDES SHOWN",
        "static_hold": "05 | STATIC HOLD — POSITIVE STOPS ILLUSTRATIVE",
    }
    for phase in base.PHASES:
        scene.frame_set(phase["frame"])
        label.data.body = phase_labels[phase["name"]]
        scene.render.filepath = str(STATES / f"{phase['name']}.png")
        bpy.ops.render.render(write_still=True)

    scene.frame_set(120)
    radius = 317.25
    roller_radius = 15.0
    radial_offset = 220.0 * (radius + roller_radius) / radius
    centre_distance = math.hypot(
        radial_offset,
        (radius - math.sqrt((radius+roller_radius)**2-radial_offset**2)) - radius
    )
    contact_gap = centre_distance - (radius + roller_radius)
    mesh_objects = [o for o in scene.objects if o.type == "MESH"]
    meta = {
        "study": CASE,
        "status": "PAIRED_KINEMATIC_PACKAGING_STUDY_NOT_A_MANUFACTURING_OR_SAFETY_VALIDATION",
        "units": "mm",
        "coordinate_system": {
            "X": "transverse across wheel tread; mirror plane x=-220 mm",
            "Y": "arm and wedge travel axis",
            "Z": "vertical"
        },
        "architecture": {
            "support_arms_per_tyre": 2,
            "independent_lift_cassettes": 2,
            "rollers_per_arm": 3,
            "total_segmented_tread_rollers": 6,
            "safety_rack_pawl_sets": 2,
            "common_transverse_frame_ties": 2,
            "shared_synchronising_shaft_axis": "X",
            "right_angle_gearbox_envelopes": 2,
            "central_motor_gearbox_envelope": 1,
            "single_reference_tyre": True
        },
        "wheel_interface": {
            "tyre_radius_mm": radius,
            "tyre_width_mm": 195.0,
            "roller_diameter_mm": 2*roller_radius,
            "tyre_centre_x_mm": -220.0,
            "primary_roller_centre_x_mm": radial_offset-220.0,
            "paired_roller_centre_x_mm": -radial_offset-220.0,
            "roller_centre_z_mm": radius-math.sqrt((radius+roller_radius)**2-radial_offset**2),
            "ideal_radial_clearance_mm": contact_gap,
            "geometry_check": "PASS" if abs(contact_gap) < 1e-8 else "FAIL"
        },
        "lift_kinematics": {
            "wedge_angle_deg": 8.0,
            "vertical_lift_mm": 40.0,
            "horizontal_travel_mm": base.WEDGE_TRAVEL,
            "TR24x5_lead_mm": 5.0,
            "ideal_screw_turns": base.DATA["wedge"]["ideal_screw_turns_for_full_travel"]
        },
        "animation": {
            "frames": 120, "fps": 24, "duration_s": 5.0,
            "phases": base.PHASES,
            "both_cassettes_follow_same_prescribed_vertical_motion": True
        },
        "drive_sync": {
            "concept": "one motor/reducer envelope drives a transverse shaft; right-angle gearbox envelopes turn both parallel TR24x5 screws",
            "shaft_diameter_assumed_mm": 18.0,
            "shaft_span_between_screw_axes_mm": 440.0,
            "gear_ratio": None,
            "gear_tooth_geometry": "not modelled",
            "status": "schematic layout only; ratio, torsional stiffness, backlash, bearing supports and gear strength not verified"
        },
        "files": {
            "blend": str(BLEND.relative_to(ROOT)),
            "glb": str(GLB.relative_to(ROOT)),
            "mp4": str(VIDEO.relative_to(ROOT)),
            "states": str(STATES.relative_to(ROOT))
        },
        "mesh_object_count": len(mesh_objects),
        "limitations": [
            "The tyre and two three-roller banks use a simplified rigid cylindrical tyre and idealised tangent geometry; tyre deformation, tread profile and contact patch pressure are not modelled.",
            "The mirrored pair is a single-wheel support module, not the complete vehicle or the two-robot parking system.",
            "The transverse shaft, centre drive and right-angle gearbox bodies are packaging envelopes. No gear ratio, tooth form, bearing layout, shaft torsion, fatigue or motor sizing is established.",
            "The two safety rack/pawl assemblies are mirrored visual concepts. Their teeth, engagement timing, load sharing, impact forces and structural load paths are not validated.",
            "The absorber and end-stop sequence remains prescribed kinematics derived from the earlier unverified exploratory case.",
            "No physical collision solver, tyre/suspension compliance, chassis roll, uneven floor or robot-to-vehicle dynamics are included.",
            "No FEA, material selection, weld/bolt/pin sizing, manufacturing tolerances, fatigue assessment or physical test is completed.",
            "No lifting of a real vehicle is authorized by this model."
        ]
    }
    META.write_text(json.dumps(meta, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(json.dumps({
        "blend": str(BLEND), "glb": str(GLB), "mp4": str(VIDEO),
        "mesh_object_count": len(mesh_objects),
        "wheel_interface": meta["wheel_interface"],
        "mirrored_roots": [paired[k].name for k in ("fixed","lift","wedge","catch")]
    }, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
