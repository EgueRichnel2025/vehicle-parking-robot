"""Conservative AABB access screen for 62/22 bearing inner-race retainers.

No hardware dimensions are selected. Parametric collars are diagnostic envelopes only.
"""
from __future__ import annotations
import bpy, hashlib, json
from mathutils import Vector
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend"
INPUT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json"
OUT = ROOT / "simulation/results/compact_v2_mecanum_62_22_inner_race_retention_access_v1.json"
DIAMETERS = (24.0, 26.0, 28.0, 32.0, 40.0)  # diagnostic envelopes, not hardware choices
WIDTHS = (0.8, 1.0, 1.2, 1.5, 1.6, 1.7, 2.0, 4.0)                   # diagnostic envelopes, not hardware choices

def sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()

def bbox(o):
    pts=[o.matrix_world @ Vector(v) for v in o.bound_box]
    return {
        'min':[min(p[i] for p in pts)*1000 for i in range(3)],
        'max':[max(p[i] for p in pts)*1000 for i in range(3)]}

def overlap(a,b):
    d=[min(a['max'][i],b['max'][i])-max(a['min'][i],b['min'][i]) for i in range(3)]
    return {'overlap_mm':d,'aabb_overlap':all(x>1e-5 for x in d)}

def main():
    source_hash=sha(SCENE); bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    ref=json.loads(INPUT_REPORT.read_text())
    site_rows=[]; sweep=[]
    for site in ref['adjacent_mesh_clearance']['sleeve_probes']:
        platform,code=site['platform'],site['shaft_code']
        shaft_name=f'CONTINUOUS_OUTPUT_SHAFT | {platform} | {code}'
        shaft=bpy.data.objects.get(shaft_name)
        if shaft is None: raise RuntimeError(f'Missing shaft {shaft_name}')
        sb=bbox(shaft); axis_x=(sb['min'][0]+sb['max'][0])/2; axis_z=(sb['min'][2]+sb['max'][2])/2
        adjacent=[]
        for name in site['adjacent_mesh_checks']:
            obj=bpy.data.objects.get(name)
            if obj is None: raise RuntimeError(f'Missing adjacent envelope {name}')
            adjacent.append({'name':name,'bbox':bbox(obj)})
        bearings=[]
        for side in ('INBOARD','OUTBOARD'):
            name=f'SKF_62_22_DIMENSIONAL_ENVELOPE_V1 | {platform} | {code} | {side}'
            obj=bpy.data.objects.get(name)
            if obj is None: raise RuntimeError(f'Missing bearing {name}')
            bb=bbox(obj)
            # The housing centreline sign identifies the outward direction of the rail.
            cy=(bb['min'][1]+bb['max'][1])/2
            rail_sign=1.0 if cy>0 else -1.0
            outward=rail_sign * (-1.0 if side=='INBOARD' else 1.0)
            face=bb['max'][1] if outward>0 else bb['min'][1]
            radial_neighbours=[]
            for adj in adjacent:
                ab=adj['bbox']
                radial_overlap=(min(axis_x+20.0,ab['max'][0])-max(axis_x-20.0,ab['min'][0])>0 and
                                min(axis_z+20.0,ab['max'][2])-max(axis_z-20.0,ab['min'][2])>0)
                if not radial_overlap: continue
                edge=ab['min'][1] if outward>0 else ab['max'][1]
                gap=(edge-face)*outward
                if gap >= -1e-5: radial_neighbours.append({'object':adj['name'],'axial_gap_mm':gap})
            corridor=min(radial_neighbours,key=lambda x:x['axial_gap_mm']) if radial_neighbours else None
            bearings.append({'name':name,'side':side,'bbox':bb,'outer_face_y_mm':face,'outward_sign':outward,
                'nearest_adjacent_axial_corridor':corridor})
            for od in DIAMETERS:
                for width in WIDTHS:
                    y0,y1=(face,face+outward*width)
                    env={'min':[axis_x-od/2,min(y0,y1),axis_z-od/2], 'max':[axis_x+od/2,max(y0,y1),axis_z+od/2]}
                    hits=[]
                    for adj in adjacent:
                        chk=overlap(env,adj['bbox'])
                        if chk['aabb_overlap']:
                            hits.append({'object':adj['name'],**chk})
                    sweep.append({'platform':platform,'shaft_code':code,'bearing_side':side,'diagnostic_od_mm':od,
                        'diagnostic_width_mm':width,'envelope_bbox_mm':env,'possible_aabb_clashes':hits,
                        'clear_by_aabb':not hits})
        site_rows.append({'platform':platform,'shaft_code':code,'shaft_bbox_mm':sb,
            'shaft_diameter_bbox_mm':sb['max'][0]-sb['min'][0],
            'bearing_sites':bearings,'adjacent_envelopes':adjacent})
    clear=sum(x['clear_by_aabb'] for x in sweep)
    report={'audit':'compact_v2_mecanum_62_22_inner_race_retention_access_v1','date':'2026-12-31',
      'status':'INNER_RACE_RETENTION_ACCESS_NOT_DEMONSTRATED_AABB_SCREEN_ONLY',
      'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256_before':source_hash,
      'source_scene_sha256_after':sha(SCENE),'source_scene_unchanged':source_hash==sha(SCENE),
      'catalogue_context':{'bearing_reference':'SKF 62/22 dimensional envelope','nominal_bore_mm':22.0,
        'nominal_outer_diameter_mm':50.0,'nominal_width_mm':14.0,'bearing_selected':False},
      'method':{'axis':'world Y','shaft_axis_center':'derived from mesh AABB X/Z centre',
        'retainer_probes':'cylindrical bounding envelopes represented by axis-aligned boxes',
        'diameters_mm':list(DIAMETERS),'widths_mm':list(WIDTHS),
        'classification':'conservative AABB overlap only; not mesh intersection, fit, assembly or load validation'},
      'inventory':{'shafts':len(site_rows),'bearing_positions':sum(len(x['bearing_sites']) for x in site_rows),
        'candidate_envelopes':len(sweep),'envelopes_clear_by_aabb':clear,'envelopes_with_possible_aabb_clash':len(sweep)-clear},
      'sites':site_rows,'candidate_sweep':sweep,
      'decision':{'inner_race_retention_selected':False,'shaft_fit_selected':False,'circlip_or_groove_selected':False,
        'locknut_or_thread_selected':False,'clamp_collar_selected':False,'assembly_access_validated':False,
        'recommendation':'Do not add shaft-end retainers to the current envelope by assumption. First define the shaft/gearbox/hub assembly and installation sequence; then assess whether an engineered interference fit or a redesigned accessible retention feature is feasible.'},
      'limitations':['AABB is a conservative broad-phase proxy and may report false-positive clashes.','No standard circlip, groove, thread, locknut, collar or shoulder dimensions are selected.','No shaft material, hardness, surface finish, fit class, tolerances, load, speed, duty cycle or bearing life is defined.','The shaft is a simplified 22 mm diameter, 98 mm long mesh envelope; it is not a released manufacturing drawing.','No FEA, physical inspection, assembly trial or loaded test was performed.','ROB-02 and MOB-01 remain BLOCKED; no manufacturing or loaded-operation release.']}
    OUT.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'inventory':report['inventory'],'source_scene_unchanged':report['source_scene_unchanged'],'output':str(OUT)},indent=2))
if __name__=='__main__': main()
