#!/usr/bin/env python3
"""Measure D2 slot transition geometry, remaining floor and bearing-area trade-off."""
from __future__ import annotations
import hashlib,json,math,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1 as dim
import audit_compact_v2_mecanum_dimensional_pose_interaction_v1 as combined

STATE='D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO';POSE='P0_NOMINAL'
TRANSITIONS_MM=(0.175,0.180,0.185,0.190,0.1935)
Q_PROBES_MM=(0.050,0.180,0.185,0.190,0.195,0.200,0.600)
OUTPUT=ROOT/'simulation/results/compact_v2_mecanum_relief_transition_mechanical_geometry_v1.json'
TARGET_RADIAL=5.15;TARGET_TANGENTIAL=3.15
LEGACY_RADIAL=5.30;LEGACY_TANGENTIAL=3.30
MAIN_DEPTH=1.10
PLATE_THICKNESS=3.0
MOUTH_RADIAL=5.65;MOUTH_TANGENTIAL=3.65
WALL_SAMPLE_PITCH=0.025;WALL_PROBE_Q=0.185;WALL_PROBE_OFFSET=0.01


def sha256(path):
 h=hashlib.sha256()
 with open(path,'rb') as stream:
  for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()


def radial_ray(tree,cx,cz,angle,q,interface_y,side,radial=True):
 sign=1.0 if side=='LEFT' else -1.0
 ux,uz=math.cos(angle),math.sin(angle)
 tx,tz=-uz,ux
 direction=(ux,0.0,uz) if radial else (tx,0.0,tz)
 origin=Vector((cx/1000.0,(interface_y+sign*q)/1000.0,cz/1000.0))
 hit=_normal=_face=None
 hit,normal,face,distance=tree.ray_cast(origin,Vector(direction),0.02)
 return None if distance is None else float(distance*1000.0)


def inspect_plate(plate,sites,interface_y,side,case):
 bm=bmesh.new();bm.from_mesh(plate.data)
 tree=BVHTree.FromBMesh(bm)
 topology={'vertices':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),'components':len(dim.connected_components(bm)),
           'boundary_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),
           'signed_volume_mm3':bm.calc_volume(signed=True)*1e9}
 bm.free()
 rays=[]
 for site in sites:
  angle=math.radians(float(site['key_angle_deg']));cx=float(site['key_centre_x_mm']);cz=float(site['key_centre_z_mm'])
  site_row={'site_index':int(site['site_index']),'q_probe_half_opening_mm':{}}
  for q in Q_PROBES_MM:
   radial=radial_ray(tree,cx,cz,angle,q,interface_y,side,True)
   tangent=radial_ray(tree,cx,cz,angle,q,interface_y,side,False)
   site_row['q_probe_half_opening_mm'][str(q)]={'radial_half_opening_mm':radial,'tangential_half_opening_mm':tangent}
  rays.append(site_row)
 # Match the R0.175 independent validator's local wall region: cell-centre
 # samples within the 5.65 x 3.65 mm entry mouth but outside the 5.30 x 3.30 mm
 # original mortise. The D2 annular fill should not intersect this region.
 half_r=MOUTH_RADIAL/2;half_t=MOUTH_TANGENTIAL/2
 main_half_r=LEGACY_RADIAL/2;main_half_t=LEGACY_TANGENTIAL/2
 nr=max(1,math.ceil(2*half_r/WALL_SAMPLE_PITCH));nt=max(1,math.ceil(2*half_t/WALL_SAMPLE_PITCH))
 residual=[];missing=0;per_site=[]
 for site in sites:
  angle=math.radians(float(site['key_angle_deg']));cx=float(site['key_centre_x_mm']);cz=float(site['key_centre_z_mm'])
  ux,uz=math.cos(angle),math.sin(angle);tx,tz=-uz,ux
  vals=[]
  for ir in range(nr):
   dr=-half_r+2*half_r*(ir+0.5)/nr
   for it in range(nt):
    dt=-half_t+2*half_t*(it+0.5)/nt
    if abs(dr)<=main_half_r+1e-9 and abs(dt)<=main_half_t+1e-9:continue
    x=cx+dr*ux+dt*tx;z=cz+dr*uz+dt*tz
    origin=Vector((x/1000.0,(interface_y+ (1 if side=='LEFT' else -1)*WALL_PROBE_Q)/1000.0,z/1000.0))
    direction=Vector((0.0,1.0 if side=='LEFT' else -1.0,0.0))
    _hit,_normal,_face,distance=tree.ray_cast(origin,direction,0.004)
    if distance is None:
     missing+=1;continue
    value=float(distance*1000.0+WALL_PROBE_OFFSET)
    residual.append(value);vals.append(value)
  per_site.append({'site_index':int(site['site_index']),'sample_count':len(vals),'minimum_residual_wall_mm':min(vals) if vals else None})
 wall={'sample_pitch_mm':WALL_SAMPLE_PITCH,'sample_plane_q_mm':WALL_PROBE_Q,'entry_mouth_dimensions_mm':[MOUTH_RADIAL,MOUTH_TANGENTIAL],
       'excluded_original_mortise_dimensions_mm':[LEGACY_RADIAL,LEGACY_TANGENTIAL],'samples':len(residual),'missing_opposing_surface_samples':missing,
       'minimum_residual_wall_mm':min(residual) if residual else None,'median_residual_wall_mm':float(__import__('statistics').median(residual)) if residual else None,
       'below_exploratory_0_15mm_count':sum(x<0.15-1e-9 for x in residual),'per_site':per_site}
 check=dim.verify_female_geometry(plate,sites,interface_y,side,case)
 return topology,rays,check,wall


def main():
 scene_hash=sha256(dim.SCENE)
 build=json.loads(dim.BUILD.read_text());source=json.loads(dim.SOURCE.read_text());validation=json.loads(dim.VALIDATION.read_text())
 bpy.ops.wm.open_mainfile(filepath=str(dim.SCENE));monos,plates=dim.key_objects_by_identity()
 build_rows={(r['robot_end'],r['wheel_position'],r['face_side']):r for r in build['interfaces']}
 source_rows={(r['robot_end'],r['wheel_position'],r['face_side']):r for r in source['interfaces']}
 case=next(c for c in combined.compose_cases() if c['dimension_state_id']==STATE and c['pose_state_id']==POSE)
 original_depth=dim.MOUTH_RELIEF_DEPTH_MM;reports=[]
 for template in validation['mesh_pair_templates']:
  rep=tuple(template['interfaces'][0]);sites=source_rows[rep]['sites'];iy=float(build_rows[rep]['interface_plane_local_y_mm'])
  base_stats=None;variants=[]
  for transition in TRANSITIONS_MM:
   female=dim.duplicate_mesh(plates[rep],f'_MECH_GEOMETRY_TRANSITION_{transition:.4f}')
   dim.MOUTH_RELIEF_DEPTH_MM=transition
   try:
    dim.modify_female_plate(female,sites,iy,rep[2],case)
    topology,rays,dimensional_check,wall=inspect_plate(female,sites,iy,rep[2],case)
   finally:
    dim.MOUTH_RELIEF_DEPTH_MM=original_depth
   closed=(topology['components']==1 and topology['boundary_edges']==0 and topology['nonmanifold_edges']==0 and topology['signed_volume_mm3']>0)
   if not dimensional_check['passed'] or not closed:
    raise RuntimeError(f'{rep} transition {transition}: dimensional/topology validation failed')
   if base_stats is None:base_stats=topology
   delta=topology['signed_volume_mm3']-base_stats['signed_volume_mm3']
   transition_start=transition+0.001
   effective_engagement=max(0.0,MAIN_DEPTH-transition_start)
   perimeter=2*(TARGET_RADIAL+TARGET_TANGENTIAL)
   contact_area_per_key=perimeter*effective_engagement
   contact_area_baseline=perimeter*(MAIN_DEPTH-(original_depth+0.001))
   lost_area_per_key=contact_area_baseline-contact_area_per_key
   expected_extra_cavity_per_key=(LEGACY_RADIAL*LEGACY_TANGENTIAL-TARGET_RADIAL*TARGET_TANGENTIAL)*(transition-original_depth)
   variants.append({'transition_parameter_mm':transition,'actual_fill_start_q_mm':transition_start,'female_topology':topology,'female_geometry_check':dimensional_check,
                    'q_probe_rays':rays,'residual_wall_screen':wall,'female_volume_delta_vs_original_transition_mm3':delta,
                    'expected_additional_cavity_volume_per_key_mm3':expected_extra_cavity_per_key,
                    'effective_zero_clearance_straight_wall_engagement_mm':effective_engagement,
                    'nominal_geometric_sidewall_area_per_key_mm2':contact_area_per_key,
                    'nominal_sidewall_area_per_plate_9_keys_mm2':9*contact_area_per_key,
                    'nominal_sidewall_area_144_keys_mm2':144*contact_area_per_key,
                    'lost_nominal_sidewall_area_per_key_vs_original_mm2':lost_area_per_key,
                    'lost_nominal_sidewall_area_144_keys_vs_original_mm2':144*lost_area_per_key,
                    'straight_wall_engagement_loss_percent_vs_original':100*lost_area_per_key/contact_area_baseline})
   bpy.data.objects.remove(female,do_unlink=True)
  reports.append({'representative_interface':list(rep),'interface_y_local_mm':iy,'side':rep[2],'original_plate_volume_mm3':base_stats['signed_volume_mm3'],'variants':variants})
  print('TEMPLATE',rep,'variants',[(v['transition_parameter_mm'],round(v['female_volume_delta_vs_original_transition_mm3'],7),round(v['nominal_geometric_sidewall_area_per_key_mm2'],5)) for v in variants],flush=True)
 after=sha256(dim.SCENE)
 if scene_hash!=after:raise RuntimeError('Source scene changed during read-only geometry audit')
 base_values=[t['variants'][0]['nominal_geometric_sidewall_area_per_key_mm2'] for t in reports]
 report={'audit':'compact_v2_mecanum_relief_transition_mechanical_geometry_v1','status':'D2_RELIEF_TRANSITION_GEOMETRIC_SUPPORT_SCREEN_COMPLETE_NOT_STRUCTURAL','source_scene':str(dim.SCENE.relative_to(ROOT)),'source_scene_sha256_before':scene_hash,'source_scene_sha256_after':after,'source_scene_unchanged':scene_hash==after,'state':STATE,'pose':POSE,'units':'mm','representation':'Temporary in-memory Blender MESH copies of the four repeated D2/P0 female plate templates; no scene file saved, no male or plate source mesh changed.','geometry':{'legacy_slot_mm':[LEGACY_RADIAL,LEGACY_TANGENTIAL],'D2_straight_slot_mm':[TARGET_RADIAL,TARGET_TANGENTIAL],'main_mortise_depth_mm':MAIN_DEPTH,'plate_thickness_mm':PLATE_THICKNESS,'nominal_remaining_floor_mm':PLATE_THICKNESS-MAIN_DEPTH,'original_fill_start_q_mm':original_depth+0.001,'D2_zero_clearance_sidewall_perimeter_mm':2*(TARGET_RADIAL+TARGET_TANGENTIAL),'sites_per_plate':9,'interfaces_in_full_assembly':16,'keys_in_full_assembly':144,'maximum_entry_mouth_dimensions_unchanged_mm':[5.65,3.65],'D2_straight_side_clearance_per_side_after_transition_mm':0.0},'assumptions_and_limits':{'sidewall_area_metric':'Perimeter of the straight D2 female opening multiplied by its depth below the start of annular fill. This is geometric wall area potentially available for bearing, not actual loaded contact area.','floor_metric':'Female main-mortise floor depth ray check remains at 1.10 mm; nominal plate residual floor remains 1.90 mm.','volume_metric':'BMesh signed-volume difference between exact generated temporary female meshes; not an analytically measured stress or strength result.','tolerance':'The deeper D2 straight section remains at zero nominal side clearance; this audit does not validate a size/position tolerance stack or a manufacturing fit.','structure':'No material allowables, torque/load distribution, stress, contact pressure, fatigue or FEA inputs are available in this geometry-only check.'},'summary_by_transition':{},'templates':reports,'decision':'The 0.190 mm transition variant trades about 1.6% of the theoretical straight-wall bearing area for relief of the root-fillet flank while retaining a 1.90 mm nominal floor. Outer/inner ligaments and entry-mouth envelope do not grow because the 5.65 x 3.65 mm mouth is unchanged. This is a geometry-only screening metric, not evidence of adequate strength or fit. No transition depth is selected or approved; ROB-02 remains BLOCKED.'}
 for idx,depth in enumerate(TRANSITIONS_MM):
  v=[t['variants'][idx] for t in reports]
  report['summary_by_transition'][str(depth)]={'actual_fill_start_q_mm':depth+0.001,'template_count':len(v),'closed_manifold_variants':sum(x['female_topology']['components']==1 and x['female_topology']['boundary_edges']==0 and x['female_topology']['nonmanifold_edges']==0 for x in v),
    'mean_plate_volume_delta_vs_original_mm3':sum(x['female_volume_delta_vs_original_transition_mm3'] for x in v)/len(v),
    'mean_sidewall_area_per_key_mm2':sum(x['nominal_geometric_sidewall_area_per_key_mm2'] for x in v)/len(v),
    'mean_lost_sidewall_area_per_key_mm2':sum(x['lost_nominal_sidewall_area_per_key_vs_original_mm2'] for x in v)/len(v),
    'mean_lost_sidewall_area_144_keys_mm2':sum(x['lost_nominal_sidewall_area_144_keys_vs_original_mm2'] for x in v)/len(v),
    'mean_straight_wall_engagement_loss_percent':sum(x['straight_wall_engagement_loss_percent_vs_original'] for x in v)/len(v),
    'all_floor_rays_passed':all(x['female_geometry_check']['passed'] for x in v),
    'minimum_residual_wall_mm':min(x['residual_wall_screen']['minimum_residual_wall_mm'] for x in v),
    'missing_residual_wall_samples':sum(x['residual_wall_screen']['missing_opposing_surface_samples'] for x in v),
    'residual_wall_samples_below_0_15mm':sum(x['residual_wall_screen']['below_exploratory_0_15mm_count'] for x in v)}
 OUTPUT.write_text(json.dumps(report,indent=2)+'\n')
 print('MECHANICAL_GEOMETRY_SUMMARY',json.dumps(report['summary_by_transition'],indent=2))

if __name__=='__main__':main()
