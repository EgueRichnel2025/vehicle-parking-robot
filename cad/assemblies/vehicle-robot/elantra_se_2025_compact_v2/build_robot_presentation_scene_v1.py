import bpy
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_front_suspension_robot_clearance_v2.blend"
OUTPUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_platforms_only_v1.blend"
RENDER_DIR = ROOT / "assets/renders/elantra_se_2025_robot_presentation_platforms_only_v1"
REPORT_DIR = ROOT / "cad/reports/robot"
RENDER_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

if not bpy.data.filepath or Path(bpy.data.filepath).resolve() != SOURCE.resolve():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))

scene = bpy.context.scene
scene.name = "PRESENTATION - Robot platforms only"

hidden_collections = [
    "Front_Lower_Control_Arms_One_Piece_Visual_Proxies",
    "Front_Suspension_OEM_Topology_Visual_Proxies",
    "Underbody_AABB_Keepout_Proxies",
]
hidden_counts = {}
for name in hidden_collections:
    col = bpy.data.collections.get(name)
    if col is None:
        hidden_counts[name] = {"found": False, "objects": 0}
        continue
    count = len(col.all_objects)
    col.hide_viewport = True
    col.hide_render = True
    hidden_counts[name] = {"found": True, "objects": count}

# Hide explanatory labels that refer to the removed suspension display.
hidden_objects = []
for name in ("Front_Suspension_Reference_Notice", "Label_Front_Suspension"):
    obj = bpy.data.objects.get(name)
    if obj:
        obj.hide_set(True)
        obj.hide_render = True
        hidden_objects.append(name)

# Keep robot geometry and vehicle geometry unchanged.
front_pads = sorted(o.name for o in bpy.data.objects if o.name.startswith("Front_Arm_") and o.name.endswith("_pad"))
rear_pads = sorted(o.name for o in bpy.data.objects if o.name.startswith("Rear_Arm_") and o.name.endswith("_pad"))
robot_base_collection = bpy.data.collections.get("Compact_v2_Actual_Base_CAD")
robot_arm_collection = bpy.data.collections.get("Compact_v2_Animated_Arm_Proxies")
scene.camera = scene.camera
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(RENDER_DIR / "elantra_se_2025_robot_presentation_platforms_only_v1.png")
scene.render.resolution_percentage = min(scene.render.resolution_percentage, 75)

# Add a clear purpose marker in the file metadata.
scene["scene_purpose"] = "Presentation-only view: vehicle and robot platforms; suspension and underbody keep-out proxies hidden."
scene["technical_source_scene"] = SOURCE.name
scene["hidden_technical_collections"] = json.dumps(hidden_collections)

bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

report = {
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "source_scene": str(SOURCE),
    "presentation_scene": str(OUTPUT),
    "hidden_collections": hidden_counts,
    "hidden_label_objects": hidden_objects,
    "front_platform_pad_objects": front_pads,
    "rear_platform_pad_objects": rear_pads,
    "front_pad_count": len(front_pads),
    "rear_pad_count": len(rear_pads),
    "robot_base_mesh_count": len(robot_base_collection.all_objects) if robot_base_collection else None,
    "robot_arm_object_count": len(robot_arm_collection.all_objects) if robot_arm_collection else None,
    "camera": scene.camera.name if scene.camera else None,
    "render_path": scene.render.filepath,
    "source_preserved": SOURCE.exists(),
    "note": "No robot geometry was deleted or repositioned. This is a separate presentation copy; original clearance scene retains suspension and keep-out proxies."
}
(REPORT_DIR / "robot_presentation_platforms_only_v1.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print("PRESENTATION_REPORT", json.dumps(report, indent=2))

if scene.camera:
    bpy.ops.render.render(write_still=True)
    print("RENDER_OK", scene.render.filepath)
else:
    print("RENDER_SKIPPED_NO_CAMERA")
