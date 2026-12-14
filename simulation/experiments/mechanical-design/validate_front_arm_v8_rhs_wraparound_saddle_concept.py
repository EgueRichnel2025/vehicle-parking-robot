#!/usr/bin/env python3
"""Independent geometry/contact/access validation for the V8 wrap-around saddle concept."""
import bpy, json, math, bmesh
from pathlib import Path
from mathutils.bvhtree import BVHTree

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE_FILE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v8_rhs_wraparound_saddle_concept.blend'
SOURCE=ROOT/'cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json'
OUT=ROOT/'cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept_validation.json'
bpy.ops.wm.open_mainfile(filepath=str(SCENE_FILE))
scene=bpy.context.scene
scene.frame_set(1); bpy.context.view_layer.update()
MM=0.001

SADDLE='V8_RHS_Wraparound_Saddle_U_Profile_12mm'
HOST='Host_RHS_76x88x4p5_FullSection_V8'
STAGE='Stage_1_RHS_60x72x4_CutawayDetail'
CAP=['V7_Liner_Contact_Toe','V7_Deep_Transverse_Stop_Web',
     'V7_Side_Gusset_Left','V7_Side_Gusset_Right',
     'V7_Slotted_SideStrap_Left','V7_Slotted_SideStrap_Right']
TOOLS=['M5_HexKey_AccessEnvelope_Left','M5_HexKey_AccessEnvelope_Right']


def bounds(points):
    return [(min(p[i] for p in points),max(p[i] for p in points)) for i in range(3)]

def overlaps(a,b,eps=1e-10):
    return all(a[i][0] <= b[i][1]+eps and b[i][0] <= a[i][1]+eps for i in range(3))

def tri_data(obj):
    mesh=obj.data
    mesh.calc_loop_triangles()
    points=[obj.matrix_world@v.co for v in mesh.vertices]
    tris=[]
    for tri in mesh.loop_triangles:
        ids=tri.vertices
        tris.append((points[ids[0]],points[ids[1]],points[ids[2]]))
    flat=[p for tri in tris for p in tri]
    faces=[(3*i,3*i+1,3*i+2) for i in range(len(tris))]
    tree=BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-9)
    return bounds(points),tris,tree

def triangle_penetrates(a,b,eps=1e-8):
    ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
    eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
    na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
    axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
    for axis in axes:
        if axis.length_squared<1e-18: continue
        axis.normalize()
        pa=[p.dot(axis) for p in a]; pb=[p.dot(axis) for p in b]
        if max(pa)<=min(pb)+eps or max(pb)<=min(pa)+eps:
            return False
    return True

def pair_check(a,b):
    ba,ta,va=tri_data(a); bb,tb,vb=tri_data(b)
    if not overlaps(ba,bb):
        return {'aabb_overlap':False,'bvh_candidates':0,'penetrating_triangle_pairs':0}
    candidates=va.overlap(vb)
    hits=[]
    for i,j in candidates:
        if triangle_penetrates(ta[i],tb[j]): hits.append((i,j))
    return {'aabb_overlap':True,'bvh_candidates':len(candidates),
            'penetrating_triangle_pairs':len(hits),'examples':hits[:3]}

saddle=bpy.data.objects[SADDLE]
host=bpy.data.objects[HOST]
stage=bpy.data.objects[STAGE]

def dims_mm(obj):
    d=obj.dimensions
    return [round(d.x/MM,4),round(d.y/MM,4),round(d.z/MM,4)]

# Mesh pair checks: intended tangency between U saddle and RHS; no volumetric interpenetration.
pairs=[]
for a_name,b_name in [(SADDLE,HOST),(SADDLE,STAGE),(STAGE,HOST)]:
    res=pair_check(bpy.data.objects[a_name],bpy.data.objects[b_name])
    pairs.append({'a':a_name,'b':b_name,**res})

# Cap parts should abut, not penetrate, the external saddle; thread cylinders are
# intentionally excluded because their simplified unthreaded solids overlap the tap representation.
for cap_name in CAP:
    res=pair_check(saddle,bpy.data.objects[cap_name])
    pairs.append({'a':SADDLE,'b':cap_name,**res})

# Tool envelopes remain clear of physical components, including the saddle.
tool_rows=[]
physical=[o for o in bpy.data.objects if o.type=='MESH'
         and o.name not in TOOLS
         and o.name!='Liner_Extraction_Corridor_After_CapAndStageRemoval'
         and not o.name.startswith('ISO7379_M5_Thread_')]
for tool_name in TOOLS:
    tool=bpy.data.objects[tool_name]
    blockers=[]
    for obstacle in physical:
        res=pair_check(tool,obstacle)
        if res['penetrating_triangle_pairs']:
            blockers.append({'obstacle':obstacle.name,**res})
    tool_rows.append({'tool':tool_name,'blocker_count':len(blockers),'blockers':blockers[:8]})

# Extract actual watertight saddle mesh volume where possible.
bm=bmesh.new(); bm.from_mesh(saddle.data)
try:
    mesh_volume_mm3=abs(bm.calc_volume(signed=True))/(MM**3)
finally:
    bm.free()

geo={
 'saddle_dimensions_X_Y_Z_mm':dims_mm(saddle),
 'host_dimensions_X_Y_Z_mm':dims_mm(host),
 'stage_dimensions_X_Y_Z_mm':dims_mm(stage),
 'side_wall_contact_height_mm':26.0,
 'side_wall_contact_area_per_side_mm2':22.0*26.0,
 'roof_contact_area_mm2':22.0*76.0,
 'tap_drill_holes':2,
 'tap_drill_diameter_mm':4.2,
 'tap_drill_depth_mm':9.5,
 'remaining_material_behind_tap_mm':2.5,
 'actual_mesh_volume_mm3':round(mesh_volume_mm3,3),
 'actual_mesh_mass_estimate_kg_at_7850kg_m3':round(mesh_volume_mm3*1e-9*7850.0,5),
}
penetrations=sum(x['penetrating_triangle_pairs'] for x in pairs)
report={
 'schema_version':'1.0',
 'study':'front_arm_v8_rhs_wraparound_saddle_concept_validation',
 'status':'validated_sampled_geometry_and_service_envelopes' if penetrations==0 and all(x['blocker_count']==0 for x in tool_rows) else 'validation_has_interferences',
 'scene':str(SCENE_FILE),
 'geometry':geo,
 'pair_checks':pairs,
 'pair_check_summary':{
  'pairs_checked':len(pairs),
  'bvh_candidates':sum(x['bvh_candidates'] for x in pairs),
  'penetrating_triangle_pairs':penetrations,
  'saddle_host_interface_is_intended_tangent':True,
 },
 'tool_access':{
  'envelopes_checked':len(tool_rows),
  'blocker_count':sum(x['blocker_count'] for x in tool_rows),
  'rows':tool_rows,
 },
 'limitations':[
  'Collision validation is limited to the local V8 scene and the neutral state; it is not a full robot/vehicle packaging sweep.',
  'The V8 saddle is not welded to the RHS in the scene. Tangent contact does not prove load transfer or weld accessibility.',
  'The M5 thread solids are simplified and excluded from collision checks because their cylindrical proxies intentionally overlap the tapped bores.',
  'No FEA, shell stress, local wall yielding, crippling, weld design, fatigue, proof load, manufacturing or physical test is included.',
  'The saddle dimensions are a packaging concept; corner radii, bend radius, seam location and manufacturing route remain undefined.',
 ],
}
OUT.write_text(json.dumps(report,indent=2),encoding='utf-8')
print('STATUS',report['status'])
print('SADDLE_DIMS_MM',geo['saddle_dimensions_X_Y_Z_mm'])
print('HOST_DIMS_MM',geo['host_dimensions_X_Y_Z_mm'])
print('PAIR_CHECKS',len(pairs),'BVH_CANDIDATES',report['pair_check_summary']['bvh_candidates'],'PENETRATIONS',penetrations)
print('TOOL_ENVELOPES',len(tool_rows),'BLOCKERS',report['tool_access']['blocker_count'])
print('SADDLE_VOLUME_MM3',geo['actual_mesh_volume_mm3'],'MASS_ESTIMATE_KG',geo['actual_mesh_mass_estimate_kg_at_7850kg_m3'])
print('REPORT',OUT)
