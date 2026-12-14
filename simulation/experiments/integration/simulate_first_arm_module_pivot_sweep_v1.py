#!/usr/bin/env python3
"""Exact triangle-BVH pivot sweep for the first front-left arm + shoe module."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_first_arm_module_integration_v2_4.blend'
OUT=ROOT/'simulation/results/first_arm_module_pivot_sweep_v1_1.json'
OUT.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
scene.frame_set(1)
arm=bpy.data.objects.get('Front_Compact_v2_retracted_35')
telescope=bpy.data.objects.get('Front_Compact_v2_retracted_36')
module_root=bpy.data.objects.get('First_Arm_Module_Mount_Reference')
if not all((arm,telescope,module_root)): raise RuntimeError('Missing arm/module reference')
def descendant(o,root):
 p=o.parent
 while p:
  if p==root: return True
  p=p.parent
 return False
moving={arm,telescope}
for o in scene.objects:
 if o.type=='MESH' and descendant(o,module_root): moving.add(o)
attachment_collection=bpy.data.collections.get('Arm_to_End_Effector_Mount_V2_2') or bpy.data.collections.get('Arm_to_End_Effector_Mount_V2_4')
if attachment_collection:
 for o in attachment_collection.objects:
  if o.type=='MESH': moving.add(o)
# Include the module reference's children but not cameras/lights/ground.
moving_meshes=[o for o in moving if o.type=='MESH']
if not moving_meshes: raise RuntimeError('No moving mesh objects identified')
def mesh_snapshot(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
 me=ev.to_mesh()
 verts=[ev.matrix_world @ v.co for v in me.vertices]
 faces=[tuple(poly.vertices) for poly in me.polygons]
 ev.to_mesh_clear()
 return verts,faces
moving_data={o.name:mesh_snapshot(o) for o in moving_meshes}
pivot_interface_names={'Front_Compact_v2_retracted_33','Front_Compact_v2_retracted_34'}
static_objects=[o for o in scene.objects if o.type=='MESH' and o not in moving and o.name not in pivot_interface_names and o.name!='Studio_Ground' and not o.hide_render]
depsgraph=bpy.context.evaluated_depsgraph_get()
static_bvhs={}
for o in static_objects:
 v,f=mesh_snapshot(o)
 if f: static_bvhs[o.name]=BVHTree.FromPolygons(v,f,all_triangles=False,epsilon=1e-7)
pivot=Vector((-1.152,-0.120,0.062))
angles=list(range(0,91,5))
results=[]
all_pairs=set()
for deg in angles:
 a=math.radians(deg)
 rot=Matrix.Rotation(a,4,'Z')
 xform=Matrix.Translation(pivot) @ rot @ Matrix.Translation(-pivot)
 hits=[]
 for name,(verts,faces) in moving_data.items():
  tv=[xform @ v for v in verts]
  tree=BVHTree.FromPolygons(tv,faces,all_triangles=False,epsilon=1e-7)
  for other,bvh in static_bvhs.items():
   if tree.overlap(bvh):
    hits.append((name,other))
    all_pairs.add((deg,name,other))
 results.append({'angle_deg':deg,'collision_pair_count':len(hits),'collision_pairs':[{'moving':x,'static':y} for x,y in hits[:120]]})
report={
 'schema_version':'1.0','status':'pivot_sweep_completed',
 'source_scene':str(SOURCE),'pivot_world_mm':[-1152,-120,62],
 'moving_mesh_count':len(moving_meshes),'moving_meshes':sorted(o.name for o in moving_meshes),
 'static_obstacle_mesh_count':len(static_bvhs),'sample_angles_deg':angles,
 'method':'Exact Blender BVHTree triangle-surface overlap using world-space evaluated meshes transformed about the pivot; 5-degree angular sampling. The arm hinge mount and hinge are excluded as intentional pivot interface; all other chassis, wheel and vehicle meshes remain obstacles.',
 'results':results,
 'collision_free_samples':[r['angle_deg'] for r in results if r['collision_pair_count']==0],
 'samples_with_collisions':[r for r in results if r['collision_pair_count']>0],
 'excluded_pivot_interface_objects':sorted(pivot_interface_names),
 'limitations':'Pivot-only rigid sweep. Does not include telescope extension to tyre, pad quarter-turn, telescopic backing extension, continuous collision detection between 5-degree samples, loads or vehicle lifting safety.'
}
OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps({'status':report['status'],'moving_mesh_count':len(moving_meshes),'static_obstacle_mesh_count':len(static_bvhs),'angles':angles,'collision_free_samples':report['collision_free_samples'],'samples_with_collisions':[(x['angle_deg'],x['collision_pair_count'],x['collision_pairs'][:8]) for x in report['samples_with_collisions']],'report':str(OUT)},indent=2,ensure_ascii=False))
