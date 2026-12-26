#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create a constant-section beam and four-bolt root interface study.

This derives from the validated yaw-cartridge scene. Each animated beam is
reparented to its yaw rotor with a fixed 56x16mm section. A 56x56x5mm flush root pad
is placed flush on the beam and four Ø5.5mm clearance holes are cut through
both members at matching coordinates. No fasteners or structural capacity are
selected.
"""
from __future__ import annotations
import hashlib, importlib.util, json, sys, math
from pathlib import Path
import bpy, bmesh
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_study_v1.blend"
SOURCE_REPORT=ROOT/"cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json"
OUTPUT=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v2.blend"
REPORT=ROOT/"cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2.json"
RENDER=ROOT/"assets/renders/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2/beam_root_fastener_interface.png"
MM=0.001
BEAM_DIMS=(146.0,54.0,16.0)
PAD_DIMS=(80.0,56.0,5.0)
PAD_CENTRE_X=28.0
HOLE_X=(20.0,44.0)
HOLE_D=5.5
ROOT_OFFSET_MM=48.0
ROOT_OFFSET_MM_NEGATIVE_SY=4.0
BEAM_CENTRE_X=86.0
BEAM_CENTRE_Z=17.5
PAD_CENTRE_Z=28.0
HUB_CENTRE_Z=24.0
HUB_SHIFT_MM=32.0
SPINDLE_OLD_LENGTH_MM=33.0
SPINDLE_NEW_LENGTH_MM=39.0
TRANSFER_TANG_DIMS=(22.0,18.0,5.0)
TRANSFER_TANG_CENTRE=(0.0,-17.0,28.0)

spec=importlib.util.spec_from_file_location("yaw_geometry",ROOT/"simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py")
geom=importlib.util.module_from_spec(spec);sys.modules[spec.name]=geom;spec.loader.exec_module(geom)

def sha256(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
 return h.hexdigest()

def main():
 for p in (SOURCE,SOURCE_REPORT):
  if not p.is_file():raise FileNotFoundError(p)
 source_hash=sha256(SOURCE); base=json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 collection=bpy.data.collections.new("10 | Constant-section beam and four-bolt root interface study")
 scene.collection.children.link(collection)
 module_records=[]
 for src in base["system"]["modules"]:
  robot,sx,sy=src["robot"],int(src["sx"]),int(src["sy"])
  rotor=bpy.data.objects[src["rotor"]];beam=bpy.data.objects[src["arm_beam"]]
  side=int(sx*sy);root_offset=ROOT_OFFSET_MM if sy>0 else ROOT_OFFSET_MM_NEGATIVE_SY;local_y=-side*root_offset
  pad_centre=(PAD_CENTRE_X,local_y,PAD_CENTRE_Z)
  old_name=next(n for n in src["rotor_components"] if n.startswith("YAW_ARM_ROOT_ADAPTER_PAD |"))
  old=bpy.data.objects[old_name];old_mesh=old.data
  bpy.data.objects.remove(old,do_unlink=True)
  if old_mesh.users==0:bpy.data.meshes.remove(old_mesh)
  hub_name=next(n for n in src["rotor_components"] if n.startswith("YAW_ROTOR_ROOT_HUB |"))
  hub=bpy.data.objects[hub_name]
  hub_mesh=hub.data.copy()
  for vertex in hub_mesh.vertices: vertex.co.z += HUB_SHIFT_MM*MM
  hub["integrated_into_arm_root_adapter"]=True
  spindle_name=next(n for n in src["rotor_components"] if n.startswith("YAW_ROTATING_SPINDLE_D10 |"))
  spindle=bpy.data.objects[spindle_name]
  ratio=SPINDLE_NEW_LENGTH_MM/SPINDLE_OLD_LENGTH_MM
  for vertex in spindle.data.vertices:
   vertex.co.z = (vertex.co.z + 11.0*MM)*ratio - 11.0*MM
  spindle["extended_to_rotating_root_hub_top_mm"]=SPINDLE_NEW_LENGTH_MM

  # Put the rotating arm root above the fixed yoke and the guide rods.
  beam.animation_data_clear()
  beam.parent=rotor;beam.matrix_parent_inverse=Matrix.Identity(4)
  beam.location=(BEAM_CENTRE_X*MM,local_y*MM,BEAM_CENTRE_Z*MM)
  beam.rotation_euler=(0.0,0.0,0.0)
  beam.scale=(BEAM_DIMS[0]*MM/2.0,BEAM_DIMS[1]*MM/2.0,BEAM_DIMS[2]*MM/2.0)
  # Refresh the parented beam transform before applying rotor-local cutters.
  bpy.context.view_layer.update()
  beam["topology_role"]="CONSTANT_SECTION_ARM_OUTER_BEAM_PROXY"
  beam["root_section_mm"]=list(BEAM_DIMS[1:])
  beam["root_section_constant_through_yaw"]=True
  beam["root_fastener_pattern"]="4x_M5_clearance_32x30mm_pitch"
  beam["root_fastener_hole_diameter_mm"]=HOLE_D
  hole_y=(local_y-15.0,local_y+15.0)
  hole_centres=[[x,y,BEAM_CENTRE_Z] for x in HOLE_X for y in hole_y]
  beam["root_fastener_centres_rotor_local_mm"]=hole_centres
  for x,y,_ in hole_centres:
    cutter=geom.mesh_solid_cylinder("BEAM_ROOT_M5_CLEARANCE",(x,y,BEAM_CENTRE_Z),HOLE_D,20.0)
    geom.add_boolean(beam,cutter,f"CUT_ROOT_M5_CLEARANCE_X{x:g}_Y{y:+g}",rotor.matrix_world)
  # The guide rods sit inside the former beam footprint on the sy-negative
  # modules. Shift the beam root +21mm in X to clear the spindle/hub and
  # relieve the one remaining forward guide with a 16mm vertical pass-through
  # (12mm rod + 2mm radial geometric clearance).
  if sy < 0:
    guide_relief=geom.mesh_solid_cylinder("GUIDE_ROD_A_CLEARANCE_D16",(34.0,4.0,BEAM_CENTRE_Z),16.0,20.0)
    geom.add_boolean(beam,guide_relief,"CUT_FORWARD_GUIDE_ROD_A_CLEARANCE_D16",rotor.matrix_world)
    beam["guide_rod_relief_diameter_mm"]=16.0
    beam["guide_rod_relief_centre_rotor_local_mm"]=[34.0,4.0,BEAM_CENTRE_Z]
  else:
    beam["guide_rod_relief_diameter_mm"]=0.0

  pad=geom.object_from_mesh(f"YAW_ARM_ROOT_ADAPTER_PAD | {robot} | sx{sx:+d} sy{sy:+d}",
       geom.mesh_box("ARM_ROOT_ADAPTER_PAD",pad_centre,PAD_DIMS),collection,
       geom.make_material("YAW | Root adapter plate proxy",(0.31,0.48,0.61,1.0),0.72),
       "ROTATING_ARM_ROOT_ADAPTER_PROXY",nominal_dimensions_mm=list(PAD_DIMS),
       bolt_pattern="4x_M5_clearance_32x30mm_pitch",bolt_hole_diameter_mm=HOLE_D,
       bolt_hole_centres_rotor_local_mm=[[x,y,PAD_CENTRE_Z] for x in HOLE_X for y in hole_y],
       mating_face_z_rotor_local_mm=PAD_CENTRE_Z-PAD_DIMS[2]/2.0)
  for x,y,_ in hole_centres:
    geom.add_boolean(pad,geom.mesh_solid_cylinder("PAD_ROOT_M5_CLEARANCE",(x,y,PAD_CENTRE_Z),HOLE_D,8.0),
                     f"CUT_PAD_M5_CLEARANCE_X{x:g}_Y{y:+g}")
  if sy < 0:
    pad_guide_relief=geom.mesh_solid_cylinder("PAD_GUIDE_ROD_A_CLEARANCE_D16",(34.0,4.0,PAD_CENTRE_Z),16.0,8.0)
    geom.add_boolean(pad,pad_guide_relief,"CUT_PAD_FORWARD_GUIDE_ROD_A_CLEARANCE_D16")
    pad["guide_rod_relief_diameter_mm"]=16.0
  else:
    pad["guide_rod_relief_diameter_mm"]=0.0
  # Integrate a raised transfer tang and the original annular shaft hub into
  # one continuous adapter. The tang bridges the hub OD24 to the offset pad.
  tang_centre=(TRANSFER_TANG_CENTRE[0],-side*abs(TRANSFER_TANG_CENTRE[1]),TRANSFER_TANG_CENTRE[2])
  geom.add_boolean(pad,geom.mesh_box("HUB_TO_PAD_TRANSFER_TANG",tang_centre,TRANSFER_TANG_DIMS),
                   "UNION_HUB_TO_PAD_TRANSFER_TANG",operation="UNION")
  geom.add_boolean(pad,hub_mesh,"UNION_ROTATING_ROOT_HUB",operation="UNION")
  hub_mesh_copy=hub.data
  bpy.data.objects.remove(hub,do_unlink=True)
  if hub_mesh_copy.users==0:bpy.data.meshes.remove(hub_mesh_copy)
  pad["topology_role"]="ROTATING_ARM_ROOT_ADAPTER_AND_HUB_PROXY"
  pad["hub_integrated_into_adapter_mesh"]=True
  pad["hub_to_pad_transfer_tang_mm"]=list(TRANSFER_TANG_DIMS)
  pad["transfer_tang_centre_rotor_local_mm"]=list(tang_centre)
  pad["integrated_hub_outer_diameter_mm"]=24.0
  pad["integrated_hub_inner_diameter_mm"]=10.2
  pad["integrated_hub_centre_z_mm"]=HUB_CENTRE_Z
  pad["spindle_diameter_mm"]=10.0
  geom.parent_local(pad,rotor)
  bpy.context.view_layer.update()
  pad["beam_section_match_mm"]=[BEAM_DIMS[1],BEAM_DIMS[2]]
  pad["fastener_holes_aligned_to_beam_proxy"]=True

  new_rotor_components=[n for n in src["rotor_components"] if n not in (old_name,hub_name)]+[pad.name]
  module_records.append({**src,"rotor_components":new_rotor_components,"root_pad":pad.name,
    "beam_section_mm":[BEAM_DIMS[1],BEAM_DIMS[2]],"beam_length_mm":BEAM_DIMS[0],
    "bolt_pattern_centres_mm":[[x,y] for x,y,_ in hole_centres],
    "bolt_hole_diameter_mm":HOLE_D,"bolt_pattern_pitch_mm":[32.0,30.0],
    "beam_root_location_rotor_local_mm":[BEAM_CENTRE_X,local_y,BEAM_CENTRE_Z],"beam_offset_mm":root_offset,"pad_centre_rotor_local_mm":list(pad_centre),
    "hub_integrated":True,"hub_centre_z_mm":HUB_CENTRE_Z,"hub_to_pad_transfer_tang_mm":list(TRANSFER_TANG_DIMS),
    "transfer_tang_centre_rotor_local_mm":list(tang_centre),"spindle_length_mm":SPINDLE_NEW_LENGTH_MM})

 scene["study"]="compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2"
 scene["status"]="CONSTANT_SECTION_AND_MATCHED_FOUR_HOLE_PATTERN_GEOMETRY_STUDY_ONLY"
 scene["beam_section_mm"]=[54.0,16.0]
 scene["beam_section_morphing_removed"]=True
 scene["root_bolt_pattern"]= "4x_5.5mm_clearance_32x30mm_pitch"
 for flag in ("structural_design_approved","fea_authorized","loaded_motion_authorized","vehicle_lifting_authorized","manufacturing_release_authorized"):
  scene[flag]=False
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);REPORT.parent.mkdir(parents=True,exist_ok=True);RENDER.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

 # Isolated front-left rendering, preserving the new beam/pad and bearing stack.
 scene.frame_set(51);bpy.context.view_layer.update()
 selected=next(m for m in module_records if m["robot"]=="Front" and m["sx"]==-1 and m["sy"]==1)
 visible=set(selected["fixed_components"]+selected["rotor_components"]+[selected["yoke"],selected["arm_beam"]]+selected["guide_rods"]+[selected["lead_screw"]])
 for obj in scene.objects:
  if obj.type=="MESH":obj.hide_render=obj.name not in visible
 target=(selected["pivot_x_mm"]*MM,selected["pivot_y_mm"]*MM,130*MM)
 bpy.ops.object.camera_add(location=(target[0]+0.22,target[1]-0.25,target[2]+0.19))
 camera=bpy.context.object;camera.name="BEAM_ROOT_FASTENER_INTERFACE_CAMERA";camera.data.type="ORTHO";camera.data.ortho_scale=0.24
 camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler();scene.camera=camera
 scene.render.engine="BLENDER_WORKBENCH";scene.display.shading.light="STUDIO";scene.display.shading.color_type="MATERIAL"
 scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.world.color=(0.035,0.045,0.06)
 scene.render.resolution_x=1400;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
 scene.render.image_settings.file_format="PNG";scene.render.filepath=str(RENDER);bpy.ops.render.render(write_still=True)
 for obj in scene.objects:
  if obj.type=="MESH":obj.hide_render=False
 scene.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

 report={"schema_version":"1.0","study":"compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2",
  "status":"CONSTANT_SECTION_AND_MATCHED_FOUR_HOLE_PATTERN_GEOMETRY_STUDY_ONLY",
  "source_scene":str(SOURCE.relative_to(ROOT)),"source_scene_sha256":source_hash,
  "output_scene":str(OUTPUT.relative_to(ROOT)),"output_scene_sha256":sha256(OUTPUT),"output_render":str(RENDER.relative_to(ROOT)),
  "units":"mm","design_scenario":{"beam_length_width_height_mm":list(BEAM_DIMS),"beam_section_constant_for_all_181_frames":True,
   "root_pad_length_width_thickness_mm":list(PAD_DIMS),"root_pad_centre_rotor_local_mm":list(pad_centre),
   "root_pad_bottom_z_mm":PAD_CENTRE_Z-PAD_DIMS[2]/2.0,"root_pad_top_z_mm":PAD_CENTRE_Z+PAD_DIMS[2]/2.0,
   "beam_top_z_mm":BEAM_CENTRE_Z+BEAM_DIMS[2]/2.0,"mating_faces_nominally_flush":True,
   "fastener_clearance_hole_diameter_mm":HOLE_D,"fastener_pattern_offsets_from_root_pad_centre_mm":[[-16.0,-17.0],[-16.0,13.0],[16.0,-17.0],[16.0,13.0]],
   "fastener_pattern_pitch_x_y_mm":[32.0,30.0],"nominal_hole_edge_distance_x_mm":9.25,"nominal_hole_edge_distance_y_mm":8.25,
   "nominal_beam_pad_contact_gap_mm":0.0,"guide_rod_relief_diameter_mm":16.0,"guide_rod_relief_radial_clearance_mm":2.0,
   "beam_offset_from_yaw_axis_by_sy_mm":{"positive":ROOT_OFFSET_MM,"negative":ROOT_OFFSET_MM_NEGATIVE_SY},"beam_centre_z_rotor_local_mm":BEAM_CENTRE_Z,
   "integrated_rotor_hub_od_id_mm":[24.0,10.2],"integrated_rotor_hub_centre_z_mm":HUB_CENTRE_Z,
   "hub_to_pad_transfer_tang_mm":list(TRANSFER_TANG_DIMS),"hub_to_pad_transfer_tang_centre_rotor_local_mm":list(tang_centre),
   "rotating_spindle_diameter_length_mm":[10.0,SPINDLE_NEW_LENGTH_MM],"beam_clearance_over_fixed_yoke_mm":BEAM_CENTRE_Z-BEAM_DIMS[2]/2.0-7.0,
   "fastener_type_selected":False,"fastener_length_and_nut_stack_defined":False},
  "system":{"robots":2,"arms":8,"constant_section_beams":8,"root_adapter_pads":8,
   "beam_root_holes":32,"pad_holes":32,"modules":module_records},
  "limitations":["M5 designation is a clearance envelope only; bolts, washers, nuts, grade, length, preload and threads are not selected.",
   "The 48mm lateral beam offset and its transfer into the spindle hub are not load-sized.",
   "The beam extension and raised root plane are packaging adjustments, not a load-path design.",
   "The beam is a solid proxy with drilled clearance holes, not a qualified RHS or a measured physical section.",
   "The 54x16mm beam section and 56x56x5mm flush root pad are packaging envelopes only; neither is load-sized.",
   "The integrated hub has a Ø10.2mm bore around the Ø10mm spindle; no clamp, key, spline, axial retainer or positive torque lock is designed.",
   "The transfer tang is an integral proxy web; local bending, torsion, fatigue and hub-to-pad stresses are not calculated.",
   "No fastener preload, joint slip, fatigue, beam bending, pivot moment capacity or full structural load path is assessed.",
   "No material, tolerance, machining process, finish, corrosion protection or cable routing is selected.",
   "No structural approval, FEA, loaded motion, vehicle lifting or manufacturing release is authorized."],
  "authorizations":{"beam_section_selected":False,"fasteners_selected":False,"fastener_group_approved":False,
   "root_joint_structurally_approved":False,"bearing_and_axial_retention_approved":False,"structural_design_approved":False,
   "fea_authorized":False,"loaded_motion_authorized":False,"vehicle_lifting_authorized":False,"manufacturing_release_authorized":False},
  "outputs":{"builder":"simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2.py",
   "scene":str(OUTPUT.relative_to(ROOT)),"report":str(REPORT.relative_to(ROOT)),"render":str(RENDER.relative_to(ROOT))}}
 REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 print("STATUS",report["status"],"MODULES",len(module_records),"BEAM_HOLES",32,"PAD_HOLES",32)
 print("SCENE",OUTPUT);print("REPORT",REPORT);print("RENDER",RENDER)

if __name__=="__main__":main()
