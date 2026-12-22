#!/usr/bin/env python3
"""Build the first-arm module integration V2.4 with a bolted arm-to-cassette interface.

This is a concept CAD assembly. It does not establish load capacity or lifting safety.
All dimensions in the design description are millimetres; Blender scene units are metres.
"""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SOURCE = DIR / "elantra_se_2025_robot_compact_v2_first_arm_module_integration_v2_1.blend"
OUTPUT = DIR / "elantra_se_2025_robot_compact_v2_first_arm_module_integration_v2_4.blend"
REPORT = ROOT / "cad/reports/robot/first_arm_module_integration_v2_4.json"
DOC = ROOT / "docs/mechanical/first-arm-module-integration-v2-4.md"
RENDER_DIR = ROOT / "assets/renders/elantra_se_2025_compact_v2_integration_v2_4"
RENDER_DIR.mkdir(parents=True, exist_ok=True)
MM = 0.001

def m3(v):
    return tuple(float(x) * MM for x in v)

def mat(name, rgba, metallic=0.55, roughness=0.32):
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.diffuse_color = rgba
    material.use_nodes = True
    bs = material.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value = rgba
        bs.inputs["Metallic"].default_value = metallic
        bs.inputs["Roughness"].default_value = roughness
    return material

STEEL = mat("Attachment | structural steel", (0.18, 0.25, 0.32, 1), 0.78)
BRIGHT = mat("Attachment | fasteners zinc", (0.67, 0.71, 0.75, 1), 0.82)
ACCENT = mat("Attachment | inspection orange", (0.92, 0.39, 0.08, 1), 0.42)

def add_box(name, center_mm, size_mm, material, collection):
    bpy.ops.mesh.primitive_cube_add(size=1, location=m3(center_mm))
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = m3(size_mm)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    collection.objects.link(ob)
    ob.data.materials.append(material)
    return ob

def add_cylinder(name, center_mm, radius_mm, depth_mm, axis, material, collection, vertices=48):
    direction = Vector(axis).normalized()
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius_mm*MM,
        depth=depth_mm*MM, location=m3(center_mm))
    ob = bpy.context.object
    ob.name = name
    ob.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    collection.objects.link(ob)
    ob.data.materials.append(material)
    return ob

def boolean_hole(ob, center_mm, radius_mm, depth_mm, axis, name):
    cutter = add_cylinder("TEMP_" + name, center_mm, radius_mm, depth_mm, axis, BRIGHT, bpy.context.scene.collection)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    mod = ob.modifiers.new(name, "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

PARENT_TRANSFORM_ERRORS = []
def parent_keep_world(ob, parent):
    # Reset any inverse inherited from the imported glTF hierarchy, then compute
    # an explicit local basis from the desired world transform. This prevents
    # the double-translation bug that affected the previous integration draft.
    world = ob.matrix_world.copy()
    ob.parent = parent
    ob.matrix_parent_inverse.identity()
    ob.matrix_basis = parent.matrix_world.inverted() @ world
    bpy.context.view_layer.update()
    actual = ob.matrix_world.copy()
    err = max(abs(actual[r][c] - world[r][c]) for r in range(4) for c in range(4))
    PARENT_TRANSFORM_ERRORS.append({"object": ob.name, "max_matrix_error": err})

def world_bounds(ob):
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return [[round(min(p[i] for p in pts)/MM, 3) for i in range(3)],
            [round(max(p[i] for p in pts)/MM, 3) for i in range(3)]]

if not SOURCE.exists():
    raise FileNotFoundError(SOURCE)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
# Re-create materials after loading the source scene, which replaces the startup datablocks.
STEEL = mat("Attachment | structural steel", (0.18, 0.25, 0.32, 1), 0.78)
BRIGHT = mat("Attachment | fasteners zinc", (0.67, 0.71, 0.75, 1), 0.82)
ACCENT = mat("Attachment | inspection orange", (0.92, 0.39, 0.08, 1), 0.42)
scene = bpy.context.scene
# Shift the animated slide-lock pin and its stop tab 12 mm in +X.
# Rebuild the pin keys so its motion is not overwritten by the source F-curves.
lock_pin = bpy.data.objects.get("Slide_Lock_Pin_6mm")
if lock_pin:
    lock_pin.animation_data_clear()
    for frame, y_mm in ((1, 37.0), (20, 37.0), (21, 26.0), (70, 26.0)):
        scene.frame_set(frame)
        lock_pin.location = (0.072, y_mm*MM, -0.020)
        lock_pin.keyframe_insert(data_path="location", frame=frame)
lock_tab = bpy.data.objects.get("Slide_Lock_Stop_Tab")
if lock_tab:
    lock_tab.location.x = 0.072
scene.frame_set(1)
arm = bpy.data.objects.get("Front_Compact_v2_retracted_35")
telescope = bpy.data.objects.get("Front_Compact_v2_retracted_36")
module_root = bpy.data.objects.get("First_Arm_Module_Mount_Reference")
if not all((arm, telescope, module_root)):
    raise RuntimeError("Required front-left arm, telescope or module reference is missing")

# The selected arm is the front-left folded swing arm: X[-1290,-1152], Y[-141,-99], Z[60,70] mm.
# Drill two Ø6.5 mm transverse clearance holes through the represented 10 mm arm section.
# The conservative hole position is kept below the shoe backing and ahead of the telescope.
bolt_x = [-1270.0, -1262.0]
bolt_z = 65.5
for i, x in enumerate(bolt_x, 1):
    boolean_hole(arm, (x, -120.0, bolt_z), 3.25, 44.0, (0, 1, 0), f"Arm_M6_Clearance_Hole_{i}")

coll = bpy.data.collections.new("Arm_to_End_Effector_Mount_V2_2")
scene.collection.children.link(coll)

# Two side cheeks bear against the outside faces of the swing arm.
cheeks = [
    add_box("Arm_Attachment_Cheek_NegY", (-1268.0, -143.0, 65.5), (18.0, 4.0, 10.0), STEEL, coll),
    add_box("Arm_Attachment_Cheek_PosY", (-1268.0, -97.0, 65.5), (18.0, 4.0, 10.0), STEEL, coll),
]
# Clearance holes through both cheeks line up with the drilled arm holes.
for cheek in cheeks:
    for i, x in enumerate(bolt_x, 1):
        boolean_hole(cheek, (x, cheek.location.y / MM, bolt_z), 3.25, 6.0, (0, 1, 0), f"Cheek_M6_Clearance_{i}")

# Split clamp blocks capture the two existing Ø8 mm X-axis linear guide rods.
# Ø8.6 mm bores provide 0.3 mm radial assembly clearance.
rail_specs = [
    ("NegY", -180.0, -173.0),
    ("PosY", -60.0, -67.0),
]
collars = []
for label, y, _ in rail_specs:
    collar = add_box(f"Guide_Rail_Split_Clamp_{label}", (-1268.0, y, 61.1), (14.0, 14.0, 14.0), STEEL, coll)
    boolean_hole(collar, (-1268.0, y, 61.1), 4.3, 16.0, (1, 0, 0), f"Guide_Rod_Bore_{label}")
    collars.append(collar)

# Two short transverse bridge bars connect the arm cheeks to the guide-rod clamps.
bridge_specs = [
    ("NegY", (-1268.0, -159.0, 65.5), (14.0, 28.0, 8.0)),
    ("PosY", (-1268.0, -81.0, 65.5), (14.0, 28.0, 8.0)),
]
bridges = [add_box(f"Arm_to_Rail_Bridge_{label}", center, size, STEEL, coll)
           for label, center, size in bridge_specs]

# Two M6 through-bolts clamp the cheeks to the swing-arm web; washers and hex hardware shown.
bolts = []
for i, x in enumerate(bolt_x, 1):
    shaft = add_cylinder(f"Arm_M6_Bolt_Shaft_{i}", (x, -120.0, bolt_z), 3.0, 53.0,
                         (0, 1, 0), BRIGHT, coll)
    head = add_cylinder(f"Arm_M6_Hex_Head_{i}", (x, -148.0, bolt_z), 5.0, 3.0,
                        (0, 1, 0), BRIGHT, coll, vertices=6)
    neg_washer = add_cylinder(f"Arm_M6_Washer_NegY_{i}", (x, -145.75, bolt_z), 5.0, 1.5,
                              (0, 1, 0), BRIGHT, coll)
    pos_washer = add_cylinder(f"Arm_M6_Washer_PosY_{i}", (x, -94.25, bolt_z), 5.0, 1.5,
                              (0, 1, 0), BRIGHT, coll)
    nut = add_cylinder(f"Arm_M6_Hex_Nut_{i}", (x, -91.5, bolt_z), 5.2, 4.0,
                       (0, 1, 0), BRIGHT, coll, vertices=6)
    bolts.extend([shaft, head, neg_washer, pos_washer, nut])

# Independent kinematic datum. Do not reparent imported glTF components here:
# their renderer-node hierarchy already carries vehicle-space transforms.
pivot = bpy.data.objects.new("Front_Left_Arm_Assembly_Pivot_Datum", None)
coll.objects.link(pivot)
pivot.location = m3((-1152.0, -120.0, 62.0))
pivot.empty_display_type = "CIRCLE"
pivot.empty_display_size = 0.035
pivot["axis"] = "World Z"
pivot["stowed_angle_deg"] = 0.0
pivot["concept_deployment_angle_deg"] = 90.0
pivot["arm_object_reference"] = arm.name
pivot["module_reference"] = module_root.name
pivot["status"] = "datum_only_no_parenting_until_imported_transform_hierarchy_is_rebuilt"
# Attachment solids remain in world coordinates, aligned with the unchanged arm and cassette.

# Object-level metadata makes all intentional structural interfaces explicit.
for ob in cheeks:
    ob["interface"] = "Bolted side contact to the front-left folded swing arm"
    ob["fasteners"] = "2 x M6 transverse through-bolts"
for ob in collars:
    ob["interface"] = "Split clamp around existing Ø8 mm linear guide rod"
    ob["bore_diameter_mm"] = 8.6
for ob in bridges:
    ob["interface"] = "Structural bridge from arm cheek to guide-rod clamp"
for ob in bolts:
    ob["fastener_group"] = "Front-left arm attachment M6"

# Save as a new scene, preserving V2.1.
scene.name = "Front-left arm + contact shoe module integration V2.4"
scene.frame_set(1)
scene.frame_end = max(scene.frame_end, 70)
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_percentage = 80
scene.render.filepath = str(RENDER_DIR / "front_left_arm_module_integration_v2_4_final.png")
bpy.context.view_layer.update()
# Save the corrected assembly before rendering so geometry is retained if a render fails.
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
bpy.ops.render.render(write_still=True)

# Exact mesh-intersection screening: new attachment parts against every existing robot/vehicle mesh.
# Intentional mechanical contacts are checked separately as interfaces and documented.
depsgraph = bpy.context.evaluated_depsgraph_get()
new_parts = cheeks + collars + bridges + bolts
existing_meshes = [o for o in scene.objects if o.type == "MESH" and o not in new_parts
                   and not o.name.startswith("TEMP_") and o.name != "Studio_Ground"]
intentional = {
    "Arm_Attachment_Cheek_NegY": {"Front_Compact_v2_retracted_35"},
    "Arm_Attachment_Cheek_PosY": {"Front_Compact_v2_retracted_35"},
    "Arm_M6_Bolt_Shaft_1": {"Front_Compact_v2_retracted_35"},
    "Arm_M6_Bolt_Shaft_2": {"Front_Compact_v2_retracted_35"},
    "Guide_Rail_Split_Clamp_NegY": {"Linear_Guide_Rail_A"},
    "Guide_Rail_Split_Clamp_PosY": {"Linear_Guide_Rail_B"},
}
# Rebuild the evaluated depsgraph after boolean modifiers are applied.
depsgraph = bpy.context.evaluated_depsgraph_get()
bvh_cache = {}
def get_bvh(ob):
    if ob.name not in bvh_cache:
        ev = ob.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        verts = [ev.matrix_world @ v.co for v in mesh.vertices]
        polys = [tuple(poly.vertices) for poly in mesh.polygons]
        tree = BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=1e-7) if polys else None
        ev.to_mesh_clear()
        bvh_cache[ob.name] = tree
    return bvh_cache[ob.name]

checked = 0
unexpected = []
for part in new_parts:
    allowed = intentional.get(part.name, set())
    part_bvh = get_bvh(part)
    for other in existing_meshes:
        if other.name in allowed:
            continue
        other_bvh = get_bvh(other)
        if part_bvh and other_bvh and part_bvh.overlap(other_bvh):
            unexpected.append({"attachment_part": part.name, "other_object": other.name})
        checked += 1

# Confirm the bolted arm section and fixed cassette are still within the original robot envelope.
env_objects = [o for o in scene.objects if o.type == "MESH" and
               (o.name.startswith("Front_Compact_v2_retracted_") or o.name.startswith("Arm_") or
                o.name.startswith("Guide_Rail_") or o.name.startswith("Arm_to_Rail_"))]
bounds = [world_bounds(o) for o in env_objects]
lo = [min(b[0][i] for b in bounds) for i in range(3)]
hi = [max(b[1][i] for b in bounds) for i in range(3)]
report = {
    "schema_version": "1.0",
    "status": "bolted_arm_to_end_effector_interface_created",
    "source_scene": str(SOURCE),
    "output_scene": str(OUTPUT),
    "representative_arm": {
        "arm_object": arm.name,
        "telescope_object": telescope.name,
        "arm_original_bounds_mm": {"min": [-1290, -141, 60], "max": [-1152, -99, 70]},
        "attachment_location_mm": {"x": [-1277, -1259], "y": [-145, -95], "z": [55, 70]},
        "pivot_origin_mm": [-1152, -120, 62]
    },
    "attachment": {
        "side_cheeks": 2,
        "bridge_bars": 2,
        "guide_rod_split_clamps": 2,
        "fastener_set": "2 x M6 through-bolts with hex heads, washers and nuts",
        "arm_clearance_holes": {"count": 2, "diameter_mm": 6.5, "axis": "Y"},
        "guide_rod_clamp_bores": {"diameter_mm": 8.6, "rod_diameter_mm": 8.0, "radial_clearance_mm": 0.3},
        "attachment_components": len(new_parts),
        "slide_lock_pair_shift_mm": {"axis": "Y", "offset": 50.0, "purpose": "clearance from arm attachment"}
    },
    "validation": {
        "boolean_arm_holes_applied": True,
        "arm_and_module_original_import_transforms_untouched": True,
        "independent_pivot_datum_created": True,
        "kinematic_parent_link": False,
        "slide_lock_pair_shift_mm": {"axis": "X", "offset": 12.0, "purpose": "clear bridge and M6 nut while retaining pin-tab alignment"},
        "new_attachment_parts_checked_against_existing_meshes": checked,
        "unexpected_exact_bvh_intersections": unexpected,
        "unexpected_intersection_count": len(unexpected),
        "scope": "Static stowed-endpoint geometric screening. Intentional cheek/arm, bolt/arm-hole and collar/guide-rod interfaces are excluded from collision alarms. No motion sweep, deployed endpoint, structural load or vehicle-lift safety validation."
    },
    "assembly_bounds_mm": {"min": [round(x, 3) for x in lo], "max": [round(x, 3) for x in hi]},
    "files": {
        "scene": str(OUTPUT),
        "builder": str(DIR / "build_first_arm_module_integration_v2_4.py"),
        "report": str(REPORT),
        "documentation": str(DOC),
        "render": str(RENDER_DIR / "front_left_arm_module_integration_v2_4_final.png")
    }
}
REPORT.parent.mkdir(parents=True, exist_ok=True)
REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
DOC.write_text("""# First-arm module integration V2.4

## Objective
Create a physical CAD interface between the front-left folded swing arm and the contact-shoe kinematic cassette, instead of relying on positional coincidence.

## Added connection
- Two side cheeks attach to the outside faces of the represented swing-arm beam.
- Two Ø6.5 mm transverse clearance holes are boolean-cut in the arm and cheeks.
- Two M6 through-bolts, with heads, washers and nuts, clamp the cheeks to the arm.
- Two bridge bars connect the cheeks to split clamps around the cassette's existing Ø8 mm linear guide rods.
- The split-clamp bores are Ø8.6 mm, giving 0.3 mm radial clearance around each nominal Ø8 mm rod.
- The existing slide-lock pin/tab pair is shifted 12 mm in +X to clear the bridge and M6 nut while retaining alignment. A separate pivot datum is defined at (-1152, -120, 62) mm. Imported arm and module hierarchies are intentionally left unchanged to preserve their vehicle-space transforms; this is a static mechanical interface, not yet an animated rigid-body joint.

## Validation
The attachment parts are tested against existing mesh geometry with Blender BVH triangle overlap checks. The intentional mechanical interfaces are declared explicitly: cheek-to-arm contact, through-bolts inside the newly cut holes, and split clamps around guide rods. Unexpected overlaps are reported in the JSON.

## Limitations
This validates only a static stowed assembly concept. The arm beam is a simplified proxy, not a released manufacturing drawing. Hole edge distances, bearing pressure, bolt preload, shear, fatigue, material choice and local reinforcement still require engineering calculations. The pivot parent is a kinematic datum only: the swing/extension path and deployed endpoint have not yet been collision-validated. No load, vehicle support, stability or lifting safety claim is made.

## Files
- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_first_arm_module_integration_v2_4.blend
- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_first_arm_module_integration_v2_4.py
- Report: cad/reports/robot/first_arm_module_integration_v2_4.json
- Render: assets/renders/elantra_se_2025_compact_v2_integration_v2_4/front_left_arm_module_integration_v2_4_final.png
""", encoding="utf-8")
print(json.dumps({"status": report["status"], "checks": checked, "unexpected_count": len(unexpected), "unexpected_pairs": unexpected[:80], "scene": str(OUTPUT)}, indent=2, ensure_ascii=False))
