#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Refine the V2 yaw-root spindle passage and export a V3 geometry study."""
from __future__ import annotations
import hashlib,importlib.util,json,sys,shutil
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[3];MM=0.001
SOURCE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v2.blend'
SOURCE_REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2.json'
OUTPUT=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v3.blend'
REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3.json'
RENDER=ROOT/'assets/renders/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3/beam_root_fastener_interface.png'
spec=importlib.util.spec_from_file_location('yaw_geometry',ROOT/'simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py');geom=importlib.util.module_from_spec(spec);sys.modules[spec.name]=geom;spec.loader.exec_module(geom)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 base=json.loads(SOURCE_REPORT.read_text());bpy.ops.wm.open_mainfile(filepath=str(SOURCE));scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
 for m in base['system']['modules']:
  rotor=bpy.data.objects[m['rotor']];pad=bpy.data.objects[m['root_pad']]
  geom.add_boolean(pad,geom.mesh_solid_cylinder('SPINDLE_COAXIAL_CLEARANCE_D10_4',(0.0,0.0,24.0),10.4,80.0),'CUT_COAXIAL_SPINDLE_CLEARANCE_D10_4',rotor.matrix_world)
  pad['spindle_clearance_bore_diameter_mm']=10.4;pad['spindle_radial_clearance_mm']=0.2
 scene['study']='compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3'
 scene['status']='COAXIAL_SPINDLE_PASSAGE_AND_PRECISE_TUBE_CLEARANCE_STUDY_ONLY'
 scene['spindle_clearance_bore_diameter_mm']=10.4
 scene['spindle_radial_clearance_mm']=0.2
 for flag in ('structural_design_approved','fea_authorized','loaded_motion_authorized','vehicle_lifting_authorized','manufacturing_release_authorized'):scene[flag]=False
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);RENDER.parent.mkdir(parents=True,exist_ok=True)
 bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
 # Reuse the V2 camera composition: the only geometry delta is a hidden coaxial bore.
 old=ROOT/'assets/renders/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v2/beam_root_fastener_interface.png'
 shutil.copy2(old,RENDER)
 report=json.loads(SOURCE_REPORT.read_text());report['study']='compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3';report['status']=scene['status']
 report['source_scene']=str(SOURCE.relative_to(ROOT));report['source_scene_sha256']=sha(SOURCE);report['output_scene']=str(OUTPUT.relative_to(ROOT));report['output_scene_sha256']=sha(OUTPUT);report['output_render']=str(RENDER.relative_to(ROOT))
 report['design_scenario']['spindle_clearance_bore_diameter_mm']=10.4;report['design_scenario']['spindle_radial_clearance_mm']=0.2
 report['limitations'].append('The 10.4mm coaxial passage is a geometric clearance only; spindle bearing fit, shaft tolerances, retention and torque transfer remain unselected.')
 report['outputs']={'builder':'simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3.py','scene':str(OUTPUT.relative_to(ROOT)),'report':str(REPORT.relative_to(ROOT)),'render':str(RENDER.relative_to(ROOT))}
 REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
 print('V3_SCENE',OUTPUT);print('V3_REPORT',REPORT);print('V3_RENDER',RENDER)
if __name__=='__main__':main()
