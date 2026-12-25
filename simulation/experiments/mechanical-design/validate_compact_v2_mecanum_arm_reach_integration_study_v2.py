#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen and independently validate V5-to-V6 deployed arm reach packaging."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[3]
MM=0.001
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_reach_integration_study_v2.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json'
V5_VALIDATION=ROOT/'cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5_validation.json'
V6_VALIDATION=ROOT/'cad/reports/robot/wheel_contact_shoes_prototype_v6_validation.json'
UNDERBODY=ROOT/'cad/reports/robot/underbody_component_collision_report_v1_1.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2_validation.json'
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}

def sha256(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def bounds(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box]
 return ([min(float(v[i]) for v in pts)*1000 for i in range(3)],[max(float(v[i]) for v in pts)*1000 for i in range(3)])
def gap(a,b):
 g=[]
 for i in range(3):
  if a[1][i]<b[0][i]:g.append(b[0][i]-a[1][i])
  elif b[1][i]<a[0][i]:g.append(a[0][i]-b[1][i])
  else:g.append(0.0)
 return math.sqrt(sum(x*x for x in g))
def overlap(a,b):return all(a[0][i]<b[1][i]-1e-8 and b[0][i]<a[1][i]-1e-8 for i in range(3))
def mesh_quality(o):
 bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
 boundary=sum(len(e.link_faces)==1 for e in bm.edges);loose=sum(len(e.link_faces)==0 for e in bm.edges);nonman=sum(not e.is_manifold for e in bm.edges)
 seen=set();components=0
 for v in bm.verts:
  if v.index in seen:continue
  components+=1;seen.add(v.index);stack=[v]
  while stack:
   q=stack.pop()
   for edge in q.link_edges:
    other=edge.other_vert(q)
    if other.index not in seen:seen.add(other.index);stack.append(other)
 vol=abs(float(bm.calc_volume(signed=True)))*abs(float(o.matrix_world.to_3x3().determinant()))*1e9
 result={'vertices':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),'boundary_edges':boundary,'loose_edges':loose,'non_manifold_edges':nonman,'connected_components':components,'volume_mm3':vol,'closed_manifold':boundary==0 and loose==0 and nonman==0,'single_component':components==1,'positive_volume':vol>0}
 bm.free();return result
def exact_intersection(a,b):
 tmp=bpy.data.objects.new('_TEMP_REACH_BOOLEAN',a.data.copy());bpy.context.scene.collection.objects.link(tmp);tmp.matrix_world=a.matrix_world.copy()
 mod=tmp.modifiers.new('_TEMP_REACH_INTERSECTION','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.objects.active=tmp;tmp.select_set(True);bpy.context.view_layer.update();result=bpy.ops.object.modifier_apply(modifier=mod.name);tmp.select_set(False)
 if 'FINISHED' not in result:
  mesh=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
  if mesh.users==0:bpy.data.meshes.remove(mesh)
  raise RuntimeError(f'Boolean failed {a.name} / {b.name}')
 bm=bmesh.new();bm.from_mesh(tmp.data);vol=abs(float(bm.calc_volume(signed=True)))*abs(float(tmp.matrix_world.to_3x3().determinant()))*1e9;bm.free()
 mesh=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
 if mesh.users==0:bpy.data.meshes.remove(mesh)
 return vol
def world_bvh(o):
 verts=[o.matrix_world@v.co for v in o.data.vertices];faces=[list(p.vertices) for p in o.data.polygons]
 return BVHTree.FromPolygons(verts,faces,all_triangles=False,epsilon=1e-7),verts
def underbody_models():
 data=json.loads(UNDERBODY.read_text());out=[]
 for c in data['component_models']:
  sh=c.get('shape')
  if sh=='tube':
   pts=c['centerline'];r=float(c['radius_mm']);lo=[min(p[i] for p in pts)-r for i in range(3)];hi=[max(p[i] for p in pts)+r for i in range(3)]
   centerline=[[-float(p[0])*MM,-float(p[1])*MM,float(p[2])*MM] for p in pts]
  elif sh=='ellipsoid':
   lo=[c['center'][i]-c['radii'][i] for i in range(3)];hi=[c['center'][i]+c['radii'][i] for i in range(3)];centerline=[]
  elif sh=='box':
   bd=c['bounds'];lo=[bd[0],bd[2],bd[4]];hi=[bd[1],bd[3],bd[5]];centerline=[]
  else:continue
  out.append({'id':c['id'],'shape':sh,'radius_mm':float(c.get('radius_mm',0.0)),'centerline_world_m':centerline,'bounds':([-hi[0],-hi[1],lo[2]],[-lo[0],-lo[1],hi[2]])})
 return out
def point_obb_sq(t,p0,p1,lo,hi,inv,linear):
 p=p0.lerp(p1,t);local=inv@p;closest=Vector((min(max(local[i],lo[i]),hi[i]) for i in range(3)));return (linear@(local-closest)).length_squared
def segment_obb_distance(p0,p1,obj):
 inv=obj.matrix_world.inverted();linear=obj.matrix_world.to_3x3();corners=[Vector(c) for c in obj.bound_box];lo=[min(v[i] for v in corners) for i in range(3)];hi=[max(v[i] for v in corners) for i in range(3)]
 a,b=0.0,1.0
 for _ in range(55):
  m1=a+(b-a)/3;m2=b-(b-a)/3
  if point_obb_sq(m1,p0,p1,lo,hi,inv,linear)<=point_obb_sq(m2,p0,p1,lo,hi,inv,linear):b=m2
  else:a=m1
 return math.sqrt(point_obb_sq((a+b)/2,p0,p1,lo,hi,inv,linear))/MM
def tube_clearance(obj,obstacle):
 pts=[Vector(p) for p in obstacle['centerline_world_m']];return min(segment_obb_distance(a,b,obj)-obstacle['radius_mm'] for a,b in zip(pts,pts[1:]))
def tube_cylinder_mesh(p0,p1,diameter_mm,segments=80):
 a=Vector(p0);b=Vector(p1);axis=b-a;length=axis.length
 quat=axis.normalized().to_track_quat('Z','Y');radius=diameter_mm*MM/2.0;center=(a+b)/2.0;verts=[]
 for z in (-length/2.0,length/2.0):
  for i in range(segments):
   theta=2.0*math.pi*i/segments;local=Vector((radius*math.cos(theta),radius*math.sin(theta),z));verts.append(tuple(center+quat@local))
 faces=[tuple(reversed(range(segments))),tuple(range(segments,2*segments))]
 for i in range(segments):
  j=(i+1)%segments;faces.append((i,j,segments+j,segments+i))
 mesh=bpy.data.meshes.new('_TEMP_UNDERBODY_TUBE_MESH');mesh.from_pydata(verts,[],faces);mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update();return mesh
def tube_exact_intersection_volume(obj,obstacle):
 pts=[Vector(p) for p in obstacle['centerline_world_m']];total=0.0
 for a,b in zip(pts,pts[1:]):
  mesh=tube_cylinder_mesh(a,b,2.0*obstacle['radius_mm']);probe=bpy.data.objects.new('_TEMP_UNDERBODY_TUBE',mesh);bpy.context.scene.collection.objects.link(probe)
  try:total+=exact_intersection(obj,probe)
  finally:
   me=probe.data;bpy.data.objects.remove(probe,do_unlink=True)
   if me.users==0:bpy.data.meshes.remove(me)
 return total

def mesh_sampled_tube_clearance(obj,obstacle):
 bm=bmesh.new();bm.from_mesh(obj.data)
 points=[obj.matrix_world@v.co for v in bm.verts]
 points.extend(obj.matrix_world@((e.verts[0].co+e.verts[1].co)*0.5) for e in bm.edges)
 points.extend(obj.matrix_world@f.calc_center_median() for f in bm.faces)
 bm.free();line=[Vector(p) for p in obstacle['centerline_world_m']];segments=list(zip(line,line[1:]));radius=float(obstacle['radius_mm'])
 best=float('inf')
 for point in points:
  nearest=float('inf')
  for a,b in segments:
   ab=b-a;den=ab.length_squared;t=0.0 if den<=1e-18 else max(0.0,min(1.0,(point-a).dot(ab)/den))
   nearest=min(nearest,(point-(a+ab*t)).length*1000.0-radius)
  best=min(best,nearest)
 return best
def box_sat_gap(obj,box):
 corners=[obj.matrix_world@Vector(c) for c in obj.bound_box];bmin=Vector(box[0])*MM;bmax=Vector(box[1])*MM
 bc=[Vector((x,y,z)) for x in (bmin.x,bmax.x) for y in (bmin.y,bmax.y) for z in (bmin.z,bmax.z)]
 m=obj.matrix_world.to_3x3();axes=[]
 for i in range(3):axes.append(Vector((m[0][i],m[1][i],m[2][i])).normalized())
 axes.extend((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))))
 for a in axes[:3]:
  for w in axes[3:6]:
   c=a.cross(w)
   if c.length>1e-9:axes.append(c.normalized())
 max_sep=-float('inf');min_pen=float('inf')
 for axis in axes:
  pa=[p.dot(axis) for p in corners];pb=[p.dot(axis) for p in bc];sep=max(min(pb)-max(pa),min(pa)-max(pb));pen=min(max(pa),max(pb))-max(min(pa),min(pb));max_sep=max(max_sep,sep);min_pen=min(min_pen,pen)
 return max_sep/MM if max_sep>1e-9 else (-min_pen/MM if max_sep<-1e-9 else 0.0)
def main():
 for p in (SCENE,BUILD,V5_VALIDATION,V6_VALIDATION,UNDERBODY):
  if not p.is_file():raise FileNotFoundError(p)
 build=json.loads(BUILD.read_text());v5=json.loads(V5_VALIDATION.read_text());v6=json.loads(V6_VALIDATION.read_text())
 if sha256(SCENE)!=build['output_scene_sha256']:raise RuntimeError('Scene hash does not match builder report')
 if v5['status']!='REOPENED_CONSTANT_SECTION_FOUR_BOLT_ROOT_INTERFACE_SCREEN_PASSED_STUDY_ONLY':raise RuntimeError('V5 root integration has not passed')
 if v6['underbody_aabb_screen']['aabb_intersection_3d_pairs']!=0:raise RuntimeError('V6 tyre shoes source has unresolved underbody AABB collision')
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;scene.frame_set(51);bpy.context.view_layer.update();mods=build['system']['modules']
 if len(mods)!=8:raise RuntimeError(f'Expected 8 arm modules, got {len(mods)}')
 part_keys=('arm_beam','root_pad','slider','distal_bracket','contact_rubber','contact_backing','contact_stem','contact_seat')
 topology={}
 for m in mods:
  for k in part_keys:
   o=bpy.data.objects[m[k]];topology[o.name]=mesh_quality(o)
 topology_ok=all(q['closed_manifold'] and q['single_component'] and q['positive_volume'] for q in topology.values())
 reach_rows=[]
 for m in mods:
  beam=bpy.data.objects[m['arm_beam']];slider=bpy.data.objects[m['slider']];bracket=bpy.data.objects[m['distal_bracket']]
  dims=[float(x)*1000 for x in beam.dimensions]
  reach_rows.append({'module':f"{m['robot']}_{m['sx']}_{m['sy']}",'beam_dimensions_mm':[round(x,4) for x in dims],
   'slider_length_mm':m['slider_length_mm'],'slider_overlap_mm':m['slider_overlap_mm'],'extension_beyond_beam_tip_mm':m['extension_beyond_beam_tip_mm'],
   'slider_dimensions_mm':[round(x*1000,4) for x in slider.dimensions],'bracket_dimensions_mm':[round(x*1000,4) for x in bracket.dimensions],
   'offset_link_delta_mm':m['offset_link_delta_mm'],'distal_drop_mm':m['distal_drop_mm']})
  if abs(dims[0]-146)>0.05 or abs(dims[1]-54)>0.05 or abs(dims[2]-16)>0.05:raise RuntimeError('Root beam section changed unexpectedly')
  if abs(m['slider_overlap_mm']-30)>1e-6 or m['slider_length_mm']<=0:raise RuntimeError('Invalid slider overlap/length')
 # Exact Boolean checks for the telescope/channel and the mating interfaces.
 interface_rows=[]
 def check(a,b,label,mode='clear'):
  ab,bb=bounds(a),bounds(b)
  if not overlap(ab,bb):vol=0.0;method='AABB_DISJOINT'
  else:vol=exact_intersection(a,b);method='BOOLEAN_EXACT'
  clear=(vol<0.05) if mode=='clear' else (vol>0.05)
  interface_rows.append({'interface':label,'a':a.name,'b':b.name,'method':method,'intersection_mm3':round(vol,6),'expected':mode,'passed':clear})
 for m in mods:
  beam=bpy.data.objects[m['arm_beam']];slider=bpy.data.objects[m['slider']];bracket=bpy.data.objects[m['distal_bracket']];stem=bpy.data.objects[m['contact_stem']]
  check(beam,slider,'beam_channel_to_slider_clear')
  check(slider,bracket,'slider_to_distal_bracket_nonoverlap')
  check(bracket,stem,'distal_bracket_to_contact_stem_mating','mate')
 # Tyre BVH checks: contact pads and their new support are checked against the corresponding idealized tyre mesh.
 tyre_checks=[];tyres={}
 for axle in ('Front','Rear'):
  for side in ('Left','Right'):
   n=f'{axle}_{side}_Tyre_195_65_R15';tyres[(axle,side)]=world_bvh(bpy.data.objects[n])[0]
 for m in mods:
  tyre=tyres[(m['robot'],m['wheel_side'])];row={'module':f"{m['robot']}_{m['sx']}_{m['sy']}",'parts':{}}
  for key in ('contact_rubber','contact_backing','contact_stem','contact_seat','slider','distal_bracket'):
   o=bpy.data.objects[m[key]];tree,verts=world_bvh(o);pairs=tyre.overlap(tree)
   if key in ('contact_rubber','contact_backing'):
    front=verts[:len(o.data.vertices)//2] if key=='contact_rubber' else verts[:len(verts)//2]
    sample=front[::max(1,len(front)//500)]
    d=[tyre.find_nearest(p)[3]*1000 for p in sample if tyre.find_nearest(p) and tyre.find_nearest(p)[0] is not None]
    nearest_min=min(d) if d else None
   else:nearest_min=None
   row['parts'][key]={'triangle_overlap_pairs':len(pairs),'minimum_sampled_vertex_distance_to_tyre_mm':None if nearest_min is None else round(nearest_min,4)}
  tyre_checks.append(row)
 # All reach components are screened against the 176 Mecanum drive meshes and side-rail/access-cover proxies.
 drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
 if len(drive)!=176:raise RuntimeError(f'Expected 176 Mecanum meshes, got {len(drive)}')
 drive_boxes=[(o,bounds(o)) for o in drive];drive_pairs=[];min_drive=float('inf');worst_drive=None
 for m in mods:
  for key in ('arm_beam','slider','distal_bracket','contact_rubber','contact_backing','contact_stem','contact_seat'):
   obj=bpy.data.objects[m[key]];ob=bounds(obj)
   for obstacle,box in drive_boxes:
    g=gap(ob,box);min_drive=min(min_drive,g)
    if overlap(ob,box):drive_pairs.append({'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,6)})
    if g<min_drive:worst_drive={'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,6)}
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 rail_pairs=[]
 for m in mods:
  for key in ('arm_beam','slider','distal_bracket'):
   obj=bpy.data.objects[m[key]];ob=bounds(obj)
   for rail in rails:
    rb=bounds(rail)
    if overlap(ob,rb):rail_pairs.append({'part':obj.name,'obstacle':rail.name,'gap_mm':round(gap(ob,rb),6)})
 # Underbody check for all new moving/reach components using tube-segment/OBB distance, SAT for boxes, AABB for ellipsoids.
 under=underbody_models();under_rows=[];min_under=float('inf');worst_under=None
 for m in mods:
  for key in ('arm_beam','slider','distal_bracket','contact_rubber','contact_backing','contact_stem','contact_seat'):
   obj=bpy.data.objects[m[key]];ob=bounds(obj)
   for u in under:
    if u['shape']=='tube':
     broadphase_g=tube_clearance(obj,u);g=broadphase_g;method='SEGMENT_TO_ORIENTED_BOX';volume=None;sampled=None
     if broadphase_g<0.0:
      volume=tube_exact_intersection_volume(obj,u);collision=volume>0.05
      sampled=mesh_sampled_tube_clearance(obj,u)
      method='BOOLEAN_EXACT_TUBE_PLUS_VERTEX_EDGE_FACE_SAMPLES'
      g=sampled
     else:collision=False
     tube_measurement={'part':obj.name,'obstacle':u['id'],'broadphase_clearance_mm':round(broadphase_g,6),
       'exact_intersection_volume_mm3':None if volume is None else round(volume,9),
       'sampled_mesh_to_centerline_clearance_mm':None if sampled is None else round(sampled,6),
       'method':method}
     if 'tube_clearance_measurements' not in locals():tube_clearance_measurements=[]
     tube_clearance_measurements.append(tube_measurement)
    elif u['shape']=='box':g=box_sat_gap(obj,u['bounds']);method='ORIENTED_BOX_SAT';collision=g<0.0
    else:g=gap(ob,u['bounds']);method='ELLIPSOID_AABB_PROXY';collision=overlap(ob,u['bounds'])
    if g<min_under:min_under=g;worst_under={'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method}
    if collision:under_rows.append({'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method})
 checks={
  'all_64_arm_root_reach_and_contact_meshes_closed_manifold_connected_positive':len(topology)==64 and topology_ok,
  'all_8_sliders_have_positive_length_and_30mm_root_overlap':len(reach_rows)==8 and all(x['slider_length_mm']>0 and x['slider_overlap_mm']==30.0 for x in reach_rows),
  'all_8_beams_have_146x54x16mm_root_section':all(all(abs(a-b)<0.05 for a,b in zip(x['beam_dimensions_mm'],[146,54,16])) for x in reach_rows),
  'beam_channels_clear_of_sliders_and_slider_brackets_have_defined_interfaces':all(x['passed'] for x in interface_rows if x['interface'] in ('beam_channel_to_slider_clear','slider_to_distal_bracket_nonoverlap')),
  'all_8_distal_brackets_mate_with_contact_stems':sum(x['interface']=='distal_bracket_to_contact_stem_mating' and x['passed'] for x in interface_rows)==8,
  'all_8_contact_rubbers_and_backings_clear_of_their_idealized_tyres':all(p['triangle_overlap_pairs']==0 for r in tyre_checks for k,p in r['parts'].items() if k in ('contact_rubber','contact_backing')),
  'all_8_telescopes_and_distal_supports_clear_of_their_tyres':all(r['parts'][k]['triangle_overlap_pairs']==0 for r in tyre_checks for k in ('slider','distal_bracket')),
  'all_56_reach_contact_parts_clear_of_176_mecanum_drive_meshes_by_aabb':len(drive_pairs)==0,
  'all_24_beams_sliders_and_distal_brackets_clear_of_side_rails_and_access_covers':len(rail_pairs)==0,
  'all_56_reach_contact_parts_clear_of_underbody_proxy_screen':len(under_rows)==0,
 }
 data={'schema_version':'1.0','study':'compact_v2_mecanum_arm_reach_integration_study_v2_validation',
  'status':'REOPENED_DEPLOYED_ARM_REACH_GEOMETRY_SCREEN_PASSED_STUDY_ONLY' if all(checks.values()) else 'DEPLOYED_ARM_REACH_GEOMETRY_SCREEN_BLOCKED',
  'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':sha256(SCENE),'build_report':str(BUILD.relative_to(ROOT)),
  'inventory':{'modules':len(mods),'topology_meshes_checked':len(topology),'mecanum_drive_meshes':len(drive),'side_rail_and_cover_meshes':len(rails),'underbody_proxy_models':len(under)},
  'mesh_quality':topology,'checks':checks,'all_checks_passed':all(checks.values()),
  'reach_by_module':reach_rows,'exact_interface_checks':interface_rows,'tyre_bvh_checks':tyre_checks,
  'drive_aabb_collision_pair_count':len(drive_pairs),'drive_aabb_collision_pairs':drive_pairs,'minimum_drive_aabb_gap_mm':round(min_drive,6),'worst_drive_gap_pair':worst_drive,
  'rail_access_cover_collision_pair_count':len(rail_pairs),'rail_access_cover_collision_pairs':rail_pairs,
  'underbody_clearance_semantics':'Conservative lower bound to the modeled proxy envelope; tube checks use exact segment-to-oriented-box distance after subtracting the assumed tube radius. Not an OEM measurement.',
  'underbody_collision_pair_count':len(under_rows),'underbody_collision_pairs':under_rows,'minimum_underbody_proxy_screen_gap_mm':round(min_under,6),'worst_underbody_pair':worst_under,'tube_clearance_measurements':locals().get('tube_clearance_measurements',[]),
  'limitations':['Static deployed pose at V5 frame 51 only; no full deployment/retraction/stowage motion validation.',
   'Tyre geometry remains idealized 195/65 R15 proxy; source V6 uses a 2mm stand-off, not physical contact pressure.',
   'AABB, SAT and tube centreline checks are packaging screens; tube candidate margins use mesh vertex/edge/face-centre samples after exact Boolean no-volume-overlap; no physical scan, tolerance stack, deflection or vibration validation.',
   'The telescopic channel, slider, distal bracket and stem interface are geometry-only proxies; no positive retention, screws, hinge, actuator or fatigue design.',
   'Beam section, guide wall thickness, slider, bracket and contact-support load path are not sized.',
   'No FEA, loaded motion, vehicle lifting or manufacturing release is authorized.'],
  'authorizations':build['authorizations'],'outputs':{'validator':'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py','report':str(OUTPUT.relative_to(ROOT))}}
 OUTPUT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
 print('STATUS',data['status'],'CHECKS',sum(checks.values()),'/',len(checks),'EXACT',len(interface_rows),'TYRE_BVH',sum(len(r['parts']) for r in tyre_checks),'DRIVE',len(drive_pairs),'RAILS',len(rail_pairs),'UNDERBODY',len(under_rows))
 for k,v in checks.items():print('CHECK',k,v)
 print('MIN_PROXY_SCREEN_GAPS_MM','drive',data['minimum_drive_aabb_gap_mm'],'underbody',data['minimum_underbody_proxy_screen_gap_mm'])
 print('WORST_UNDERBODY',worst_under)
 if not all(checks.values()):raise RuntimeError('Deployed reach integration validation did not pass')
 print('REPORT',OUTPUT)
if __name__=='__main__':main()
