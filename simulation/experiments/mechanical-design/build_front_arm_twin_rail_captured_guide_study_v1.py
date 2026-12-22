#!/usr/bin/env python3
"""Build an isolated twin-rail captured-guide concept scene. Dimensions in mm."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector

ROOT=Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
CAD=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
REPORT=ROOT/"cad/reports/robot/front_arm_twin_rail_captured_guide_study_v1.json"
RENDER=ROOT/"assets/renders/elantra_se_2025_compact_v2_front_arm_twin_rail_captured_guide_v1"
OUT=CAD/"elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v1.blend"
RENDER.mkdir(parents=True,exist_ok=True); REPORT.parent.mkdir(parents=True,exist_ok=True)

L=264.0
TRACK_Y=(-40.0,40.0)
TRACK_SPAN=80.0
STATIONS=(-231.3161666667,-131.3161666667)
STATION_SPACING=100.0
PAD_LENGTH=50.0
RETRACT={"Base":0.0,"Stage_1":-3.0,"Stage_2":-6.0,"Stage_3":-9.0}
DEPLOY={"Base":0.0,"Stage_1":-98.6323333333,"Stage_2":-197.2646666667,"Stage_3":-295.897}
SECTIONS=[
 {"name":"Base","w":70.0,"h":82.0,"t":5.0,"lever":563.897,"mat":"base"},
 {"name":"Stage_1","w":56.0,"h":68.0,"t":4.5,"lever":437.897,"mat":"s1"},
 {"name":"Stage_2","w":45.0,"h":57.0,"t":4.5,"lever":311.897,"mat":"s2"},
 {"name":"Stage_3","w":34.0,"h":46.0,"t":5.0,"lever":185.897,"mat":"s3"},
]
INTERFACES=[
 {"id":"I1","host":"Base","child":"Stage_1","pad_t":1.5},
 {"id":"I2","host":"Stage_1","child":"Stage_2","pad_t":0.7},
 {"id":"I3","host":"Stage_2","child":"Stage_3","pad_t":0.7},
]
G=9.80665; CORNER_KG=420.0; FACTOR=1.5
F=CORNER_KG*G*FACTOR
FY=355.0; E=210000.0; ALLOW=FY/2.0; RHO=7850.0

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name="TwinRail_CapturedGuide_Study_V1"
scene.unit_settings.system="METRIC"
scene.render.engine="BLENDER_EEVEE"
scene.render.resolution_x=1600; scene.render.resolution_y=1000
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.view_settings.view_transform="AgX"
scene.world=bpy.data.worlds.new("TwinRail_Study_World")
scene.world.color=(0.035,0.045,0.06)
scene.world.use_nodes=True
world_bg=scene.world.node_tree.nodes.get("Background")
world_bg.inputs["Color"].default_value=(0.025,0.035,0.05,1)
world_bg.inputs["Strength"].default_value=0.22

def new_col(name):
 c=bpy.data.collections.new(name); scene.collection.children.link(c); return c
COL={k:new_col(v) for k,v in {
 "ctrl":"00_CONTROLS_AND_DATUMS","rails":"01_TWIN_CLOSED_RHS_RAILS",
 "guides":"02_CAPTURED_OPPOSED_GUIDE_BLOCKS","bridges":"03_CROSSHEADS_AND_MOUNTS",
 "presentation":"90_PRESENTATION"}.items()}

def material(name,color,metal=0.65,rough=0.3):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 bs=m.node_tree.nodes.get("Principled BSDF")
 if bs:
  bs.inputs["Base Color"].default_value=(*color,1)
  bs.inputs["Metallic"].default_value=metal; bs.inputs["Roughness"].default_value=rough
 return m
M={
 "base":material("Steel concept | Base",(0.08,0.15,0.23),0.48),
 "s1":material("Steel concept | Stage 1",(0.16,0.26,0.35),0.48),
 "s2":material("Steel concept | Stage 2",(0.28,0.38,0.47),0.48),
 "s3":material("Steel concept | Stage 3",(0.46,0.53,0.60),0.48),
 "pad":material("Bearing liner | material unassigned",(0.07,0.24,0.18),0.08,0.42),
 "cross":material("Crossheads | steel concept",(0.70,0.27,0.07),0.5),
 "mount":material("Root mount | steel concept",(0.30,0.34,0.39),0.5),
 "ground":material("Presentation ground",(0.055,0.065,0.08),0.0,0.8),
}
def mm(x): return x/1000.0
def add_box(name,parent,center,size,mat,col,props=None):
 c=[mm(v) for v in center]; s=[mm(v)/2 for v in size]
 signs=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
 verts=[(c[0]+a*s[0],c[1]+b*s[1],c[2]+d*s[2]) for a,b,d in signs]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 mesh=bpy.data.meshes.new(name+"_Mesh"); mesh.from_pydata(verts,[],faces); mesh.materials.append(mat); mesh.update()
 obj=bpy.data.objects.new(name,mesh); col.objects.link(obj)
 if parent: obj.parent=parent; obj.location=(0,0,0)
 if props:
  for k,v in props.items(): obj[k]=v
 return obj
def add_rhs(name,parent,y,w,h,t,length,mat):
 if w<=2*t or h<=2*t: raise ValueError(name+" bad section")
 outer=[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
 inner=[(-w/2+t,-h/2+t),(w/2-t,-h/2+t),(w/2-t,h/2-t),(-w/2+t,h/2-t)]
 verts=[]
 for x,ring in [(-length,outer),(0,outer),(-length,inner),(0,inner)]:
  for yy,zz in ring: verts.append((mm(x),mm(y+yy),mm(zz)))
 faces=[]
 for i in range(4):
  j=(i+1)%4
  faces.extend([(i,j,4+j,4+i),(8+i,12+i,12+j,8+j),(i,8+i,8+j,j),(4+j,12+j,12+i,4+i)])
 mesh=bpy.data.meshes.new(name+"_Mesh"); mesh.from_pydata(verts,[],faces); mesh.materials.append(mat)
 mesh.update()
 obj=bpy.data.objects.new(name,mesh); COL["rails"].objects.link(obj); obj.parent=parent; obj.location=(0,0,0)
 obj["section_type"]="closed_RHS"; obj["axis"]="X"; obj["width_Y_mm"]=w; obj["height_Z_mm"]=h; obj["wall_mm"]=t; obj["length_mm"]=length; obj["rail_track_center_Y_mm"]=y
 return obj
controls={}
for name in RETRACT:
 c=bpy.data.objects.new("TwinRail_Control_"+name,None); COL["ctrl"].objects.link(c)
 c.empty_display_type="CUBE"; c.empty_display_size=0.01; c.location=(mm(RETRACT[name]),0,0)
 c["stage"]=name; controls[name]=c
rails={}
for s in SECTIONS:
 rails[s["name"]]=[]
 for side,y in [("Left",TRACK_Y[0]),("Right",TRACK_Y[1])]:
  rails[s["name"]].append(add_rhs("TwinRail_"+s["name"]+"_"+side,controls[s["name"]],y,s["w"],s["h"],s["t"],L,M[s["mat"]]))

# Liner pads on both rails at two stations. Opposed top/bottom pads capture vertical motion;
# opposing side pads constrain lateral translation. Material remains explicitly unassigned.
guide_specs=[]
for it in INTERFACES:
 host=next(s for s in SECTIONS if s["name"]==it["host"])
 child=next(s for s in SECTIONS if s["name"]==it["child"])
 t=it["pad_t"]; inner_w=host["w"]-2*host["t"]; inner_h=host["h"]-2*host["t"]
 gy=(inner_w-child["w"])/2; gz=(inner_h-child["h"])/2
 cy=gy-t; cz=gz-t
 if cy<=0 or cz<=0: raise RuntimeError(it["id"]+" no positive sliding clearance")
 bearing_width=child["w"]-4.0
 for track,y in [("Left",TRACK_Y[0]),("Right",TRACK_Y[1])]:
  for station,x in enumerate(STATIONS,1):
   top=inner_h/2-t/2; bottom=-inner_h/2+t/2
   for face,z in [("Upper",top),("Lower",bottom)]:
    add_box("Guide_"+it["id"]+"_"+track+"_S"+str(station)+"_"+face,controls[it["host"]],
      (x,y,z),(PAD_LENGTH,bearing_width,t),M["pad"],COL["guides"],
      {"interface":it["id"],"station":station,"face":face,"contact_role":"vertical_capture",
       "liner_thickness_mm":t,"contact_length_mm":PAD_LENGTH,"contact_width_mm":bearing_width})
   side_y=inner_w/2-t/2
   for face,sign in [("OuterSide",1),("InnerSide",-1)]:
    add_box("Guide_"+it["id"]+"_"+track+"_S"+str(station)+"_"+face,controls[it["host"]],
      (x,y+sign*side_y,0),(PAD_LENGTH,t,child["h"]-4),(M["pad"]),COL["guides"],
      {"interface":it["id"],"station":station,"face":face,"contact_role":"lateral_constraint",
       "liner_thickness_mm":t})
 guide_specs.append({
  "interface":it["id"],"host":it["host"],"child":it["child"],"liner_t_mm":t,
  "host_inner_width_mm":inner_w,"child_width_mm":child["w"],
  "host_inner_height_mm":inner_h,"child_height_mm":child["h"],
  "nominal_running_clearance_each_Y_face_mm":cy,"nominal_running_clearance_each_Z_face_mm":cz,
  "bearing_face_length_mm":PAD_LENGTH,"bearing_face_width_mm":bearing_width,
  "two_rail_bearing_area_per_station_mm2":2*PAD_LENGTH*bearing_width,
  "station_centres_host_local_X_mm":list(STATIONS),"station_spacing_mm":STATION_SPACING,
  "nominal_full_extension_overlap_mm":L-abs(DEPLOY[it["child"]]-DEPLOY[it["host"]])
 })

# Distal crossheads connect the twin rails at the output end. They do not certify
# the unmodelled proximal drive/tie path or the strength of the joints.
for name in ("Stage_1","Stage_2","Stage_3"):
 add_box("TwinRail_"+name+"_Distal_Crosshead",controls[name],(-266,0,0),(4,160,14),
  M["cross"],COL["bridges"],{"joint":"butt_joint_concept","weld_sizing":"not_designed"})
add_box("TwinRail_Base_Root_Mount_Plate",controls["Base"],(6,0,0),(12,160,14),
 M["mount"],COL["bridges"],{"joint":"butt_joint_concept","mounting_pattern":"not_designed"})

# Keyframed states preserve the 563.897 mm nominal output reach.
scene.frame_start=1; scene.frame_end=70
for n,c in controls.items():
 c.location.x=mm(RETRACT[n]); c.keyframe_insert(data_path="location",frame=1)
 c.location.x=mm(DEPLOY[n]); c.keyframe_insert(data_path="location",frame=70)
scene.frame_set(70); bpy.context.view_layer.update()

def rhs_props(w,h,t):
 area=w*h-(w-2*t)*(h-2*t)
 I=(w*h**3-(w-2*t)*(h-2*t)**3)/12
 W=I/(h/2)
 return area,I,W
section_results=[]; total_mass=0
for s in SECTIONS:
 area,I,W=rhs_props(s["w"],s["h"],s["t"])
 sigma=F*s["lever"]/W
 delta=F*s["lever"]**3/(3*E*I)
 mass=area*L*1e-9*RHO*2
 total_mass+=mass
 section_results.append({
  "section":s["name"],"width_mm":s["w"],"height_mm":s["h"],"wall_mm":s["t"],
  "area_mm2_per_rail":area,"I_y_mm4_per_rail":I,"W_y_mm3_per_rail":W,
  "lever_mm":s["lever"],"isolated_one_rail_full_shoe_stress_MPa":sigma,
  "isolated_beam_deflection_mm":delta,"L_over_250_limit_mm":s["lever"]/250,
  "isolated_beam_utilization_vs_S355_FOS2":sigma/ALLOW,
  "two_rail_pair_mass_kg":mass
 })
guide_results=[]
for it in guide_specs:
 s=next(s for s in SECTIONS if s["name"]==it["host"])
 child=next(s for s in SECTIONS if s["name"]==it["child"])
 reaction=F*s["lever"]/STATION_SPACING
 area=it["two_rail_bearing_area_per_station_mm2"]
 guide_results.append({
  "interface":it["interface"],"total_station_reaction_N_one_shoe_case":reaction,
  "pressure_MPa_two_rail_equal_share":reaction/area,
  "pressure_MPa_single_rail_carries_reaction":reaction/(area/2),
  "bearing_area_two_rails_mm2":area
 })

# Basic geometry checks independent of collision engine: containment and overlap.
assert abs(DEPLOY["Stage_3"]-DEPLOY["Base"]+295.897)<1e-6
assert abs((L-abs(DEPLOY["Stage_1"]-DEPLOY["Base"]))-165.3676666667)<0.01
assert all(x["nominal_running_clearance_each_Y_face_mm"]>0 and x["nominal_running_clearance_each_Z_face_mm"]>0 for x in guide_specs)
assert all(x["station_spacing_mm"]+PAD_LENGTH <= x["nominal_full_extension_overlap_mm"]+1e-6 for x in guide_specs)

# Camera, lighting and ground.
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()
cd=bpy.data.cameras.new("StudyCamera"); cam=bpy.data.objects.new("StudyCamera",cd); COL["presentation"].objects.link(cam)
cam.location=(-0.62,-0.58,0.52); aim(cam,(-0.29,0,0)); cd.type="ORTHO"; cd.ortho_scale=0.78; scene.camera=cam
for name,loc,power,size in [
 ("Key",(-0.35,-0.35,0.55),260,0.50),("Fill",(0.25,0.40,0.30),150,0.42),("Rim",(-0.62,0.12,0.20),120,0.38)]:
 ld=bpy.data.lights.new(name,"AREA"); lo=bpy.data.objects.new(name,ld); COL["presentation"].objects.link(lo)
 lo.location=loc; ld.energy=power; ld.shape="DISK"; ld.size=size; aim(lo,(-0.29,0,0))
# No ground plane: keep the telescopic guide structure fully visible against the dark world.

scene["study"]="Twin closed RHS rails with captured opposed guide liners"
scene["study_version"]="V1"; scene["production_V5_scene_modified"]=False
scene["nominal_reach_mm"]=563.897; scene["track_spacing_mm"]=TRACK_SPAN
scene["rail_pair_outer_width_mm"]=TRACK_SPAN+SECTIONS[0]["w"]
scene["maximum_section_height_mm"]=SECTIONS[0]["h"]
scene["section_length_mm"]=L; scene["guide_station_spacing_mm"]=STATION_SPACING
scene["guide_pad_length_mm"]=PAD_LENGTH
scene["material_status"]="S355 only used as comparison benchmark; not assigned as fabrication material"
scene["qualification"]="concept geometry and isolated-member analytical screen only"

scene.frame_set(70); bpy.context.view_layer.update()
scene.render.filepath=str(RENDER/"deployed.png"); bpy.ops.render.render(write_still=True)
scene.frame_set(1); bpy.context.view_layer.update()
scene.render.filepath=str(RENDER/"stowed.png"); bpy.ops.render.render(write_still=True)
scene.frame_set(70); bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT))

report={
 "schema_version":"1.0","study":"front_arm_twin_rail_captured_guide_study_v1",
 "scene":str(OUT),"status":"generated_preliminary_geometry",
 "geometry":{
  "two_rails_per_stage":True,"track_centres_Y_mm":list(TRACK_Y),"track_spacing_mm":TRACK_SPAN,
  "outer_pair_width_mm":TRACK_SPAN+SECTIONS[0]["w"],"max_height_mm":SECTIONS[0]["h"],
  "section_length_mm":L,"retracted_offsets_mm":RETRACT,"deployed_offsets_mm":DEPLOY,
  "nominal_tip_reach_mm":563.897,"station_centres_mm":list(STATIONS),
  "station_spacing_mm":STATION_SPACING,"pad_length_mm":PAD_LENGTH,
  "full_extension_overlap_mm":165.3676666667,
  "required_overlap_mm":STATION_SPACING+PAD_LENGTH,"overlap_reserve_mm":15.3676666667,
  "stage_motion_per_section_mm":98.6323333333,
  "estimated_retracted_envelope_mm":{"X":277.0,"Y":160.0,"Z":82.0},
  "envelope_is_exact_mesh_bounds":False
 },
 "load_basis":{
  "wheel_corner_mass_kg":CORNER_KG,"measured":False,"multiplier":FACTOR,
  "one_shoe_full_corner_load_N":F,"equal_share_per_shoe_N":F/2,
  "comparison_material":"S355, E=210 GPa, Fy=355 MPa, FOS=2 (benchmark only)",
  "comparison_allowable_MPa":ALLOW
 },
 "sections":section_results,"guide_interfaces":guide_specs,"guide_reaction_screen":guide_results,
 "mass":{"four_stage_pair_profiles_kg_per_arm":total_mass,"eight_arms_profiles_only_kg":total_mass*8},
 "unresolved":[
  "Distal crossheads and base root plate are conceptual butt joints; weld design and fatigue not analysed.",
  "No proximal crosshead/drive yoke is defined for the moving twin-rail pairs; pair synchronization and torsional load path remain unresolved.",
  "Guide liner material and allowable pressure, creep, wear, temperature, lubrication and contamination limits are unassigned.",
  "The 0.3-0.5 mm running clearances are nominal and do not include coating, manufacturing, thermal and alignment tolerance stacks.",
  "No cumulative multi-stage deflection, torsion, shear, local buckling, global stability, joint flexibility or actuator force analysis.",
  "No full collision sweep against vehicle, chassis, suspension, terminal, wires or neighbouring robots.",
  "No FEA, physical load test, vehicle axle/corner load measurements, or safety certification."
 ],
 "decisions":[
  "Scene is a separate concept file; production V5 blend was not opened or modified.",
  "Two rails per stage, closed RHS sections, opposed upper/lower bearing pads and lateral guide pads were modelled.",
  "The 264 mm member length and 98.632 mm stage increments preserve 563.897 mm nominal tip reach with 165.368 mm interface overlap.",
  "Geometry-only containment checks passed; Blender renders and native blend save must be verified after script execution.",
  "Do not fabricate or use for lifting until the missing crosshead/drive path, cumulative structural response, material allowables, tolerance stack, vehicle fit and physical qualification are complete."
 ]
}
REPORT.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("SCENE",OUT); print("REPORT",REPORT); print("RENDER_DIR",RENDER)
print("PROFILE_MASS_PER_ARM_KG",round(total_mass,3))
for s in section_results:
 print("SECTION",s["section"],"stress_MPa",round(s["isolated_one_rail_full_shoe_stress_MPa"],2),
       "deflection_mm",round(s["isolated_beam_deflection_mm"],3))
for g in guide_results:
 print("GUIDE",g["interface"],"pressure_two_rail_MPa",round(g["pressure_MPa_two_rail_equal_share"],2),
       "pressure_single_rail_MPa",round(g["pressure_MPa_single_rail_carries_reaction"],2))
