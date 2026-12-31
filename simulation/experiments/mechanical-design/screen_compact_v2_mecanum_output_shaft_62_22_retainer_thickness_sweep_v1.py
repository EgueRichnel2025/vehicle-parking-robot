import bpy, json, math, bmesh
from pathlib import Path
ROOT=Path('/home/richnel/vehicle-parking-robot-work')
BASE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2'
SCENE=BASE/'compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend'
REPORT=ROOT/'simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json'
OUT=Path('/home/richnel/vehicle-parking-robot-work/simulation/results/compact_v2_mecanum_output_shaft_62_22_retainer_thickness_sweep_v1.json')
d=json.loads(REPORT.read_text())
bpy.ops.wm.open_mainfile(filepath=str(SCENE))

def y_cyl(name,r,depth,center):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r/1000, depth=depth/1000, location=tuple(v/1000 for v in center), rotation=(math.pi/2,0,0))
    o=bpy.context.object; o.name=name; return o

def bool_apply(target, operand, op='DIFFERENCE'):
    m=target.modifiers.new('TEMP_BOOLEAN','BOOLEAN'); m.operation=op; m.solver='EXACT'; m.object=operand
    bpy.ops.object.select_all(action='DESELECT'); target.select_set(True); bpy.context.view_layer.objects.active=target
    bpy.ops.object.modifier_apply(modifier=m.name); bpy.data.objects.remove(operand,do_unlink=True); bpy.context.view_layer.update()

def topology(o):
    bm=bmesh.new(); bm.from_mesh(o.data); nm=sum(not e.is_manifold for e in bm.edges); bd=sum(e.is_boundary for e in bm.edges); v=abs(bm.calc_volume(signed=True))*1e9; bm.free()
    return {'closed':nm==0 and bd==0 and len(o.data.polygons)>0,'nonmanifold':nm,'boundary':bd,'volume_mm3':v}

def intersect(a,b):
    p=a.copy(); p.data=a.data.copy(); bpy.context.scene.collection.objects.link(p)
    m=p.modifiers.new('TEMP_INTERSECTION','BOOLEAN');m.operation='INTERSECT';m.solver='EXACT';m.object=b
    bpy.ops.object.select_all(action='DESELECT');p.select_set(True);bpy.context.view_layer.objects.active=p
    try:
        bpy.ops.object.modifier_apply(modifier=m.name); s=topology(p); return {'volume_mm3':s['volume_mm3'],'closed':s['closed'],'faces':len(p.data.polygons)}
    except Exception as e:return {'error':type(e).__name__+': '+str(e)}
    finally:bpy.data.objects.remove(p,do_unlink=True);bpy.context.view_layer.update()

# One representative output shaft exercises both sides; full repeat follows if a candidate survives.
shaft_name='CONTINUOUS_OUTPUT_SHAFT | Front | 8'
shaft=bpy.data.objects[shaft_name]
center_sign=1 if shaft.matrix_world.translation.y>0 else -1
site_bearings=[x for x in d['bearing_envelopes'] if x['platform']=='Front' and x['shaft_code']=='8']
site_housing=next(x for x in d['housing_geometry'] if x['platform']=='Front' and x['shaft_code']=='8')
rail_suffix='00'
rail=bpy.data.objects[f"MECANUM_OUTPUT_SHAFT_62_22_HOUSING_RAIL_CANDIDATE_V1 | Front | {rail_suffix}"]
site_adjacency=next(x for x in d['adjacent_mesh_clearance']['sleeve_probes'] if x['platform']=='Front' and x['shaft_code']=='8')['adjacent_mesh_checks']
neighbors=[bpy.data.objects[n] for n in site_adjacency]
results=[]
for br in site_bearings:
    side=br['side']; outdir=(-center_sign if side=='INBOARD' else center_sign)
    cy=float(br['center_mm'][1]); face=cy+outdir*7.0
    bearing=bpy.data.objects[br['bearing_envelope']]
    for t in [0.8,1.0,1.2,1.5,2.0]:
        cap=y_cyl(f'TEMP_CAP_{side}_{t}',32.0,t,(br['center_mm'][0],face+outdir*t/2,br['center_mm'][2]))
        bore=y_cyl('TEMP_CAP_BORE',22.0,t+0.4,(br['center_mm'][0],face+outdir*t/2,br['center_mm'][2])); bool_apply(cap,bore)
        # Four M3 clearance holes on PCD58; this is an envelope screen, not a fastener selection.
        for i,ang in enumerate([0,math.pi/2,math.pi,3*math.pi/2]):
            x=br['center_mm'][0]+29.0*math.cos(ang); z=br['center_mm'][2]+29.0*math.sin(ang)
            h=y_cyl(f'TEMP_M3_CLEAR_{i}',1.7,t+0.4,(x,face+outdir*t/2,z)); bool_apply(cap,h)
        topo=topology(cap)
        tests=[]
        for ob in [rail,shaft,bearing]+neighbors:
            tests.append({'object':ob.name,**intersect(cap,ob)})
        results.append({'side':side,'thickness_mm':t,'topology':topo,'intersections':tests})
        bpy.data.objects.remove(cap,do_unlink=True); bpy.context.view_layer.update()
OUT.write_text(json.dumps({'study':'outer-race retainer face-ring packaging screen','date':'2026-12-31','source_scene':'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend','thicknesses_mm':[0.8,1.0,1.2,1.5,2.0],'outer_diameter_mm':64.0,'inner_diameter_mm':44.0,'clearance_hole_diameter_mm':3.4,'clearance_hole_pcd_mm':58.0,'exact_boolean_residual_ceiling_mm3':0.05,'scene_sha256_expected':d['candidate_scene']['sha256'],'platform':'Front','shaft_code':'8','patterns':{'ring_od_mm':64,'ring_id_mm':44,'bolt_pattern':'4x M3 clearance Ø3.4 on PCD58','bolt_pattern_is_catalog_or_selected':False},'results':results},indent=2)+'\n')
print('WROTE',OUT)
for r in results:
 bad=[x for x in r['intersections'] if x.get('volume_mm3',0)>1e-4 or x.get('error')]
 print(r['side'],r['thickness_mm'],'topology',r['topology'],'bad',[(x['object'],x.get('volume_mm3'),x.get('error')) for x in bad])
