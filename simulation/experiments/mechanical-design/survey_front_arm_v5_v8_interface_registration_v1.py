#!/usr/bin/env python3
"""Register V8's hypothetical RHS frame against the real V5 arm-root frame.

Run with Blender's Python: blender -b --python this_file.py
This is a coordinate/geometry survey, not an adapter design or fit approval.
"""
from __future__ import annotations
import json
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

ROOT = Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v5.blend'
OUT = ROOT / 'cad/reports/robot/front_arm_v5_v8_interface_registration_v1.json'
MM = 1000.0

def bounds_local(obj, frame_obj):
    inv = frame_obj.matrix_world.inverted()
    pts = [inv @ (obj.matrix_world @ v.co) for v in obj.data.vertices]
    return [[round(min(p[i] for p in pts)*MM, 6), round(max(p[i] for p in pts)*MM, 6)] for i in range(3)]

def bounds_world(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return [[round(min(p[i] for p in pts)*MM, 6), round(max(p[i] for p in pts)*MM, 6)] for i in range(3)]

def matrix_mm(m):
    rows=[]
    for i in range(4):
        row=[]
        for j in range(4):
            v=m[i][j]
            if j==3 and i<3: v*=MM
            row.append(round(float(v), 9))
        rows.append(row)
    return rows

def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene=bpy.context.scene
    support=bpy.data.objects['Front_Compact_v2_deployed_35']
    lift=bpy.data.objects['Front_Left_Lift_Control_V5']
    yaw=bpy.data.objects['Front_Left_Yaw_Control_V5']
    base=bpy.data.objects['Front_Left_Telescopic_Base_Control_V5']
    bottom=bpy.data.objects['Front_Left_Telescopic_Base_Bottom']
    side_l=bpy.data.objects['Front_Left_Telescopic_Base_Side_L']
    side_r=bpy.data.objects['Front_Left_Telescopic_Base_Side_R']

    # The pivot support is a faceted circular boss. Derive radius from the actual mesh vertices.
    support_pts=[support.matrix_world @ v.co for v in support.data.vertices]
    sx=(min(p.x for p in support_pts)+max(p.x for p in support_pts))/2
    sy=(min(p.y for p in support_pts)+max(p.y for p in support_pts))/2
    sz0=min(p.z for p in support_pts); sz1=max(p.z for p in support_pts)
    radii=[((p.x-sx)**2+(p.y-sy)**2)**0.5*MM for p in support_pts]
    radius=sum(radii)/len(radii)

    frames={}
    for f in (1,16,34):
        scene.frame_set(f); bpy.context.view_layer.update()
        frames[str(f)]={
            'lift_control_origin_world_mm':[round(v*MM,6) for v in lift.matrix_world.translation],
            'yaw_control_euler_rad':[round(float(v),9) for v in yaw.matrix_world.to_euler()],
            'base_bottom_local_bounds_mm':bounds_local(bottom,base),
            'base_left_side_local_bounds_mm':bounds_local(side_l,base),
            'base_right_side_local_bounds_mm':bounds_local(side_r,base),
            'base_control_world_matrix':matrix_mm(base.matrix_world),
            # V8 local +X is oriented toward the V5 boom's negative local-X direction.
            # V8 local origin is registered to the geometric envelope centre of the V5 U-channel.
            'v8_local_to_v5_world_registration_matrix':matrix_mm(
                base.matrix_world @ Matrix.Translation(Vector((0,0,0.008))) @ Matrix.Rotation(3.141592653589793,4,'Z')),
        }

    # Return to stowed pose for static interface comparison.
    scene.frame_set(1); bpy.context.view_layer.update()
    support_bounds=bounds_world(support)
    root=[float(v*MM) for v in lift.matrix_world.translation]
    reg_stowed=base.matrix_world @ Matrix.Translation(Vector((0,0,0.008))) @ Matrix.Rotation(3.141592653589793,4,'Z')
    ear_hole_points_local=[(18.0,-45.25,25.0),(18.0,45.25,25.0)]
    ear_hole_points_world_stowed=[[round(v*MM,6) for v in (reg_stowed @ Vector((x/ MM,y/ MM,z/ MM,1.0)))[:3]] for x,y,z in ear_hole_points_local]
    support_center=[sx*MM,sy*MM,((sz0+sz1)/2)*MM]
    root_to_support=[round(root[i]-support_center[i],6) for i in range(3)]
    # The bottom plate and circular boss occupy the same nominal space in the saved V5 geometry.
    btm=bounds_world(bottom)
    overlap_aabb=[]
    for i in range(3):
        overlap_aabb.append([round(max(btm[i][0],support_bounds[i][0]),6),round(min(btm[i][1],support_bounds[i][1]),6)])
    overlap_aabb_dims=[round(max(0.0,x[1]-x[0]),6) for x in overlap_aabb]

    # Independent exact Boolean intersection of the faceted pivot boss and solid bottom plate.
    def world_copy(src, name):
        mesh=src.data.copy(); mesh.transform(src.matrix_world)
        obj=bpy.data.objects.new(name,mesh); scene.collection.objects.link(obj); return obj
    boss_copy=world_copy(support,'_survey_boss_intersection')
    plate_copy=world_copy(bottom,'_survey_plate_intersection')
    mod=boss_copy.modifiers.new('_survey_exact_intersection','BOOLEAN')
    mod.operation='INTERSECT'; mod.solver='EXACT'; mod.object=plate_copy
    bpy.context.view_layer.objects.active=boss_copy; boss_copy.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm=__import__('bmesh').new(); bm.from_mesh(boss_copy.data)
    exact_overlap_volume=abs(bm.calc_volume(signed=True))*1e9
    bm.free()
    bpy.data.objects.remove(boss_copy,do_unlink=True); bpy.data.objects.remove(plate_copy,do_unlink=True)

    data={
      'schema_version':'1.0',
      'study':'front_arm_v5_v8_interface_registration_v1',
      'status':'measured_from_existing_cad_coordinate_registration_only_no_physical_metrology',
      'source_scene':str(SCENE),
      'v5_pivot_support':{
        'object':support.name,
        'mesh_vertices':len(support.data.vertices),
        'world_bounds_mm':support_bounds,
        'world_aabb_dimensions_mm':[round(x[1]-x[0],6) for x in support_bounds],
        'derived_circular_boss_center_world_mm':[round(support_center[0],6),round(support_center[1],6),round(support_center[2],6)],
        'derived_radius_mm_mean_mesh_vertex_radius':round(radius,6),
        'derived_diameter_mm':round(2*radius,6),
        'axial_thickness_z_mm':round((sz1-sz0)*MM,6),
        'physical_measurement':False,
      },
      'v5_arm_root':{
        'lift_control':'Front_Left_Lift_Control_V5',
        'yaw_control':'Front_Left_Yaw_Control_V5',
        'base_control':'Front_Left_Telescopic_Base_Control_V5',
        'root_origin_stowed_world_mm':[round(x,6) for x in root],
        'root_minus_support_center_mm':root_to_support,
        'section':'open U-channel, not a closed RHS',
        'outer_envelope_width_height_mm':[54.0,16.0],
        'length_mm':186.0,
        'wall_thickness_mm':2.0,
        'section_local_bounds_stowed_mm':{
          'bottom_plate':bounds_local(bottom,base),
          'left_side':bounds_local(side_l,base),
          'right_side':bounds_local(side_r,base),
        },
        'section_geometric_envelope_center_offset_z_from_root_mm':8.0,
        'section_area_centroid_from_bottom_mm':round((54*2*1 + 2*(2*14)*9)/(54*2+2*(2*14)),6),
        'lift_stroke_mm':36.0,
        'physical_measurement':False,
      },
      'registered_frames':frames,
      'v8_reference_frame':{
        'host':'RHS_76x88x4p5_R4p5_SCENARIO',
        'outer_section_yz_mm':[-38.0,38.0,-44.0,44.0],
        'wall_mm_scenario':4.5,
        'display_length_x_mm':100.0,
        'local_origin':'geometric centre of hypothetical RHS section and display length',
        'legacy_m5_mount_local_xz_mm':[18.0,44.5],
        'external_ear_mount_local_z_mm':25.0,
        'measured':False,
      },
      'registration_interpretation':{
        'frame_mapping':'V8 local +X is reversed onto V5 local −X so the V8 positive-X saddle/ear end points from the V5 arm root into the boom; local Y is also reversed; Z is preserved.',
        'origin_mapping':'V8 RHS section-envelope centre maps to the V5 U-channel geometric envelope centre (root datum +8 mm), not to the U-section area centroid.',
        'stowed_matrix_v5_world_from_v8_local':frames['1']['v8_local_to_v5_world_registration_matrix'],
        'raised_matrix_v5_world_from_v8_local':frames['16']['v8_local_to_v5_world_registration_matrix'],
        'yawed_matrix_v5_world_from_v8_local':frames['34']['v8_local_to_v5_world_registration_matrix'],
        'v8_ear_M5_hole_centres_local_mm':ear_hole_points_local,
        'v8_ear_M5_hole_centres_world_stowed_mm':ear_hole_points_world_stowed,
        'v8_legacy_m5_mount_world_stowed_mm':[round(root[0]-18,6),round(root[1],6),round(root[2]+8+44.5,6)],
        'ear_mount_height_above_v5_pivot_axis_mm':round(8+25,6),
        'legacy_m5_height_above_v5_pivot_axis_mm':round(8+44.5,6),
        'v5_u_channel_outer_sidewall_y_local_mm':[-27.0,27.0],
        'v8_ear_inner_contact_y_local_mm':[-38.0,38.0],
        'nominal_sidewall_to_v8_ear_inner_face_offset_mm':11.0,
        'transform_is_frame_registration_only':True,
        'direct_part_correspondence':False,
      },
      'existing_v5_geometry_overlap_diagnostic':{
        'bottom_plate_world_bounds_stowed_mm':btm,
        'pivot_boss_world_bounds_mm':support_bounds,
        'aabb_intersection_bounds_mm':overlap_aabb,
        'aabb_intersection_dimensions_mm':overlap_aabb_dims,
        'exact_boolean_intersection_volume_mm3':round(exact_overlap_volume,6),
        'source_bottom_plate_has_pivot_bore':False,
        'interpretation':'The V5 base bottom plate and circular pivot boss overlap in the nominal CAD envelope at the stowed pose. The bottom plate is a solid 2 mm plate with no pivot bore in the source builder; this is an unresolved modeled interface, not a verified bearing/contact or bolted joint.',
      },
      'section_comparison':{
        'v8_rhs_envelope_mm':[76.0,88.0],
        'v5_u_channel_envelope_mm':[54.0,16.0],
        'width_difference_v5_minus_v8_mm':-22.0,
        'height_difference_v5_minus_v8_mm':-72.0,
        'v5_channel_is_open':True,
        'v8_rhs_is_closed':True,
        'direct_section_substitution_possible':False,
      },
      'engineering_assessment':{
        'v8_saddle_or_ear_directly_compatible_with_v5':False,
        'new_adapter_design_started':False,
        'next_gate':'Resolve the existing V5 boss-to-U-channel overlapping solid interface and establish the actual pivot/bearing/fastener load path. Then design a separate adapter from the measured V5 datum; do not transfer V8 weld or RHS dimensions as if they were V5 features.',
      },
      'limitations':[
        'All dimensions are extracted from nominal Blender meshes and builder parameters, not physical metrology or manufacturing drawings.',
        'The 34 mm support AABB is a faceted circular boss; its axis, material, bearing function, bore and fastening are not qualified.',
        'The V5 U-channel is open and its current bottom plate intersects the support boss; the scene does not provide a finished mounting interface.',
        'The V8-to-V5 matrices register coordinate frames only; they do not assert common host geometry or physical fit.',
        'No adapter, strength, weld, bolt, bearing, fatigue, tolerance, FEA, manufacturing or vehicle-lifting approval is provided.',
      ],
      'authorization':{'physical_metrology_accepted':False,'interface_fit_accepted':False,'adapter_selected':False,'structural_approval':False,'fea_authorized':False,'manufacturing_release':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False},
    }
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(data,indent=2),encoding='utf-8')
    print('REPORT',OUT)
    print('PIVOT_BOSS_DIA_MM',round(2*radius,6),'THICKNESS_MM',round((sz1-sz0)*MM,6))
    print('ROOT_MINUS_SUPPORT_CENTER_MM',root_to_support)
    print('V5_CHANNEL_LOCAL_BOTTOM',data['v5_arm_root']['section_local_bounds_stowed_mm']['bottom_plate'])
    print('V5_CHANNEL_LOCAL_LEFT',data['v5_arm_root']['section_local_bounds_stowed_mm']['left_side'])
    print('V5_CHANNEL_LOCAL_RIGHT',data['v5_arm_root']['section_local_bounds_stowed_mm']['right_side'])
    print('AABB_OVERLAP_DIMS_MM',overlap_aabb_dims)
    print('EXACT_BOOLEAN_OVERLAP_MM3',round(exact_overlap_volume,6))
    print('STOWED_REGISTRATION',json.dumps(frames['1']['v8_local_to_v5_world_registration_matrix']))
    print('RAISED_REGISTRATION',json.dumps(frames['16']['v8_local_to_v5_world_registration_matrix']))
    print('YAWED_REGISTRATION',json.dumps(frames['34']['v8_local_to_v5_world_registration_matrix']))

if __name__=='__main__': main()
