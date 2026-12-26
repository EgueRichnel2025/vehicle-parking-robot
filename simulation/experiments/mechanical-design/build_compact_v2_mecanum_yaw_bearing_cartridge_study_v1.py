#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a geometry-only rotary cartridge between the Compact V2 yoke and arm.

The former solid riser web is removed and replaced by a vertical spindle passing
through the moving yoke. A bridge fixed to the yoke supports a two-row bearing
cartridge; the arm beam carries a root pad, hub, spindle, inner races and axial
collar envelopes. The scene is a packaging study, not a selected bearing or a
qualified load path.

Run from repository root:
    blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_elevator_guide_study_v1.blend"
OUTPUT = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_study_v1.blend"
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_yaw_bearing_cartridge_study_v1/yaw_bearing_cartridge.png"
MM = 0.001
FRAMES = (1, 11, 51, 96, 111, 126, 166, 176, 181)
AXLES = (("Front", -1360.0), ("Rear", 1360.0))
SIGNS = (-1, +1)
PIVOT_X_OFFSET = 208.0
PIVOT_Y_OFFSET = 120.0
RAIL_Y_ABS = 124.0
YOKE_STOWED_Z = 83.0
YOKE_TO_BEAM_Z = 20.0
GUIDE_SPACING = 68.0
SCREW_OFFSET = 18.0


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def make_material(name: str, color: tuple[float, float, float, float], metallic: float = 0.55) -> bpy.types.Material:
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.diffuse_color = color
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = color
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = 0.32
    return material


def mesh_box(name: str, center: tuple[float, float, float], dims: tuple[float, float, float]) -> bpy.types.Mesh:
    cx, cy, cz = (value * MM for value in center)
    hx, hy, hz = (value * MM / 2.0 for value in dims)
    vertices = [(cx + sx * hx, cy + sy * hy, cz + sz * hz)
                for sx, sy, sz in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                                   (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new(); bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free(); mesh.update()
    return mesh


def mesh_ring(name: str, center: tuple[float, float, float], outer_d: float, inner_d: float,
              height: float, segments: int = 96) -> bpy.types.Mesh:
    cx, cy, cz = (value * MM for value in center)
    ro, ri, half = outer_d * MM / 2.0, inner_d * MM / 2.0, height * MM / 2.0
    vertices = []
    for radius, z in ((ro, cz-half), (ro, cz+half), (ri, cz-half), (ri, cz+half)):
        vertices.extend((cx + radius * math.cos(2*math.pi*i/segments),
                         cy + radius * math.sin(2*math.pi*i/segments), z) for i in range(segments))
    faces = []
    ob, ot, ib, it = 0, segments, 2*segments, 3*segments
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((ob+i, ob+j, ot+j, ot+i))
        faces.append((ib+j, ib+i, it+i, it+j))
        faces.append((ot+i, ot+j, it+j, it+i))
        faces.append((ob+j, ob+i, ib+i, ib+j))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    bm = bmesh.new(); bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free(); mesh.update()
    return mesh


def mesh_solid_cylinder(name: str, center: tuple[float, float, float], diameter: float,
                        height: float, segments: int = 96) -> bpy.types.Mesh:
    cx, cy, cz = (value * MM for value in center)
    radius, half = diameter * MM / 2.0, height * MM / 2.0
    vertices = [(cx + radius*math.cos(2*math.pi*i/segments), cy + radius*math.sin(2*math.pi*i/segments), cz-half)
                for i in range(segments)]
    vertices += [(x, y, cz+half) for x,y,_ in vertices]
    faces = [tuple(reversed(range(segments))), tuple(range(segments,2*segments))]
    for i in range(segments):
        j=(i+1)%segments
        faces.append((i,j,segments+j,segments+i))
    mesh=bpy.data.meshes.new(name+"_MESH"); mesh.from_pydata(vertices, [], faces); mesh.update()
    bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); mesh.update()
    return mesh


def object_from_mesh(name: str, mesh: bpy.types.Mesh, collection: bpy.types.Collection,
                     material: bpy.types.Material, role: str, **props: Any) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if material: mesh.materials.append(material)
    obj["topology_role"] = role
    obj["study_only"] = True
    obj["physical_part"] = False
    obj["dimensioned_for_fabrication"] = False
    for key, value in props.items(): obj[key] = value
    return obj


def add_boolean(target: bpy.types.Object, cutter_mesh: bpy.types.Mesh, name: str,
                transform: Matrix | None = None, operation: str = "DIFFERENCE") -> None:
    cutter = bpy.data.objects.new("TEMP_" + name, cutter_mesh)
    bpy.context.scene.collection.objects.link(cutter)
    if transform is not None: cutter.matrix_world = transform.copy()
    modifier = target.modifiers.new(name, "BOOLEAN")
    modifier.operation = operation; modifier.solver = "EXACT"; modifier.object = cutter
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    target.select_set(False)
    if "FINISHED" not in result:
        mesh = cutter.data; bpy.data.objects.remove(cutter, do_unlink=True)
        if mesh.users == 0: bpy.data.meshes.remove(mesh)
        raise RuntimeError(f"Boolean {operation} failed: {target.name} / {name}")
    mesh = cutter.data; bpy.data.objects.remove(cutter, do_unlink=True)
    if mesh.users == 0: bpy.data.meshes.remove(mesh)
    bm=bmesh.new(); bm.from_mesh(target.data); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(target.data); bm.free(); target.data.update()


def parent_local(obj: bpy.types.Object, parent: bpy.types.Object) -> None:
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)


def key_linear(obj: bpy.types.Object, frame: int) -> None:
    obj.keyframe_insert(data_path="location", frame=frame)
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    action = obj.animation_data.action if obj.animation_data else None
    if action and hasattr(action, "fcurves"):
        for curve in action.fcurves:
            for point in curve.keyframe_points: point.interpolation = "LINEAR"


def pivot_pose(frame: int) -> tuple[float, float]:
    # Match the existing builder's piecewise law for yaw and vertical travel.
    if frame <= 11:
        return (0.0, 47.0 * (frame-1) / 10.0)
    if frame <= 51:
        return (90.0 * (frame-11) / 40.0, 47.0)
    if frame <= 166:
        return (90.0, 47.0)
    if frame <= 176:
        return (90.0 * (176-frame) / 10.0, 47.0)
    return (0.0, 47.0 * (181-frame) / 5.0)


def mesh_quality(obj: bpy.types.Object) -> dict[str, Any]:
    bm=bmesh.new(); bm.from_mesh(obj.data); bm.normal_update()
    boundary=sum(len(e.link_faces)==1 for e in bm.edges)
    nonman=sum(not e.is_manifold for e in bm.edges)
    loose=sum(len(e.link_faces)==0 for e in bm.edges)
    seen=set(); components=0
    for v in bm.verts:
        if v.index in seen: continue
        components+=1; seen.add(v.index); stack=[v]
        while stack:
            q=stack.pop()
            for edge in q.link_edges:
                other=edge.other_vert(q)
                if other.index not in seen: seen.add(other.index); stack.append(other)
    volume=abs(bm.calc_volume(signed=True))*1e9
    result={"vertices":len(bm.verts),"edges":len(bm.edges),"faces":len(bm.faces),"boundary_edges":boundary,
            "non_manifold_edges":nonman,"loose_edges":loose,"connected_components":components,
            "volume_mm3":volume,"closed_manifold":boundary==0 and nonman==0 and loose==0,
            "single_component":components==1,"positive_volume":volume>0.0}
    bm.free(); return result


def main() -> None:
    if not SOURCE.is_file(): raise FileNotFoundError(SOURCE)
    source_hash=sha256(SOURCE)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene; scene.frame_set(1); bpy.context.view_layer.update()
    collection=bpy.data.collections.new("09 | Yaw bearing cartridge and retained spindle study")
    scene.collection.children.link(collection)
    mats={
        "bridge":make_material("YAW | Yoke bridge proxy",(0.27,0.39,0.52,1.0),0.72),
        "housing":make_material("YAW | Bearing housing proxy",(0.19,0.25,0.32,1.0),0.78),
        "outer":make_material("YAW | Outer race proxy",(0.77,0.80,0.84,1.0),0.85),
        "inner":make_material("YAW | Inner race and spindle proxy",(0.9,0.57,0.17,1.0),0.72),
        "arm":make_material("YAW | Arm root adapter proxy",(0.35,0.55,0.66,1.0),0.72),
    }
    modules=[]; all_new=[]; fixed_by_module={}; rotor_by_module={}
    for robot, axle_x in AXLES:
        for sx in SIGNS:
            for sy in SIGNS:
                prefix=f"{robot} | sx{sx:+d} sy{sy:+d}"
                px=axle_x-sx*PIVOT_X_OFFSET; py=sy*PIVOT_Y_OFFSET; rail_y=sy*RAIL_Y_ABS
                yoke_name=f"PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE | {prefix}"
                yoke=bpy.data.objects.get(yoke_name)
                beam=bpy.data.objects.get(f"{robot}_Arm_{sx}_{sy}_RAISED_PATH_beam")
                if yoke is None or beam is None: raise KeyError(f"Missing source pair: {yoke_name}")

                # Remove the non-rotating solid riser web in yoke-local coordinates.
                web_center=(0.0,-sy*2.0,-11.9)
                add_boolean(yoke,mesh_box("REMOVE_RISER_WEB",web_center,(14.2,22.2,18.4)),"REMOVE_SOLID_RISER_WEB",yoke.matrix_world)
                # A Ø12.4 passage carries the Ø10 rotating spindle through the yoke plate.
                add_boolean(yoke,mesh_solid_cylinder("YOKE_SPINDLE_PASSAGE",(0.0,-sy*4.0,0.0),12.4,8.0),"CUT_SPINDLE_PASSAGE",yoke.matrix_world)
                yoke["solid_riser_web_removed"] = True
                yoke["rotary_spindle_passage_diameter_mm"] = 12.4
                yoke["rotary_joint_structurally_approved"] = False

                # Fixed bridge, drilled for the bearing body and adjacent lead screw.
                bridge_mesh=mesh_box("YAW_SUPPORT_BRIDGE",(0.0,-sy*4.0,5.0),(64.0,34.0,4.0))
                bridge=object_from_mesh(f"YAW_SUPPORT_BRIDGE | {prefix}",bridge_mesh,collection,mats["bridge"],
                                        "FIXED_YOKE_BEARING_BRIDGE_PROXY",nominal_dimensions_mm=[64.0,34.0,4.0])
                add_boolean(bridge,mesh_solid_cylinder("BRIDGE_CARTRIDGE_SEAT",(0.0,-sy*4.0,5.0),18.2,6.0),"CUT_CARTRIDGE_SEAT")
                add_boolean(bridge,mesh_solid_cylinder("BRIDGE_SCREW_CLEARANCE",(-sx*SCREW_OFFSET,0.0,5.0),14.4,6.0),"CUT_LEAD_SCREW_CLEARANCE")
                for x in (-27.0,27.0):
                    for y in (-8.0,8.0):
                        add_boolean(bridge,mesh_solid_cylinder("BRIDGE_M4_CLEARANCE",(x,y,5.0),4.5,6.0),"CUT_BRIDGE_FASTENER_CLEARANCE")
                parent_local(bridge,yoke); all_new.append(bridge)

                # Fixed housing is a 14mm sleeve with integrated upper/lower race-retaining lips.
                housing=object_from_mesh(f"YAW_BEARING_HOUSING_BODY | {prefix}",
                    mesh_ring("YAW_BEARING_HOUSING_BODY",(0.0,-sy*4.0,14.0),18.0,16.2,14.0),collection,mats["housing"],
                    "FIXED_TWO_ROW_BEARING_HOUSING_PROXY",outer_diameter_mm=18.0,bore_diameter_mm=16.2,height_mm=14.0,
                    integrated_outer_race_lips=True)
                parent_local(housing,yoke); all_new.append(housing)
                fixed_parts=[bridge,housing]
                for label,z in (("LOWER",9.0),("UPPER",19.0)):
                    outer=object_from_mesh(f"YAW_BEARING_OUTER_RACE_{label} | {prefix}",
                        mesh_ring("OUTER_RACE",(0.0,-sy*4.0,z),16.0,14.0,4.0),collection,mats["outer"],
                        "FIXED_BEARING_OUTER_RACE_PROXY",row=label,od_mm=16.0,id_mm=14.0,width_mm=4.0)
                    parent_local(outer,yoke); all_new.append(outer); fixed_parts.append(outer)
                outer_spacer=object_from_mesh(f"YAW_BEARING_OUTER_SPACER | {prefix}",
                    mesh_ring("OUTER_SPACER",(0.0,-sy*4.0,14.0),16.0,14.0,6.0),collection,mats["housing"],
                    "FIXED_OUTER_RACE_SPACER_PROXY",od_mm=16.0,id_mm=14.0,width_mm=6.0)
                parent_local(outer_spacer,yoke); all_new.append(outer_spacer); fixed_parts.append(outer_spacer)

                # Rotating group follows the arm yaw and the 47mm vertical stroke.
                rotor=bpy.data.objects.new(f"YAW_ROTOR_ROOT | {prefix}",None)
                collection.objects.link(rotor); rotor.empty_display_type="CIRCLE"; rotor.empty_display_size=0.025
                rotor["topology_role"]="ROTATING_ARM_ROOT_AND_SPINDLE_DATUM"
                rotor["study_only"]=True; rotor["physical_part"]=False
                rotor_parts=[]
                root_pad=object_from_mesh(f"YAW_ARM_ROOT_ADAPTER_PAD | {prefix}",
                    mesh_box("ARM_ROOT_PAD",(22.0,0.0,-12.5),(44.0,56.0,5.0)),collection,mats["arm"],
                    "ROTATING_ARM_ROOT_ADAPTER_PROXY",nominal_dimensions_mm=[44.0,56.0,5.0])
                for x in (8.0,32.0):
                    for y in (-12.0,12.0):
                        add_boolean(root_pad,mesh_solid_cylinder("ROOT_PAD_FASTENER_CLEARANCE",(x,y,-12.5),5.5,7.0),"CUT_ROOT_FASTENER_CLEARANCE")
                parent_local(root_pad,rotor); all_new.append(root_pad); rotor_parts.append(root_pad)
                hub=object_from_mesh(f"YAW_ROTOR_ROOT_HUB | {prefix}",
                    mesh_ring("ROTOR_ROOT_HUB",(0.0,0.0,-8.0),24.0,10.2,4.0),collection,mats["inner"],
                    "ROTATING_SPINDLE_ROOT_HUB_PROXY",od_mm=24.0,id_mm=10.2,width_mm=4.0)
                parent_local(hub,rotor); all_new.append(hub); rotor_parts.append(hub)
                spindle=object_from_mesh(f"YAW_ROTATING_SPINDLE_D10 | {prefix}",
                    mesh_solid_cylinder("ROTATING_SPINDLE",(0.0,0.0,5.5),10.0,33.0),collection,mats["inner"],
                    "ROTATING_SPINDLE_PROXY",diameter_mm=10.0,length_mm=33.0)
                parent_local(spindle,rotor); all_new.append(spindle); rotor_parts.append(spindle)
                for label,z in (("LOWER",6.5),("UPPER",21.5)):
                    retainer=object_from_mesh(f"YAW_SPINDLE_AXIAL_COLLAR_{label} | {prefix}",
                        mesh_ring("SPINDLE_AXIAL_COLLAR",(0.0,0.0,z),14.0,10.2,1.0),collection,mats["inner"],
                        "SPINDLE_AXIAL_COLLAR_ENVELOPE_PROXY",row=label,od_mm=14.0,id_mm=10.2,width_mm=1.0)
                    parent_local(retainer,rotor); all_new.append(retainer); rotor_parts.append(retainer)
                for label,z in (("LOWER",9.0),("UPPER",19.0)):
                    inner=object_from_mesh(f"YAW_BEARING_INNER_RACE_{label} | {prefix}",
                        mesh_ring("INNER_RACE",(0.0,0.0,z),11.5,10.2,4.0),collection,mats["inner"],
                        "ROTATING_BEARING_INNER_RACE_PROXY",row=label,od_mm=11.5,id_mm=10.2,width_mm=4.0)
                    parent_local(inner,rotor); all_new.append(inner); rotor_parts.append(inner)
                inner_spacer=object_from_mesh(f"YAW_BEARING_INNER_SPACER | {prefix}",
                    mesh_ring("INNER_SPACER",(0.0,0.0,14.0),11.5,10.2,6.0),collection,mats["inner"],
                    "ROTATING_INNER_RACE_SPACER_PROXY",od_mm=11.5,id_mm=10.2,width_mm=6.0)
                parent_local(inner_spacer,rotor); all_new.append(inner_spacer); rotor_parts.append(inner_spacer)

                # The rotor Empty is located on the true pivot axis, not the rail centre.
                for frame in range(1,182):
                    theta, lift=pivot_pose(frame)
                    initial=0.0 if sx>0 else math.pi
                    angle=initial + sx*sy*math.radians(theta)
                    rotor.location=(px*MM,py*MM,(YOKE_STOWED_Z+lift)*MM)
                    rotor.rotation_euler=(0.0,0.0,angle)
                    key_linear(rotor,frame)
                    beam_width=42.0+12.0*(theta/90.0)
                    root_pad.scale=(1.0,(beam_width+2.0)/56.0,1.0)
                    root_pad.keyframe_insert(data_path="scale",frame=frame)
                    action=root_pad.animation_data.action if root_pad.animation_data else None
                    if action and hasattr(action,"fcurves"):
                        for curve in action.fcurves:
                            for point in curve.keyframe_points:point.interpolation="LINEAR"
                modules.append({
                    "robot":robot,"sx":sx,"sy":sy,"pivot_x_mm":px,"pivot_y_mm":py,
                    "rail_y_mm":rail_y,"yoke":yoke.name,"arm_beam":beam.name,"rotor":rotor.name,
                    "bridge":bridge.name,"housing":housing.name,
                    "fixed_components":[o.name for o in fixed_parts],
                    "rotor_components":[o.name for o in rotor_parts],
                    "lead_screw":f"PIVOT_LIFT_LEAD_SCREW_D12_PROXY | {prefix}",
                    "guide_rods":[f"PIVOT_LIFT_GUIDE_ROD_{label} | {prefix}" for label in ("A","B")],
                })
                fixed_by_module[rotor.name]=fixed_parts
                rotor_by_module[rotor.name]=rotor_parts

    scene.frame_start=1; scene.frame_end=181; scene.render.fps=15
    scene["study"]="compact_v2_mecanum_yaw_bearing_cartridge_study_v1"
    scene["status"]="TWO_ROW_ROTARY_CARTRIDGE_GEOMETRY_STUDY_ONLY_NOT_RELEASED"
    scene["source_scene_sha256"]=source_hash
    for key in ("fea_authorized","loaded_motion_authorized","vehicle_lifting_authorized","manufacturing_release_authorized"):
        scene[key]=False
    scene["rotary_bearing_selected"]=False; scene["spindle_material_selected"]=False
    scene["positive_axial_lock_approved"]=False; scene["arm_root_fasteners_selected"]=False

    OUTPUT.parent.mkdir(parents=True,exist_ok=True); REPORT.parent.mkdir(parents=True,exist_ok=True); RENDER.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    # Render one front-left module at the raised/yawed pose with a compact view.
    scene.frame_set(51); bpy.context.view_layer.update()
    target_module=next(m for m in modules if m["robot"]=="Front" and m["sx"]==-1 and m["sy"]==1)
    visible=set(target_module["fixed_components"]+target_module["rotor_components"]+[target_module["yoke"],target_module["arm_beam"]])
    visible.update(target_module["guide_rods"]+[target_module["lead_screw"]])
    for obj in scene.objects:
        if obj.type=="MESH": obj.hide_render=(obj.name not in visible)
    target=(target_module["pivot_x_mm"]*MM,target_module["pivot_y_mm"]*MM,130*MM)
    bpy.ops.object.camera_add(location=(target[0]+0.22,target[1]-0.25,target[2]+0.19))
    camera=bpy.context.object; camera.name="YAW_BEARING_CARTRIDGE_CAMERA"; camera.data.type="ORTHO"; camera.data.ortho_scale=0.24
    from mathutils import Vector
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler(); scene.camera=camera
    scene.render.engine="BLENDER_WORKBENCH"; scene.display.shading.light="STUDIO"
    scene.display.shading.color_type="MATERIAL"; scene.display.shading.show_shadows=True
    scene.display.shading.show_cavity=True; scene.world.color=(0.035,0.045,0.06)
    scene.render.resolution_x=1400; scene.render.resolution_y=1100; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"; scene.render.filepath=str(RENDER)
    bpy.ops.render.render(write_still=True)
    for obj in scene.objects:
        if obj.type=="MESH": obj.hide_render=False
    scene.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    report={
        "schema_version":"1.0","study":"compact_v2_mecanum_yaw_bearing_cartridge_study_v1",
        "status":"TWO_ROW_ROTARY_CARTRIDGE_GEOMETRY_STUDY_ONLY_NOT_RELEASED",
        "source_scene":str(SOURCE.relative_to(ROOT)),"source_scene_sha256":source_hash,
        "output_scene":str(OUTPUT.relative_to(ROOT)),"output_scene_sha256":sha256(OUTPUT),
        "output_render":str(RENDER.relative_to(ROOT)),"units":"mm",
        "architecture":{
            "moving_yoke_riser_web":"removed from each of eight yokes; Ø12.4 passage replaces it through the base plate",
            "fixed_bridge_plate_mm":[64.0,34.0,4.0],"bridge_center_y_from_pivot_mm":"4 mm toward rail centre",
            "bridge_four_m4_clearance_holes_diameter_mm":4.5,"bridge_fastener_centres_x_y_mm":[[-27.0,-8.0],[-27.0,8.0],[27.0,-8.0],[27.0,8.0]],
            "bridge_bearing_seat_diameter_mm":18.2,"bridge_lead_screw_clearance_diameter_mm":14.4,
            "bearing_housing_od_id_height_mm":[18.0,16.2,14.0],
            "outer_race_od_id_width_mm":[16.0,14.0,4.0],"bearing_row_center_spacing_mm":10.0,"bearing_row_centres_yoke_local_z_mm":[9.0,19.0],
            "outer_race_spacer_od_id_width_mm":[16.0,14.0,6.0],
            "inner_race_od_id_width_mm":[11.5,10.2,4.0],
            "inner_race_spacer_od_id_width_mm":[11.5,10.2,6.0],
            "spindle_diameter_length_mm":[10.0,33.0],"spindle_passage_diameter_mm":12.4,
            "spindle_nominal_radial_passage_clearance_mm":1.2,
            "root_adapter_pad_mm":[44.0,56.0,5.0],"root_pad_width_tracks_arm_section_plus_2mm":True,
            "root_pad_width_range_mm":[44.0,56.0],"root_pad_fastener_clearance_holes":4,
            "axial_collars":"Ø14/Ø10.2 x 1 mm envelope rings; locking method not designed",
            "lead_screw_axis_distance_from_yaw_axis_mm":round(math.hypot(18.0,4.0),6),
            "housing_to_lead_screw_clearance_at_14.4mm_bridge_bore_mm":round(math.hypot(18.0,4.0)-9.0-7.2,6),
            "all_dimensions_are_unselected_packaging_envelopes":True,
        },
        "system":{"robots":2,"yaw_modules":len(modules),"modules":modules,
                  "fixed_component_count":sum(len(m["fixed_components"]) for m in modules),
                  "rotating_component_count":sum(len(m["rotor_components"]) for m in modules)},
        "limitations":[
            "The 16x10.2mm annular bearing envelopes are not a selected catalogue bearing, and no rolling elements, cage, seals, lubricant, fits or supplier are defined.",
            "The 10mm spindle, 12.4mm yoke passage and 18mm housing are packaging assumptions, not calculated dimensions.",
            "No bearing preload, moment capacity, life, axial/radial rating, shaft shoulder, key, spline, retaining nut, snap ring or positive locking method is designed.",
            "The bridge has four Ø4.5 clearance holes but fasteners/tapped holes are unselected; the housing flange only provides a seating/retention envelope.",
            "The root adapter pad width is animated from 44 to 56mm to follow the beam proxy section; this is not a physical telescoping or compliant flange.",
            "The animated beam changes section from 42x10mm to 54x16mm during yaw; its physical section and arm-root connection remain unresolved.",
            "No material, heat treatment, machining tolerance, surface finish, lubrication, corrosion protection or cable routing is selected.",
            "No load basis, structural calculation, FEA, fatigue, stability, test, loaded motion, vehicle lift or manufacturing release is approved.",
        ],
        "authorizations":{"rotary_bearing_selected":False,"spindle_selected":False,"axial_retention_approved":False,
            "bridge_attachment_approved":False,"arm_root_fasteners_selected":False,"yaw_drive_or_brake_selected":False,
            "structural_design_approved":False,"fea_authorized":False,"loaded_motion_authorized":False,
            "vehicle_lifting_authorized":False,"manufacturing_release_authorized":False},
        "outputs":{"builder":"simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py",
            "scene":str(OUTPUT.relative_to(ROOT)),"report":str(REPORT.relative_to(ROOT)),"render":str(RENDER.relative_to(ROOT))},
    }
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("STATUS",report["status"],"MODULES",len(modules),"FIXED_COMPONENTS",report["system"]["fixed_component_count"],"ROTATING_COMPONENTS",report["system"]["rotating_component_count"])
    print("LEAD_SCREW_CLEARANCE_MM",report["architecture"]["housing_to_lead_screw_clearance_at_14.4mm_bridge_bore_mm"])
    print("SCENE",OUTPUT); print("REPORT",REPORT); print("RENDER",RENDER)


if __name__=="__main__": main()
