#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Test an 82mm forward relocation of both front sx+1 pivot-lift modules."""
from __future__ import annotations
import hashlib,json,shutil
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v3.blend'
SOURCE_REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3.json'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v5.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5.json'
RENDER=ROOT/'assets/renders/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5/beam_root_fastener_interface.png'
SHIFT=100.0
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def shift_animated_x(obj,delta):
 obj.location.x += delta
 if obj.animation_data and obj.animation_data.action:
  action=obj.animation_data.action
  curves=[]
  if hasattr(action,'fcurves'):curves=list(action.fcurves)
  else:
   for layer in action.layers:
    for strip in layer.strips:
     for bag in strip.channelbags:curves.extend(list(bag.fcurves))
  for fc in curves:
   if fc.data_path=='location' and fc.array_index==0:
    for kp in fc.keyframe_points:
     kp.co.y += delta;kp.handle_left.y += delta;kp.handle_right.y += delta
    fc.update()
def main():
 base=json.loads(SOURCE_REPORT.read_text());bpy.ops.wm.open_mainfile(filepath=str(SOURCE));scene=bpy.context.scene
 for m in base['system']['modules']:
  if m['robot']!='Front' or int(m['sx'])!=1:continue
  rotor=bpy.data.objects[m['rotor']];yoke=bpy.data.objects[m['yoke']]
  shift_animated_x(rotor,SHIFT*0.001);shift_animated_x(yoke,SHIFT*0.001)
  for n in [m['lead_screw'],*m['guide_rods']]:bpy.data.objects[n].location.x += SHIFT*0.001
  m['pivot_x_mm']=float(m['pivot_x_mm'])+SHIFT;m['module_relocation_world_x_mm']=SHIFT
 scene['study']='compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5';scene['status']='FRONT_PIVOT_RELOCATION_STUDY_ONLY';scene['front_sx_plus_pivot_relocation_world_x_mm']=SHIFT
 for flag in ('structural_design_approved','fea_authorized','loaded_motion_authorized','vehicle_lifting_authorized','manufacturing_release_authorized'):scene[flag]=False
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);RENDER.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 # Render the relocated front-right module rather than reusing the V3 view.
 selected=next(m for m in base['system']['modules'] if m['robot']=='Front' and int(m['sx'])==1 and int(m['sy'])==-1)
 visible=set(selected['fixed_components']+selected['rotor_components']+[selected['yoke'],selected['arm_beam']]+selected['guide_rods']+[selected['lead_screw']])
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_render=obj.name not in visible
 scene.frame_set(51);bpy.context.view_layer.update()
 target=(selected['pivot_x_mm']*0.001,selected['pivot_y_mm']*0.001,130*0.001)
 bpy.ops.object.camera_add(location=(target[0]+0.22,target[1]-0.25,target[2]+0.19))
 camera=bpy.context.object;camera.name='FRONT_PIVOT_RELOCATION_V5_CAMERA';camera.data.type='ORTHO';camera.data.ortho_scale=0.24
 camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();scene.camera=camera
 scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
 scene.render.resolution_x=1400;scene.render.resolution_y=1100;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(RENDER);bpy.ops.render.render(write_still=True)
 for obj in scene.objects:
  if obj.type=='MESH':obj.hide_render=False
 scene.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 report=json.loads(SOURCE_REPORT.read_text());report['study']='compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5';report['status']=scene['status'];report['source_scene']=str(SOURCE.relative_to(ROOT));report['source_scene_sha256']=sha(SOURCE);report['output_scene']=str(OUTPUT.relative_to(ROOT));report['output_scene_sha256']=sha(OUTPUT);report['output_render']=str(RENDER.relative_to(ROOT));report['system']['modules']=base['system']['modules'];report['design_scenario']['front_sx_plus_pivot_relocation_world_x_mm']=SHIFT
 report['limitations'].append('Both front sx+1 pivot-lift modules are translated +82mm in vehicle X as a packaging experiment; downstream fitment and structural effects remain unqualified.')
 report['outputs']={'builder':'simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5.py','scene':str(OUTPUT.relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT)),'render':str(RENDER.relative_to(ROOT))};REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
 print('V5_SCENE',OUTPUT);print('V5_REPORT',REPORT);print('SHIFT_MM',SHIFT)
if __name__=='__main__':main()
