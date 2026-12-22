#!/usr/bin/env python3
"""Evaluate a lift-then-pivot path for the first front-left arm.

Uses world-space triangle BVHs for Blender scene meshes and the assumed vehicle
underbody component proxies. Source scenes are never modified.
"""
import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
DIR=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SOURCE=DIR/'elantra_se_2025_robot_compact_v2_first_arm_module_integration_v2_4.blend'
UNDER=ROOT/'cad/reports/robot/underbody_component_collision_report_v1_1.json'
OUT=ROOT/'simulation/results/first_arm_pivot_lowering_v1.json'
OUT.parent.mkdir(parents=True,exist_ok=True)
MM=0.001
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
scene.frame_set(1)
arm=bpy.data.objects.get('Front_Compact_v2_retracted_35')
telescope=bpy.data.objects.get('Front_Compact_v2_retracted_36')
module_root=bpy.data.objects.get('First_Arm_Module_Mount_Reference')
if not all((arm,telescope,module_root)): raise RuntimeError('Required arm/module objects missing')
def descendant(o,root):
 p=o.parent
 while p:
  if p==root: return True
  p=p.parent
 return False
moving={arm,telescope}
for o in scene.objects:
 if o.type=='MESH' and descendant(o,module_root): moving.add(o)
for cn in ('Arm_to_End_Effector_Mount_V2_2','Arm_to_End_Effector_Mount_V2_4'):
 col=bpy.data.collections.get(cn)
 if col:
  moving.update(o for o in col.objects if o.type=='MESH')
for n in ('Slide_Lock_Pin_6mm','Slide_Lock_Stop_Tab'):
 o=bpy.data.objects.get(n)
 if o: moving.add(o)
moving_meshes=sorted((o for o in moving if o.type=='MESH'),key=lambda o:o.name)
# The arm hinge bracket and hinge barrel are intentional fixed interfaces.
intentional_pivot={'Front_Compact_v2_retracted_33','Front_Compact_v2_retracted_34'}
static_objects=[o for o in scene.objects if o.type=='MESH' and o not in moving
                and o.name not in intentional_pivot and o.name!='Studio_Ground'
                and not o.hide_render]
def snapshot(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
 me=ev.to_mesh()
 verts=[ev.matrix_world @ v.co for v in me.vertices]
 faces=[tuple(p.vertices) for p in me.polygons]
 ev.to_mesh_clear()
 return verts,faces
moving_data={o.name:snapshot(o) for o in moving_meshes}
static_bvhs={}
for o in static_objects:
 v,f=snapshot(o)
 if f: static_bvhs[o.name]=BVHTree.FromPolygons(v,f,all_triangles=False,epsilon=1e-7)
# Convert the provisional underbody proxy inventory from vehicle coordinates
# (X front, Y left, Z up) into the Blender model's (-X,-Y,+Z) convention.
under=json.loads(UNDER.read_text(encoding='utf-8'))
components=under['component_models']
def box_mesh(bounds):
 x0,x1,y0,y1,z0,z1=bounds
 pts=[(-x0,-y0,z0),(-x1,-y0,z0),(-x1,-y1,z0),(-x0,-y1,z0),
      (-x0,-y0,z1),(-x1,-y0,z1),(-x1,-y1,z1),(-x0,-y1,z1)]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 return [Vector(p)*MM for p in pts],faces
def ellipsoid_mesh(center,radii,seg=16,rings=10):
 cx,cy,cz=center; rx,ry,rz=radii
 verts=[]
 for j in range(rings+1):
  phi=math.pi*j/rings
  for i in range(seg):
   th=2*math.pi*i/seg
   x=cx+rx*math.sin(phi)*math.cos(th); y=cy+ry*math.sin(phi)*math.sin(th); z=cz+rz*math.cos(phi)
   verts.append(Vector((-x,-y,z))*MM)
 faces=[]
 for j in range(rings):
  for i in range(seg):
   a=j*seg+i; b=j*seg+(i+1)%seg; c=(j+1)*seg+(i+1)%seg; d=(j+1)*seg+i
   faces.append((a,b,c,d))
 return verts,faces
def tube_mesh(centerline,radius,seg=12):
 verts=[]; faces=[]
 points=[Vector((-p[0],-p[1],p[2]))*MM for p in centerline]
 r=radius*MM
 for a,b in zip(points[:-1],points[1:]):
  d=(b-a).normalized(); ref=Vector((0,0,1)) if abs(d.z)<0.9 else Vector((0,1,0))
  u=d.cross(ref).normalized(); v=d.cross(u).normalized(); base=len(verts)
  for q in (a,b):
   for i in range(seg):
    t=2*math.pi*i/seg; verts.append(q+r*(u*math.cos(t)+v*math.sin(t)))
  faces.append(tuple(base+i for i in reversed(range(seg))))
  faces.append(tuple(base+seg+i for i in range(seg)))
  for i in range(seg):
   j=(i+1)%seg; faces.append((base+i,base+j,base+seg+j,base+seg+i))
 return verts,faces
under_bvhs={}
for c in components:
 shape=c.get('shape'); name='UNDERBODY:'+c['id']
 if shape=='box': v,f=box_mesh(c['bounds'])
 elif shape=='ellipsoid': v,f=ellipsoid_mesh(c['center'],c['radii'])
 elif shape=='tube': v,f=tube_mesh(c['centerline'],c['radius_mm'])
 else: continue
 if f: under_bvhs[name]=BVHTree.FromPolygons(v,f,all_triangles=False,epsilon=1e-7)
obstacles={**static_bvhs,**under_bvhs}
# Nominal global envelope limit from the vehicle reference; this is a screen,
# not a locally measured body clearance.
max_z0=max(max(v.z for v in verts) for verts,faces in moving_data.values() if verts)/MM
pivot=Vector((-1152,-120,62))*MM
angles=list(range(0,91,5))
candidates=[30,32,34,36,38,40,42,44]
results=[]
def test_transform(transform):
 hits=[]
 for name,(verts,faces) in moving_data.items():
  moved=[transform @ p for p in verts]
  tree=BVHTree.FromPolygons(moved,faces,all_triangles=False,epsilon=1e-7)
  for obs,bvh in obstacles.items():
   if tree.overlap(bvh): hits.append((name,obs))
 return hits
for lift in candidates:
 vertical_hits=[]
 # Lift in 2 mm increments while still folded. Ignore only the two designed
 # hinge contacts; all other scene and underbody proxy geometry remains active.
 for dz in range(2,lift+1,2):
  tf=Matrix.Translation(Vector((0,0,dz*MM)))
  vertical_hits.extend((dz,a,b) for a,b in test_transform(tf))
 # Pivot at full lift in 5-degree increments.
 rotation_hits=[]
 for deg in angles:
  a=math.radians(deg)
  rot=Matrix.Translation(Vector((0,0,lift*MM))) @ Matrix.Translation(pivot) @ Matrix.Rotation(a,4,'Z') @ Matrix.Translation(-pivot)
  rotation_hits.extend((deg,x,y) for x,y in test_transform(rot))
 # After the 90-degree pivot, lower the assembly in 2 mm increments to nominal height.
 lowering_hits=[]
 rot90=Matrix.Translation(pivot) @ Matrix.Rotation(math.pi/2,4,'Z') @ Matrix.Translation(-pivot)
 for dz in range(lift-2,-1,-2):
  tf=Matrix.Translation(Vector((0,0,dz*MM))) @ rot90
  lowering_hits.extend((dz,a,b) for a,b in test_transform(tf))
 height_top=max_z0+lift
 global_margin=139.7-height_top
 results.append({
  'lift_mm':lift,'top_of_moving_assembly_mm':round(height_top,2),
  'global_min_clearance_margin_mm':round(global_margin,2),
  'vertical_lift_collision_count':len(vertical_hits),
  'vertical_lift_collisions':[{ 'lift_position_mm':z,'moving':a,'obstacle':b} for z,a,b in vertical_hits[:40]],
  'pivot_rotation_collision_count':len(rotation_hits),
  'post_pivot_lowering_collision_count':len(lowering_hits),
  'post_pivot_lowering_collisions':[{'remaining_lift_mm':z,'moving':a,'obstacle':b} for z,a,b in lowering_hits[:80]],
  'pivot_rotation_collisions_by_angle':{
   str(deg):[{'moving':a,'obstacle':b} for d,a,b in rotation_hits if d==deg][:30]
   for deg in angles if any(d==deg for d,_,_ in rotation_hits)
  },
  'collision_free_rotation_angles':[deg for deg in angles if not any(d==deg for d,_,_ in rotation_hits)],
  'passes_geometric_screen':not vertical_hits and not rotation_hits and not lowering_hits and global_margin>=5.0
 })
passed=[r for r in results if r['passes_geometric_screen']]
report={
 'schema_version':'1.0','status':'vertical_lift_pivot_path_screen_completed',
 'source_scene':str(SOURCE),'pivot_world_mm':[-1152,-120,62],
 'moving_mesh_count':len(moving_meshes),'moving_meshes':[o.name for o in moving_meshes],
 'robot_and_vehicle_mesh_obstacle_count':len(static_bvhs),
 'assumed_underbody_proxy_count':len(under_bvhs),
 'assumed_underbody_proxy_caveat':under.get('status','proxy model; assumed positions and sections'),
 'method':'World-space triangle BVH intersections. Folded assembly is raised at 2 mm increments, then rotated about world Z in 5-degree increments at each candidate lift. Vehicle underbody proxies are triangulated from the provisional inventory and mapped to Blender coordinates.',
 'vehicle_global_min_ground_clearance_mm':139.7,
 'minimum_required_global_margin_mm':5.0,
 'baseline_moving_assembly_top_mm':round(max_z0,2),
 'candidate_lifts_mm':candidates,'candidate_results':results,
 'recommended_minimum_lift_mm':min((r['lift_mm'] for r in passed),default=None),
 'limitations':'A positive result would validate only the lift-then-pivot phase against the current mesh/proxy scene. It does not validate telescope extension across the remaining gap to the tire, pad lowering at the tip, continuous collision between samples finer than 2 mm/5 degrees, suspension travel, manufacturing tolerances, structural loads or vehicle-lifting safety.'
}
OUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps({'status':report['status'],'moving_mesh_count':len(moving_meshes),'scene_obstacle_count':len(static_bvhs),'underbody_proxy_count':len(under_bvhs),'baseline_top_mm':round(max_z0,2),'results':[{'lift_mm':r['lift_mm'],'top_mm':r['top_of_moving_assembly_mm'],'margin_mm':r['global_min_clearance_margin_mm'],'lift_collisions':r['vertical_lift_collision_count'],'pivot_collisions':r['pivot_rotation_collision_count'],'lowering_collisions':r['post_pivot_lowering_collision_count'],'free_angles':r['collision_free_rotation_angles'],'passes':r['passes_geometric_screen']} for r in results],'recommended_minimum_lift_mm':report['recommended_minimum_lift_mm'],'report':str(OUT)},indent=2,ensure_ascii=False))
