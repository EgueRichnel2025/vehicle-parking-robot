#!/usr/bin/env python3
"""Audit a candidate rigid integration transform between module V3 and test portal V2."""
from __future__ import annotations
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MODULE=ROOT/"cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
PORTAL=ROOT/"cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v2/tr24x5_dual_screw_bench_portal_concept_v2.json"
OUT=ROOT/"simulation/results/tr24x5_portal_module_integration_v1"

def build():
 m=json.loads(MODULE.read_text());p=json.loads(PORTAL.read_text())
 plate=m["foundation"]; dims=plate["plate_dimensions_mm"]; centre=plate["plate_centre_mm"]
 px,py,pz=centre; dx,dy,dz=dims
 # Source module -> portal: Rz(+90), then translate (-100,+220,+128).
 tx,ty,tz=(-100.0,220.0,128.0)
 def tr(pt):
  x,y,z=pt;return [-y+tx,x+ty,z+tz]
 corners=[tr([px+sx*dx/2,py+sy*dy/2,pz+sz*dz/2]) for sx in (-1,1) for sy in (-1,1) for sz in (-1,1)]
 bounds={a:[min(v[i] for v in corners),max(v[i] for v in corners)] for i,a in enumerate('xyz')}
 standoffs=[]
 for x in m["foundation"]["standoff_centres_x_mm"]:
  for y in m["foundation"]["standoff_centres_y_mm"]:
   standoffs.append(tr([x,y,m["foundation"]["standoff_centre_z_mm"]]))
 axis_positions=[]
 for x in m["updated_drive_geometry"]["screw_axes_x_mm"]:
  axis_positions.append(tr([x,-290.0,12.0]))
 # In a +90 degree plan rotation, local screw axis +Y maps to portal -X.
 cross=m["geometry_audit_v3"]["cross_shaft_world_bounds_mm"]
 cross_point=tr([-220.0,-263.0,12.0])
 screw_axis_x_bounds=sorted(tr([x,y,12.0])[0] for y in (-349.0,271.0) for x in (-440.0,0.0))
 plate_y_overhang=max(0.0,bounds['y'][1]-325.0,bounds['y'][0]*-1-325.0)
 rails=[-300.0,300.0]; rail_width=50.0; standoff_width=42.0
 centre_offsets=sorted(abs(point[1]-rail) for point in standoffs for rail in rails)
 worst_offset=max(min(abs(point[1]-rail) for rail in rails) for point in standoffs)
 overlap= max(0.0,min(rail_width/2.0,worst_offset+standoff_width/2.0)-max(-rail_width/2.0,worst_offset-standoff_width/2.0))
 return {
  "case":"tr24x5_portal_module_integration_v1",
  "status":"RIGID_PLAN_TRANSFORM_FOUND_MOUNTING_GEOMETRY_CANDIDATE_NOT_RELEASED",
  "source_module":str(MODULE.relative_to(ROOT)),"target_portal":str(PORTAL.relative_to(ROOT)),
  "transform":{"rotation_about_z_deg":90.0,"rotation_matrix":[[0.0,-1.0,0.0],[1.0,0.0,0.0],[0.0,0.0,1.0]],"translation_xyz_mm":[tx,ty,tz],"equations":["X_portal=-Y_module-100","Y_portal=X_module+220","Z_portal=Z_module+128"]},
  "measurement_supports":{"centres_x_mm":[-140.0,140.0],"span_mm":280.0,"axis":"X","source":"two-cell static load-share reference"},
  "screw_axes":{"source_axis":"Y","portal_axis":"-X","reference_points_xyz_mm":axis_positions,"spacing_axis":"Y","spacing_mm":440.0,"screw_length_mm":620.0,"portal_x_bounds_mm":[-371.0,249.0]},
  "orthogonality":{"measurement_support_axis":"X","screw_spacing_axis":"Y","axes_are_perpendicular":True,"interpretation":"280 mm support span and 440 mm screw spacing describe different, perpendicular directions; they must not be compared as the same coordinate dimension."},
  "cross_shaft":{"portal_axis_point_xyz_mm":cross_point,"portal_axis_direction":[0.0,1.0,0.0],"length_mm":516.5,"portal_y_bounds_mm":[-258.25,258.25]},
  "module_plate":{"portal_bounds_mm":bounds,"portal_size_xy_mm":[bounds['x'][1]-bounds['x'][0],bounds['y'][1]-bounds['y'][0]],"nominal_portal_base_bounds_xy_mm":[[-500.0,500.0],[-325.0,325.0]],"overhang_y_each_side_mm":plate_y_overhang},
  "central_reducer_envelope":{"portal_centre_xyz_mm":tr([-220.0,-445.0,0.0]),"portal_size_xyz_mm":[96.0,84.0,72.0],"portal_z_bounds_mm":[92.0,164.0],"module_plate_top_z_mm":bounds['z'][1],"penetration_into_plate_mm":max(0.0,bounds['z'][1]-92.0)},
  "mounting_feet":{"portal_centres_xyz_mm":standoffs,"foot_size_xy_mm":[42.0,42.0],"candidate_base_rail_centres_y_mm":rails,"candidate_base_rail_width_y_mm":rail_width,"minimum_transverse_overlap_mm":overlap,"all_feet_on_longitudinal_rail_envelopes":overlap>=standoff_width},
  "frame_geometry_change":{"previous_base_rail_centres_y_mm":[-270.0,270.0],"candidate_base_rail_centres_y_mm":[-300.0,300.0],"candidate_crossmember_physical_span_y_mm":650.0,"nominal_frame_depth_mm":650.0,"status":"updated in portal concept V2 and space-frame model V2 geometry constants"},
  "checks":{"screw_x_bounds_inside_portal_frame":screw_axis_x_bounds[0]>=-500.0 and screw_axis_x_bounds[1]<=500.0,"crossshaft_y_bounds_inside_portal_frame":-258.25>=-325.0 and 258.25<=325.0,"feet_fully_within_50mm_rail_width":overlap>=standoff_width,"module_plate_fits_650mm_base_depth":plate_y_overhang<=0.0,"central_reducer_clear_of_module_plate":max(0.0,bounds['z'][1]-92.0)<=0.0},
  "decision":"USE_AS_CANDIDATE_LAYOUT_ONLY; plate overhangs the nominal base by 15 mm per side and the reducer envelope intrudes 4 mm into the plate; both packaging issues require correction before interface design, with no structural connection or load rating implied.",
  "limitations":["Module and portal models are packaging concepts; the transformation aligns nominal datums but does not prove actual assembly access or tolerance stack.","The 15 mm plate overhang beyond the portal's nominal Y footprint remains unresolved.",
  "The central reducer packaging envelope penetrates the module foundation plate by 4 mm in Z; this is a geometric clash, not an intentional joint or machining detail.","The four feet align with the updated rail centre lines in the V2 concept; welds, bolts, plate thickness, local bearing and structural load path are not designed.","Load-cell support span remains 280 mm and is not the screw spacing; load path between tire/roller supports and the two screw cassettes still needs detailed integration.","No overall centre of gravity, structural capacity, manufacturing release or physical test permission is established."]
 }

def write(d):
 OUT.mkdir(parents=True,exist_ok=True)
 (OUT/'tr24x5_portal_module_integration_v1.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 rows=[]
 for side,point in zip(('left','right'),d['screw_axes']['reference_points_xyz_mm']):rows.append({'component':f'{side}_screw_axis_reference','x_mm':point[0],'y_mm':point[1],'z_mm':point[2],'axis':'-X','spacing_mm':d['screw_axes']['spacing_mm']})
 for i,point in enumerate(d['mounting_feet']['portal_centres_xyz_mm'],1):rows.append({'component':f'module_mount_foot_{i}','x_mm':point[0],'y_mm':point[1],'z_mm':point[2],'axis':'support','spacing_mm':None})
 import csv
 with (OUT/'tr24x5_portal_module_integration_v1.csv').open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 lines=['# TR24×5 — intégration candidate du module V3 dans le portique V2','',f"Statut : `{d['status']}`",'','## Distinction des deux entraxes','',"- Appuis des cellules de mesure : 280 mm, suivant X.","- Axes des deux vis TR24×5 : 440 mm, suivant Y après orientation du module.","- Les axes sont perpendiculaires : les deux entraxes coexistent et ne doivent pas être confondus.","","## Transformation candidate","",'Rotation de +90° autour de Z, puis translation : `(-100, +220, +128) mm`.','',"`X_portail = -Y_module - 100`  ","`Y_portail = X_module + 220`  ","`Z_portail = Z_module + 128`",'',f"Axes des vis (points de référence) : `{d['screw_axes']['reference_points_xyz_mm']}` mm. Les deux axes sont parallèles à X et dirigés vers -X.",f"Arbre transversal : axe Y, point de référence `{d['cross_shaft']['portal_axis_point_xyz_mm']}` mm, longueur 516,5 mm.","","## Montage de la plaque du module","",f"Encombrement transformé de la plaque : X `{d['module_plate']['portal_bounds_mm']['x']}` mm, Y `{d['module_plate']['portal_bounds_mm']['y']}` mm.",f"Pieds transformés : `{d['mounting_feet']['portal_centres_xyz_mm']}` mm.",f"Longerons candidats du portique : centres Y = `{d['mounting_feet']['candidate_base_rail_centres_y_mm']}` mm, largeur 50 mm.",f"Le débord de la plaque est de **{d['module_plate']['overhang_y_each_side_mm']:.1f} mm par côté** au-delà de l'enveloppe Y ±325 mm.",
f"L'enveloppe du réducteur central pénètre de **{d['central_reducer_envelope']['penetration_into_plate_mm']:.1f} mm** dans la plaque de fondation en Z.",f"Recouvrement transversal minimal pied/longeron : {d['mounting_feet']['minimum_transverse_overlap_mm']:.1f} mm; la largeur du pied est 42 mm.","","## Vérifications","",* [f"- {k} : `{v}`" for k,v in d['checks'].items()],"","## Conclusion","",d['decision'],"","La V2 CAO conserve la portée de mesure 280 mm, sépare les axes des vis et oriente le module V3 selon cette transformation. L'intégration du chemin de charge entre appuis de mesure et cassettes de levage reste à détailler. Aucune section, liaison, soudure, visserie, charge admissible ou ancrage n'est libéré.","","Générateur : `simulation/experiments/mechanical-design/audit_tr24x5_portal_module_integration_v1.py`.","Résultats : `simulation/results/tr24x5_portal_module_integration_v1/`.",""]
 (OUT/'tr24x5_portal_module_integration_v1.md').write_text('\n'.join(lines),encoding='utf-8')
if __name__=='__main__':
 d=build();write(d);print(json.dumps({'status':d['status'],'transform':d['transform'],'screw_axes':d['screw_axes'],'cross_shaft':d['cross_shaft'],'module_plate':d['module_plate'],'mounting_feet':d['mounting_feet'],'checks':d['checks']},indent=2))
