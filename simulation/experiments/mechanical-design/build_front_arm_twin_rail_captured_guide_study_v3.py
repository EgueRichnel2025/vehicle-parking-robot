#!/usr/bin/env python3
"""Build an isolated twin-rail captured-guide concept scene. Dimensions in mm."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector

ROOT=Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
CAD=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
REPORT=ROOT/"cad/reports/robot/front_arm_twin_rail_captured_guide_study_v3.json"
RENDER=ROOT/"assets/renders/elantra_se_2025_compact_v2_front_arm_twin_rail_captured_guide_v3"
OUT=CAD/"elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v3.blend"
RENDER.mkdir(parents=True,exist_ok=True); REPORT.parent.mkdir(parents=True,exist_ok=True)

L=264.0
TRACK_Y=(-40.0,40.0)
TRACK_SPAN=80.0
STATIONS=(-231.3161666667,-131.3161666667)
STATION_SPACING=100.0
PAD_LENGTH=50.0
BACKER_T=0.30
CASSETTE_END_EXTENSION=6.0
CASSETTE_FASTENER_X=28.0
CASSETTE_KEEPER_RECESS=0.15
FASTENER_M_NOMINAL=3.0
RETRACT={"Base":0.0,"Stage_1":-3.0,"Stage_2":-6.0,"Stage_3":-9.0}
DEPLOY={"Base":0.0,"Stage_1":-91.6323333333,"Stage_2":-183.2646666667,"Stage_3":-274.897}
SECTIONS=[
 {"name":"Base","w":71.8,"h":83.8,"t":4.5,"lever":563.897,"mat":"base"},
 {"name":"Stage_1","w":57.2,"h":69.2,"t":4.0,"lever":437.897,"mat":"s1"},
 {"name":"Stage_2","w":45.6,"h":57.6,"t":4.5,"lever":311.897,"mat":"s2"},
 {"name":"Stage_3","w":34.0,"h":46.0,"t":4.5,"lever":185.897,"mat":"s3"},
]
INTERFACES=[
 {"id":"I1","host":"Base","child":"Stage_1","pad_t":2.0},
 {"id":"I2","host":"Stage_1","child":"Stage_2","pad_t":1.2},
 {"id":"I3","host":"Stage_2","child":"Stage_3","pad_t":0.7},
]
G=9.80665; CORNER_KG=420.0; FACTOR=1.5
F=CORNER_KG*G*FACTOR
FY=355.0; E=210000.0; ALLOW=FY/2.0; RHO=7850.0

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.name="TwinRail_CapturedGuide_Study_V3"
scene.unit_settings.system="METRIC"
scene.render.engine="BLENDER_EEVEE"
scene.render.resolution_x=1600; scene.render.resolution_y=1000
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.view_settings.view_transform="AgX"
scene.view_settings.exposure=-0.45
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
 "retention":"04_RETENTION_GUIDES_AND_LUGS","cassette":"05_REPLACEABLE_GUIDE_PAD_CASSETTES","presentation":"90_PRESENTATION"}.items()}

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
  "pad":material("Bearing liner | iglide G candidate | NOT APPROVED",(0.07,0.24,0.18),0.08,0.42),
 "cassette":material("Cassette backing | stainless spring sheet concept",(0.46,0.52,0.60),0.72,0.25),
 "keeper":material("Cassette keeper | stainless concept",(0.63,0.66,0.70),0.72,0.25),
 "fastener":material("M3 countersunk fastener | concept",(0.18,0.20,0.22),0.85,0.2),
 "nut":material("External welded nut/doubler | concept",(0.34,0.37,0.41),0.75,0.26),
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

def add_rhs_y(name,parent,x,z,width_x,height_z,t,length_y,mat,col,props=None):
 # Hollow RHS crosshead, axis Y; its positive-X face is placed against distal rail end faces.
 if width_x<=2*t or height_z<=2*t: raise ValueError(name+" invalid section")
 outer=[(-width_x/2,-height_z/2),(width_x/2,-height_z/2),
        (width_x/2,height_z/2),(-width_x/2,height_z/2)]
 inner=[(-width_x/2+t,-height_z/2+t),(width_x/2-t,-height_z/2+t),
        (width_x/2-t,height_z/2-t),(-width_x/2+t,height_z/2-t)]
 verts=[]
 for yy,ring in [(-length_y/2,outer),(length_y/2,outer),
                 (-length_y/2,inner),(length_y/2,inner)]:
  for xx,zz in ring: verts.append((mm(x+xx),mm(yy),mm(z+zz)))
 faces=[]
 for i in range(4):
  j=(i+1)%4
  faces.extend([(i,j,4+j,4+i),(8+i,12+i,12+j,8+j),
                (i,8+i,8+j,j),(4+j,12+j,12+i,4+i)])
 mesh=bpy.data.meshes.new(name+"_Mesh"); mesh.from_pydata(verts,[],faces); mesh.materials.append(mat); mesh.update()
 obj=bpy.data.objects.new(name,mesh); col.objects.link(obj); obj.parent=parent; obj.location=(0,0,0)
 obj["section_type"]="closed_RHS"; obj["axis"]="Y"; obj["width_X_mm"]=width_x
 obj["height_Z_mm"]=height_z; obj["wall_mm"]=t; obj["length_Y_mm"]=length_y
 if props:
  for k,v in props.items(): obj[k]=v
 return obj

def add_ring_y(name,parent,x,y,z,outer_d,inner_d,thickness,mat,col,props=None):
 # Annular boss plate, axis Y. Inner diameter is a configurable visual placeholder only.
 n=48; verts=[]
 for radius,yy in [(outer_d/2,y-thickness/2),(outer_d/2,y+thickness/2),
                   (inner_d/2,y-thickness/2),(inner_d/2,y+thickness/2)]:
  for i in range(n):
   a=2*math.pi*i/n
   verts.append((mm(x+radius*math.cos(a)),mm(yy),mm(z+radius*math.sin(a))))
 faces=[]
 for i in range(n):
  j=(i+1)%n
  faces.extend([(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),
                (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)])
 mesh=bpy.data.meshes.new(name+"_Mesh"); mesh.from_pydata(verts,[],faces); mesh.materials.append(mat); mesh.update()
 obj=bpy.data.objects.new(name,mesh); col.objects.link(obj); obj.parent=parent; obj.location=(0,0,0)
 if props:
  for k,v in props.items(): obj[k]=v
 return obj
def add_axis_cylinder(name,parent,center,radius,depth,axis,mat,col,props=None,vertices=24):
 # Axis-aligned cylinder in the local parent coordinate system; dimensions in mm.
 x,y,z=center
 verts=[]
 for axial in (-depth/2,depth/2):
  for i in range(vertices):
   a=2*math.pi*i/vertices
   c=math.cos(a)*radius; sn=math.sin(a)*radius
   if axis=="X": verts.append((mm(x+axial),mm(y+c),mm(z+sn)))
   elif axis=="Y": verts.append((mm(x+c),mm(y+axial),mm(z+sn)))
   else: verts.append((mm(x+c),mm(y+sn),mm(z+axial)))
 faces=[]
 for i in range(vertices):
  j=(i+1)%vertices
  faces.extend([(i,j,vertices+j,vertices+i)])
 faces.extend([tuple(range(vertices-1,-1,-1)),tuple(range(vertices,2*vertices))])
 mesh=bpy.data.meshes.new(name+"_Mesh"); mesh.from_pydata(verts,[],faces); mesh.materials.append(mat); mesh.update()
 obj=bpy.data.objects.new(name,mesh); col.objects.link(obj); obj.parent=parent; obj.location=(0,0,0)
 if props:
  for k,v in props.items(): obj[k]=v
 return obj

def add_axis_hex(name,parent,center,across_flats,depth,axis,mat,col,props=None):
 # Hexagonal welded-nut boss, axis aligned; bore is a visual datum, not threaded geometry.
 radius=across_flats/math.sqrt(3.0)
 return add_axis_cylinder(name,parent,center,radius,depth,axis,mat,col,props,vertices=6)

controls={}
for name in RETRACT:
 c=bpy.data.objects.new("TwinRail_Control_"+name,None); COL["ctrl"].objects.link(c)
 c.empty_display_type="CUBE"; c.empty_display_size=0.01; c.location=(mm(RETRACT[name]),0,0)
 c["stage"]=name; controls[name]=c
rails={}
for s in SECTIONS:
 rails[s["name"]]=[]
 for side,y in [("Left",TRACK_Y[0]),("Right",TRACK_Y[1])]:
  rail=add_rhs("TwinRail_"+s["name"]+"_"+side,controls[s["name"]],y,s["w"],s["h"],s["t"],L,M[s["mat"]])
  rail["counterface_material_candidate"]="steel grade and heat treatment to be qualified"
  rail["counterface_surface_finish_target_Ra_um"]=0.8
  rail["counterface_hardness_HRC"]="to be specified by igus review / wear test"
  rail["counterface_thickness_added_mm"]=0.0
  rail["counterface_note"]="finish the parent RHS face; do not add a separate strip within the current clearance stack"
  rails[s["name"]].append(rail)

# Replaceable four-face guide-pad cassettes on both rails at both guide stations.
# A 0.30 mm backing sheet is placed behind each liner. Host RHS sections are enlarged
# by 0.60 mm on the corresponding outer dimensions to preserve the original running
# clearances and the original iglide G insert thickness.
guide_specs=[]
cassette_specs=[]
for it in INTERFACES:
 host=next(s for s in SECTIONS if s["name"]==it["host"])
 child=next(s for s in SECTIONS if s["name"]==it["child"])
 t=it["pad_t"]
 inner_w=host["w"]-2*host["t"]
 inner_h=host["h"]-2*host["t"]
 gy=(inner_w-child["w"])/2
 gz=(inner_h-child["h"])/2
 cy=gy-BACKER_T-t
 cz=gz-BACKER_T-t
 if cy<=0 or cz<=0:
  raise RuntimeError(it["id"]+" no positive cassette running clearance")
 print("CLEARANCE_DEBUG",it["id"],inner_w,inner_h,child["w"],child["h"],t,gy,gz,cy,cz)
 if abs(cy-(0.5 if it["id"]=="I1" else 0.3))>1e-6 or abs(cz-cy)>1e-6:
  raise RuntimeError(it["id"]+" cassette stack did not preserve its nominal running clearance")
 bearing_width=child["w"]-4.0
 bearing_height=child["h"]-4.0
 for track,y in [("Left",TRACK_Y[0]),("Right",TRACK_Y[1])]:
  for station,x in enumerate(STATIONS,1):
   cassette_id=it["id"]+"_"+track+"_S"+str(station)
   face_defs=[
    {"face":"Upper","axis":"Z","sign":1,"pad_center":(x,y,inner_h/2-BACKER_T-t/2),
     "pad_size":(PAD_LENGTH,bearing_width,t),
     "back_center":(x,y,inner_h/2-BACKER_T/2),
     "back_size":(PAD_LENGTH+2*CASSETTE_END_EXTENSION,bearing_width,BACKER_T),
     "normal_inner":inner_h/2,"normal_outer":host["h"]/2,
     "transverse_center":y,"transverse_dim":"Y","transverse_size":bearing_width,
     "lip_edges":[("A",-1),("B",1)]},
    {"face":"Lower","axis":"Z","sign":-1,"pad_center":(x,y,-inner_h/2+BACKER_T+t/2),
     "pad_size":(PAD_LENGTH,bearing_width,t),
     "back_center":(x,y,-inner_h/2+BACKER_T/2),
     "back_size":(PAD_LENGTH+2*CASSETTE_END_EXTENSION,bearing_width,BACKER_T),
     "normal_inner":-inner_h/2,"normal_outer":-host["h"]/2,
     "transverse_center":y,"transverse_dim":"Y","transverse_size":bearing_width,
     "lip_edges":[("A",-1),("B",1)]},
    {"face":"OuterSide","axis":"Y","sign":1,"pad_center":(x,y+inner_w/2-BACKER_T-t/2,0),
     "pad_size":(PAD_LENGTH,t,bearing_height),
     "back_center":(x,y+inner_w/2-BACKER_T/2,0),
     "back_size":(PAD_LENGTH+2*CASSETTE_END_EXTENSION,BACKER_T,bearing_height),
     "normal_inner":y+inner_w/2,"normal_outer":y+host["w"]/2,
     "transverse_center":0,"transverse_dim":"Z","transverse_size":bearing_height,
     "lip_edges":[("A",-1),("B",1)]},
    {"face":"InnerSide","axis":"Y","sign":-1,"pad_center":(x,y-inner_w/2+BACKER_T+t/2,0),
     "pad_size":(PAD_LENGTH,t,bearing_height),
     "back_center":(x,y-inner_w/2+BACKER_T/2,0),
     "back_size":(PAD_LENGTH+2*CASSETTE_END_EXTENSION,BACKER_T,bearing_height),
     "normal_inner":y-inner_w/2,"normal_outer":y-host["w"]/2,
     "transverse_center":0,"transverse_dim":"Z","transverse_size":bearing_height,
     "lip_edges":[("A",-1),("B",1)]},
   ]
   for fd in face_defs:
    face=fd["face"]; axis=fd["axis"]; sign=fd["sign"]
    pad_name="Guide_"+it["id"]+"_"+track+"_S"+str(station)+"_"+face
    pad=add_box(pad_name,controls[it["host"]],fd["pad_center"],fd["pad_size"],
     M["pad"],COL["guides"],{
      "interface":it["id"],"station":station,"rail_track":track,"face":face,
      "cassette_id":cassette_id,"contact_role":"replaceable_wear_insert",
      "liner_thickness_mm":t,"contact_length_mm":PAD_LENGTH,
      "contact_width_mm":fd["transverse_size"],
      "material_candidate":"igus iglide G (previously G300)",
      "material_status":"preliminary_candidate_not_approved",
      "flat_pad_qualification":"not_confirmed; manufacturer reference data are for bushings",
      "cassette_backer_thickness_mm":BACKER_T,
      "retention":"captured in a four-edge tray with recessed side lips and one removable end keeper",
      "maintenance":"withdraw child stage, release two countersunk fasteners, remove keeper and slide insert out"})
    backer=add_box("Cassette_"+cassette_id+"_"+face+"_BackingSheet",
     controls[it["host"]],fd["back_center"],fd["back_size"],
     M["cassette"],COL["cassette"],{
      "cassette_id":cassette_id,"interface":it["id"],"station":station,
      "rail_track":track,"face":face,"component":"0.30mm_backing_sheet",
      "material_candidate":"stainless spring sheet; grade and weld procedure TBD",
      "thickness_mm":BACKER_T,"joint":"spot/laser weld to host wall concept; weld sizing not checked"})
    # Recessed side lips capture the insert edges but remain 0.15 mm behind its running face.
    lip_depth=max(0.1,t-CASSETTE_KEEPER_RECESS)
    lip_normal_center=fd["pad_center"][2 if axis=="Z" else 1] + sign*CASSETTE_KEEPER_RECESS/2
    for label,edge_sign in fd["lip_edges"]:
     if axis=="Z":
      lip_center=(x,y+edge_sign*(fd["transverse_size"]/2+0.15),lip_normal_center)
      lip_size=(PAD_LENGTH,0.30,lip_depth)
     else:
      lip_center=(x,lip_normal_center,edge_sign*(fd["transverse_size"]/2+0.15))
      lip_size=(PAD_LENGTH,lip_depth,0.30)
     add_box("Cassette_"+cassette_id+"_"+face+"_SideLip_"+label,
      controls[it["host"]],lip_center,lip_size,M["keeper"],COL["cassette"],{
       "cassette_id":cassette_id,"component":"recessed_edge_capture_lip",
       "recess_below_running_face_mm":CASSETTE_KEEPER_RECESS,
       "material":"spring stainless concept; thickness 0.30 mm"})
    # Fixed and removable end keepers. Their contact-facing surface is recessed below the liner.
    for end_label,end_sign in (("FixedEnd",-1),("RemovableEnd",1)):
     if axis=="Z":
      end_center=(x+end_sign*(PAD_LENGTH/2+0.15),y,
                  fd["pad_center"][2]+sign*CASSETTE_KEEPER_RECESS/2)
      end_size=(0.30,fd["transverse_size"],lip_depth)
     else:
      end_center=(x+end_sign*(PAD_LENGTH/2+0.15),fd["pad_center"][1]+sign*CASSETTE_KEEPER_RECESS/2,0)
      end_size=(0.30,lip_depth,fd["transverse_size"])
     add_box("Cassette_"+cassette_id+"_"+face+"_"+end_label+"_Keeper",
      controls[it["host"]],end_center,end_size,M["keeper"],COL["cassette"],{
       "cassette_id":cassette_id,"component":"insert_axial_keeper",
       "keeper_type":"fixed_stop" if end_label=="FixedEnd" else "removable_end_clip",
       "recess_below_running_face_mm":CASSETTE_KEEPER_RECESS,
       "removable_end_clip_fastened_by":"two M2 keeper screws conceptual; detail not strength-checked"})
    # Two M3 countersunk fasteners clamp the backing-sheet ears at X +/-28 mm.
    # Heads are flush to the host inner-wall plane and lie beyond the polymer insert ends.
    for idx,xsign in enumerate((-1,1),1):
     screw_x=x+xsign*CASSETTE_FASTENER_X
     if axis=="Z":
      head_center=(screw_x,y,fd["normal_inner"]-sign*0.10)
      outside_center=(screw_x,y,fd["normal_outer"]+sign*1.0)
      doubler_center=(screw_x,y,fd["normal_outer"]+sign*1.0)
      doubler_size=(10.0,10.0,2.0)
     else:
      head_center=(screw_x,fd["normal_inner"]-sign*0.10,0)
      outside_center=(screw_x,fd["normal_outer"]+sign*1.0,0)
      doubler_center=(screw_x,fd["normal_outer"]+sign*1.0,0)
      doubler_size=(10.0,2.0,10.0)
     add_axis_cylinder("Cassette_"+cassette_id+"_"+face+"_M3_CSK_Head_"+str(idx),
      controls[it["host"]],head_center,2.3,0.20,axis,M["fastener"],COL["cassette"],{
       "cassette_id":cassette_id,"component":"M3_countersunk_fastener_head",
       "nominal_fastener":"M3x8 countersunk, provisional",
       "nominal_head_sink_depth_mm":1.7,"visual_head_thickness_mm":0.2,
       "head_position":"flush/recessed at host inner wall; outside insert bearing length",
       "threading":"through-tapped host wall into external welded nut boss concept",
       "strength_and_pullout":"not checked"})
     add_box("Cassette_"+cassette_id+"_"+face+"_External_Doubler_"+str(idx),
      controls[it["host"]],doubler_center,doubler_size,M["nut"],COL["cassette"],{
       "cassette_id":cassette_id,"component":"external_M3_tapped_wall_doubler",
       "material":"steel doubler plate concept","thickness_mm":2.0,
       "thread":"M3 through tapped host wall and doubler; engagement and pullout not checked",
       "weld":"not sized"})
    cassette_specs.append({
      "cassette_id":cassette_id,"interface":it["id"],"host":it["host"],
      "rail_track":track,"station":station,"face":face,
      "liner_insert_count":1,"backer_sheet_count":1,"edge_lip_count":2,
      "end_keeper_count":2,"fasteners_M3_count":2,"backer_area_mm2":(PAD_LENGTH+2*CASSETTE_END_EXTENSION)*fd["transverse_size"],
      "backer_volume_mm3":(PAD_LENGTH+2*CASSETTE_END_EXTENSION)*fd["transverse_size"]*BACKER_T,
      "liner_thickness_mm":t,"backer_thickness_mm":BACKER_T,
      "nominal_running_clearance_mm":cy if axis=="Y" else cz,
      "carrier_length_mm":PAD_LENGTH+2*CASSETTE_END_EXTENSION,
      "liner_contact_length_mm":PAD_LENGTH,
      "insert_serviceable":True,"fastener_strength_checked":False
    })
   guide_specs.append({
    "interface":it["id"],"host":it["host"],"child":it["child"],"liner_t_mm":t,
    "backer_thickness_mm":BACKER_T,
    "host_inner_width_mm":inner_w,"child_width_mm":child["w"],
    "host_inner_height_mm":inner_h,"child_height_mm":child["h"],
    "nominal_running_clearance_each_Y_face_mm":cy,
    "nominal_running_clearance_each_Z_face_mm":cz,
    "bearing_face_length_mm":PAD_LENGTH,"bearing_face_width_mm":bearing_width,
    "two_rail_bearing_area_per_station_mm2":2*PAD_LENGTH*bearing_width,
    "station_centres_host_local_X_mm":list(STATIONS),"station_spacing_mm":STATION_SPACING,
    "nominal_full_extension_overlap_mm":L-abs(DEPLOY[it["child"]]-DEPLOY[it["host"]]),
    "cassettes_per_interface":4,"pad_inserts_per_interface":16,
    "fasteners_M3_per_interface":32
   })

# Distal crossheads: closed RHS 25x24x3, 150 mm overall width.
# Each crosshead sits immediately outside the two distal rail end faces; its joints remain conceptual.
CROSSHEAD_X=-276.5
for name in ("Stage_1","Stage_2","Stage_3"):
 add_rhs_y("TwinRail_"+name+"_Distal_RHS_Crosshead",controls[name],CROSSHEAD_X,0,
  25.0,24.0,3.0,150.0,M["cross"],COL["bridges"],
  {"joint":"distal_end_face_weld_concept","joint_strength":"not_checked",
   "analytical_80mm_span_candidate_not_directly_equivalent":True})
# Proximal and intermediate tie webs bridge the 10 mm inner gap between rail pairs.
# 1 mm overlap into each inner sidewall is an intentional conceptual weld land.
for name in ("Base","Stage_1","Stage_2","Stage_3"):
 for idx,x in enumerate((-180.0,-24.0),1):
  add_box("TwinRail_"+name+"_Pair_TieWeb_"+str(idx),controls[name],(x,0,0),
   (26.0,12.0,20.0),M["cross"],COL["bridges"],
   {"joint":"inner_sidewall_weld_concept","nominal_overlap_into_each_rail_mm":1.0,
    "weld_sizing":"not_designed","role":"pair_synchronisation_and_torsional_path_concept"})
add_box("TwinRail_Base_Root_Mount_Plate",controls["Base"],(6,0,0),(12,160,14),
 M["mount"],COL["bridges"],{"joint":"butt_joint_concept","mounting_pattern":"not_designed"})

# Adjustable retention envelope. A moving annular lug travels in a host-side slot cage.
# The nominal bore is ONLY a graphic placeholder; no pin or locking receiver is designed.
RETENTION_OUTER_D_MM=20.0
RETENTION_BORE_PLACEHOLDER_MM=10.0
RETENTION_LUG_THICKNESS_MM=8.0
RETENTION_SLOT_CLEARANCE_MM=0.5
RETENTION_LUG_LOCAL_X=-48.0
RETENTION_TRACK_Y_WIDTH=12.0
RETENTION_TRACK_Z_RAIL_T=2.0
for it in INTERFACES:
 host=it["host"]; child=it["child"]
 rel_stowed=RETRACT[child]-RETRACT[host]
 rel_deployed=DEPLOY[child]-DEPLOY[host]
 lug_stowed=RETENTION_LUG_LOCAL_X+rel_stowed
 lug_deployed=RETENTION_LUG_LOCAL_X+rel_deployed
 r=RETENTION_OUTER_D_MM/2
 x0=min(lug_stowed,lug_deployed)-r-2.0
 x1=max(lug_stowed,lug_deployed)+r+2.0
 track_len=x1-x0; track_c=(x0+x1)/2
 # Upper/lower bars define a 21 mm slot around a 20 mm lug (0.5 mm nominal each face).
 for face,z in (("Upper",11.5),("Lower",-11.5)):
  add_box("Retention_"+it["id"]+"_Host_SlotRail_"+face,controls[host],
   (track_c,0,z),(track_len,RETENTION_TRACK_Y_WIDTH,RETENTION_TRACK_Z_RAIL_T),
   M["mount"],COL["retention"],
   {"interface":it["id"],"role":"travel_cage_rail","nominal_slot_clearance_mm":RETENTION_SLOT_CLEARANCE_MM,
    "joint":"conceptual_inner_wall_attachment"})
 # Mechanical travel stops at each end of the cage; they are not rated impact stops.
 for label,x in (("Stowed",x0),("Deployed",x1)):
  add_box("Retention_"+it["id"]+"_Host_EndStop_"+label,controls[host],
   (x,0,0),(2.0,RETENTION_TRACK_Y_WIDTH,24.0),M["mount"],COL["retention"],
   {"interface":it["id"],"role":"unrated_travel_stop","impact_capacity":"not_defined"})
 # Moving lug and a narrow neck connecting it to the proximal tie web without filling its bore.
 add_ring_y("Retention_"+it["id"]+"_Moving_Lug",controls[child],RETENTION_LUG_LOCAL_X,0,0,
  RETENTION_OUTER_D_MM,RETENTION_BORE_PLACEHOLDER_MM,RETENTION_LUG_THICKNESS_MM,
  M["cross"],COL["retention"],
  {"interface":it["id"],"role":"retention_lug_concept",
   "bore_diameter_placeholder_mm":RETENTION_BORE_PLACEHOLDER_MM,
   "bore_is_not_sized":True,"no_pin_modelled":True})
 add_box("Retention_"+it["id"]+"_Lug_Neck",controls[child],
  (RETENTION_LUG_LOCAL_X+12.0,0,10.0),(24.0,8.0,4.0),M["cross"],COL["retention"],
  {"interface":it["id"],"role":"lug_to_yoke_attachment_concept","joint_strength":"not_checked"})
 # Reference axes show where a manual pin could align at the two end states; no receiver holes.
 for state,x in (("Stowed",lug_stowed),("Deployed",lug_deployed)):
  datum=bpy.data.objects.new("Retention_"+it["id"]+"_PinAxisReference_"+state,None)
  COL["retention"].objects.link(datum); datum.parent=controls[host]
  datum.location=(mm(x),0,0); datum.empty_display_type="ARROWS"; datum.empty_display_size=0.012
  datum["interface"]=it["id"]; datum["role"]="alignment_datum_only"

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
assert abs(DEPLOY["Stage_3"]-DEPLOY["Base"]+274.897)<1e-6
assert abs((L-abs(DEPLOY["Stage_1"]-DEPLOY["Base"]))-172.3676666667)<0.01
assert all(x["nominal_running_clearance_each_Y_face_mm"]>0 and x["nominal_running_clearance_each_Z_face_mm"]>0 for x in guide_specs)
assert all(x["station_spacing_mm"]+PAD_LENGTH <= x["nominal_full_extension_overlap_mm"]+1e-6 for x in guide_specs)

# Camera, lighting and ground.
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()
cd=bpy.data.cameras.new("StudyCamera"); cam=bpy.data.objects.new("StudyCamera",cd); COL["presentation"].objects.link(cam)
cam.location=(-0.62,-0.58,0.52); aim(cam,(-0.29,0,0)); cd.type="ORTHO"; cd.ortho_scale=0.78; scene.camera=cam
for name,loc,power,size in [
 ("Key",(-0.35,-0.35,0.55),85,0.50),("Fill",(0.25,0.40,0.30),40,0.42),("Rim",(-0.62,0.12,0.20),28,0.38)]:
 ld=bpy.data.lights.new(name,"AREA"); lo=bpy.data.objects.new(name,ld); COL["presentation"].objects.link(lo)
 lo.location=loc; ld.energy=power; ld.shape="DISK"; ld.size=size; aim(lo,(-0.29,0,0))
# No ground plane: keep the telescopic guide structure fully visible against the dark world.

scene["study"]="Twin closed RHS rails with replaceable four-face guide-pad cassettes"
scene["study_version"]="V3"; scene["production_V5_scene_modified"]=False
scene["nominal_reach_mm"]=563.897; scene["track_spacing_mm"]=TRACK_SPAN
scene["rail_pair_outer_width_mm"]=TRACK_SPAN+SECTIONS[0]["w"]+2*2.0
scene["maximum_section_height_mm"]=SECTIONS[0]["h"]+2*2.0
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
 "schema_version":"1.0","study":"front_arm_twin_rail_captured_guide_study_v3",
 "scene":str(OUT),"status":"generated_preliminary_geometry_with_replaceable_guide_cassette_concept",
 "geometry":{
  "two_rails_per_stage":True,"track_centres_Y_mm":list(TRACK_Y),"track_spacing_mm":TRACK_SPAN,
  "outer_pair_width_mm":TRACK_SPAN+SECTIONS[0]["w"]+2*3.0,"max_height_mm":SECTIONS[0]["h"]+2*3.0,
  "host_section_growth_for_backer_mm":0.6,"backer_sheet_thickness_mm":BACKER_T,
  "backer_and_liner_stack_clearances_preserved":True,
  "carrier_fastener_outer_buildout_mm":2.0,
  "pair_width_including_external_fasteners_mm":TRACK_SPAN+SECTIONS[0]["w"]+4.0,
  "height_including_external_fasteners_mm":SECTIONS[0]["h"]+4.0,
  "section_length_mm":L,"retracted_offsets_mm":RETRACT,"deployed_offsets_mm":DEPLOY,
  "nominal_tip_reach_mm":563.897,"station_centres_mm":list(STATIONS),
  "station_spacing_mm":STATION_SPACING,"pad_length_mm":PAD_LENGTH,
  "full_extension_overlap_mm":172.3676666667,
  "required_overlap_mm":STATION_SPACING+PAD_LENGTH,"overlap_reserve_mm":22.3676666667,
  "stage_motion_per_section_mm":88.6323333333,
  "estimated_retracted_envelope_mm":{"X":310.0,"Y":155.8,"Z":87.8},
  "envelope_is_exact_mesh_bounds":False
 },
 "load_basis":{
  "wheel_corner_mass_kg":CORNER_KG,"measured":False,"multiplier":FACTOR,
  "one_shoe_full_corner_load_N":F,"equal_share_per_shoe_N":F/2,
  "comparison_material":"S355, E=210 GPa, Fy=355 MPa, FOS=2 (benchmark only)",
  "comparison_allowable_MPa":ALLOW
 },
 "sections":section_results,"guide_interfaces":guide_specs,"guide_reaction_screen":guide_results,
 "guide_pad_cassettes":{
  "cassette_groups":len({x["cassette_id"] for x in cassette_specs}),
  "liner_inserts":len(cassette_specs),
  "backing_sheets":len(cassette_specs),
  "recessed_edge_lips":len(cassette_specs)*2,
  "end_keepers":len(cassette_specs)*2,
  "M3_fasteners":len(cassette_specs)*2,
  "M3_external_tapped_doublers":len(cassette_specs)*2,
  "external_doubler_plates":len(cassette_specs)*2,
  "backer_sheet_thickness_mm":BACKER_T,
  "carrier_length_mm":PAD_LENGTH+2*CASSETTE_END_EXTENSION,
  "carrier_end_extension_mm_each_end":CASSETTE_END_EXTENSION,
  "fastener_x_offset_mm":CASSETTE_FASTENER_X,
  "fastener_head_diameter_mm":4.6,
  "fastener_head_visual_depth_mm":0.4,
  "fastener_nominal":"M3x8 countersunk through host wall into 2.0 mm external tapped doubler",
  "fastener_strength_checked":False,
  "service_method":"withdraw child stage; remove two countersunk fasteners; release removable end keeper; slide insert from carrier",
  "carrier_material":"stainless spring sheet candidate; grade/weld procedure TBD",
  "pad_material":"igus iglide G candidate; not approved",
  "counterface":{"component":"moving RHS wall face","material":"steel grade and heat treatment TBD",
   "surface_finish_target_Ra_um":0.8,"hardness_HRC":"TBD by manufacturer review / wear test",
   "separate_strip_thickness_added_mm":0.0,"note":"surface finishing of existing RHS wall is proposed to avoid consuming clearance"}
 },
 "cassette_groups":cassette_specs,
 "guide_liner_material_candidate":{"grade":"igus iglide G (previously G300)",
  "status":"preliminary_candidate_not_approved","counterface":"hardened_wear-resistant_corrosion-protected steel; exact grade/hardness/finish not specified",
  "flat_pad_qualification":"not_confirmed; source pressure/PV data are from manufacturer bushing geometry",
  "screen_reference":"docs/mechanical/guide-liner-material-screen-v1.md"},
 "crossheads":{"type":"closed_RHS","section_XZ_mm":[25.0,24.0],"wall_mm":3.0,
  "overall_span_Y_mm":150.0,"analytical_candidate_span_mm":80.0,
  "analytical_result_applies_directly":False,"joint_strength_checked":False},
 "pair_tie_webs":{"count":8,"nominal_size_XYZ_mm":[26.0,12.0,20.0],
  "locations_local_X_mm":[-180.0,-24.0],"overlap_into_each_rail_mm":1.0,
  "joint_strength_checked":False},
 "retention_envelope":{"outer_lug_diameter_mm":RETENTION_OUTER_D_MM,
  "bore_diameter_placeholder_mm":RETENTION_BORE_PLACEHOLDER_MM,"bore_is_not_sized":True,
  "lug_thickness_mm":RETENTION_LUG_THICKNESS_MM,
  "slot_clearance_each_face_mm":RETENTION_SLOT_CLEARANCE_MM,
  "track_width_Y_mm":RETENTION_TRACK_Y_WIDTH,"interfaces":3,
  "manual_pin_modelled":False,"receiver_holes_modelled":False,
  "end_stops_impact_rated":False,"purpose":"configurable travel/retention envelope only"},
 "mass":{"four_stage_pair_profiles_kg_per_arm":total_mass,"eight_arms_profiles_only_kg":total_mass*8},
 "unresolved":[
  "Distal crossheads and base root plate are conceptual butt joints; weld design and fatigue not analysed.",
  "No proximal crosshead/drive yoke is defined for the moving twin-rail pairs; pair synchronization and torsional load path remain unresolved.",
  "iglide G is only a preliminary liner candidate; flat-pad pressure/PV validation, counterface grade/hardness/finish, creep, wear, temperature and moisture limits remain unapproved.",
  "M3 through-tapped wall holes, 1 mm external doublers, welded-nut bosses and cassette spot/laser welds are conceptual; thread pull-out, wall net section, weld size, fatigue and local buckling are not checked.",
  "The 0.30 mm backing sheet and recessed clips require forming/welding trials; spring-sheet grade, flatness, corrosion protection and insert removal after contamination are not qualified.",
  "The 0.3-0.5 mm running clearances are nominal and do not include coating, manufacturing, thermal and alignment tolerance stacks.",
  "No cumulative multi-stage deflection, torsion, shear, local buckling, global stability, joint flexibility or actuator force analysis.",
  "No full collision sweep against vehicle, chassis, suspension, terminal, wires or neighbouring robots.",
  "No FEA, physical load test, vehicle axle/corner load measurements, or safety certification."
 ],
 "decisions":[
  "Scene is a separate V3 concept file; V1, V2 and production V5 blend files were not overwritten.",
  "Two rails per stage with replaceable four-face guide-pad cassette groups were modelled: 12 groups, 48 liners, 48 backing sheets and 96 M3 fastener locations.",
  "Host profile outer dimensions grow 0.60 mm at each nested interface to allocate a 0.30 mm backing sheet while preserving the previous 0.50/0.30/0.30 mm running clearances.",
  "Moving RHS faces are assigned a counterface target Ra 0.8 micrometre as a manufacturer bushing-data reference only; hardness and grade remain unselected.",
  "The 264 mm member length and 91.632 mm stage offsets preserve 563.897 mm nominal tip reach with 172.368 mm interface overlap.",
  "Geometry-only containment checks passed; Blender renders and native blend save must be verified after script execution.",
  "Do not fabricate or use for lifting; tie-web welds, crosshead joints, pin/receiver, stop impact capacity, cumulative structural response, material allowables, tolerance stack, vehicle fit and physical qualification remain open."
 ]
}
REPORT.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("SCENE",OUT); print("REPORT",REPORT); print("RENDER_DIR",RENDER)
print("PROFILE_MASS_PER_ARM_KG",round(total_mass,3))
print("CASSETTE_GROUPS",len(guide_specs),
      "LINERS",len(cassette_specs),"BACKERS",len(cassette_specs),
      "EDGE_LIPS",len(cassette_specs)*2,"END_KEEPERS",len(cassette_specs)*2,
      "M3_FASTENERS",len(cassette_specs)*2,
      "PAIR_WIDTH_WITH_HARDWARE_MM",TRACK_SPAN+SECTIONS[0]["w"]+4.0,
      "HEIGHT_WITH_HARDWARE_MM",SECTIONS[0]["h"]+4.0)
print("PRESERVED_RUNNING_CLEARANCE",[(x["interface"],x["nominal_running_clearance_each_Y_face_mm"]) for x in guide_specs])
for s in section_results:
 print("SECTION",s["section"],"stress_MPa",round(s["isolated_one_rail_full_shoe_stress_MPa"],2),
       "deflection_mm",round(s["isolated_beam_deflection_mm"],3))
for g in guide_results:
 print("GUIDE",g["interface"],"pressure_two_rail_MPa",round(g["pressure_MPa_two_rail_equal_share"],2),
       "pressure_single_rail_MPa",round(g["pressure_MPa_single_rail_carries_reaction"],2))
