import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
ASSEMBLY=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
RETRACTED_SOURCE=ASSEMBLY/"elantra_se_2025_robot_compact_v2_retracted_assembly_v1.blend"
DEPLOYED_SOURCE=ASSEMBLY/"elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v6.blend"
OUTPUT=ASSEMBLY/"elantra_se_2025_robot_compact_v2_contact_shoes_stowed_v3.blend"
REPORT=ROOT/"cad/reports/robot/wheel_contact_shoes_stowed_v3.json"
RENDER_DIR=ROOT/"assets/renders/elantra_se_2025_contact_shoes_stowed_v3"
RENDER_DIR.mkdir(parents=True,exist_ok=True)

GRID_X=121
GRID_Z=89
STOW_BACKING_THICKNESS=0.003
TARGET_STOW_Z=0.0774
FACE_N=GRID_X*GRID_Z
PAD_INDEX={
 (1,1):32,
 (1,-1):37,
 (-1,1):42,
 (-1,-1):47
}
SIDE_SIGN={"Left":-1,"Right":1}

bpy.ops.wm.open_mainfile(filepath=str(RETRACTED_SOURCE))
scene=bpy.context.scene
scene.name="Compact v2 — contact shoes stowed V2"

source_names=[]
for axle in ("Front","Rear"):
 for side in ("Left","Right"):
  for sx in (-1,1):
   tag=f"{axle}_{side}_sx{sx:+d}"
   source_names.extend([tag+"_Contact_Rubber",tag+"_Contact_Backing"])

# Append just the conformal rubber/backing meshes from the deployed V6 scene.
with bpy.data.libraries.load(str(DEPLOYED_SOURCE),link=False) as (data_from,data_to):
 available=set(data_from.objects)
 missing=[n for n in source_names if n not in available]
 if missing:
  raise RuntimeError("Missing V6 source shoe meshes: "+", ".join(missing))
 data_to.objects=source_names

source_objects={}
for obj in data_to.objects:
 if obj is None:
  continue
 scene.collection.objects.link(obj)
 source_objects[obj.name]=obj

collection=bpy.data.collections.get("Contact_Shoes_Stowed_V2")
if collection is None:
 collection=bpy.data.collections.new("Contact_Shoes_Stowed_V2")
 scene.collection.children.link(collection)

def mesh_world_vertices(obj):
 return [obj.matrix_world@v.co for v in obj.data.vertices]

def center_of(points):
 return sum(points,Vector())/len(points)

def bounds(points):
 return [[min(p[i] for p in points)*1000,max(p[i] for p in points)*1000] for i in range(3)]

def copy_mesh_transformed(source_obj,name,source_center,target_center,rot,world_vertices_override=None):
 old_vertices=world_vertices_override if world_vertices_override is not None else mesh_world_vertices(source_obj)
 new_vertices=[tuple(rot@(v-source_center)+target_center) for v in old_vertices]
 faces=[list(poly.vertices) for poly in source_obj.data.polygons]
 mesh=bpy.data.meshes.new(name+"_Mesh")
 mesh.from_pydata(new_vertices,[],faces)
 mesh.validate(verbose=False)
 mesh.update()
 for mat in source_obj.data.materials:
  if mat:
   mesh.materials.append(mat)
 for i,poly in enumerate(source_obj.data.polygons):
  mesh.polygons[i].material_index=poly.material_index
  mesh.polygons[i].use_smooth=poly.use_smooth
 obj=bpy.data.objects.new(name,mesh)
 collection.objects.link(obj)
 return obj,new_vertices

rows=[]
removed=[]
for axle in ("Front","Rear"):
 for side,sy in SIDE_SIGN.items():
  for sx in (-1,1):
   tag=f"{axle}_{side}_sx{sx:+d}"
   rubber=source_objects[tag+"_Contact_Rubber"]
   backing=source_objects[tag+"_Contact_Backing"]

   rubber_world=mesh_world_vertices(rubber)
   backing_world=mesh_world_vertices(backing)
   front_center=center_of(rubber_world[:FACE_N])
   back_center=center_of(rubber_world[FACE_N:FACE_N*2])
   face_direction=(front_center-back_center).normalized()

   # Rotate the actual tyre-conformal shoe so the contact face points upward in storage.
   angle=math.pi/2 if face_direction.y>=0 else -math.pi/2
   rot=Matrix.Rotation(angle,3,'X')

   pad_index=PAD_INDEX[(sx,sy)]
   pad_name=f"{axle}_Compact_v2_retracted_{pad_index:02d}"
   old_pad=bpy.data.objects.get(pad_name)
   if old_pad is None:
    raise RuntimeError("Missing stowed pad envelope "+pad_name)
   old_pad_points=mesh_world_vertices(old_pad)
   target_center=center_of(old_pad_points)
   original_slot_z=target_center.z
   target_center.x -= sx * 0.030
   target_center.z=TARGET_STOW_Z
   source_center=center_of(rubber_world+backing_world)

   rubber_new,rubber_points=copy_mesh_transformed(
    rubber,tag+"_Stowed_Contact_Rubber",source_center,target_center,rot)
   # Collapse only the storage-state backing plate from 12 mm to 3 mm.
   # The tyre-conformal front surface is preserved; only the rear shell is moved toward it.
   compact_backing_world=list(backing_world)
   for i in range(FACE_N):
    front=backing_world[i]
    back=backing_world[FACE_N+i]
    compact_backing_world[FACE_N+i]=front+(back-front)*(STOW_BACKING_THICKNESS/0.012)
   backing_new,backing_points=copy_mesh_transformed(
    backing,tag+"_Stowed_Contact_Backing",source_center,target_center,rot,compact_backing_world)

   # Remove only the obsolete rectangular contact block in this derived scene.
   bpy.data.objects.remove(old_pad,do_unlink=True)
   removed.append(pad_name)

   combined=rubber_points+backing_points
   bb=bounds([Vector(v) for v in combined])
   dims=[round(x[1]-x[0],2) for x in bb]
   envelope={
    "x_within_620mm_base":bb[0][0]>=-1700 and bb[0][1]<=1700,
    "y_within_384mm_base":bb[1][0]>=-192 and bb[1][1]<=192,
    "z_below_90mm_robot_height":bb[2][0]>=0 and bb[2][1]<=90
   }
   rows.append({
    "axle":axle.lower(),"wheel_side":side.lower(),"longitudinal_pad_side":sx,
    "retracted_pad_slot":pad_name,
    "original_pad_slot_center_z_mm":round(original_slot_z*1000,2),
    "adjusted_stow_center_z_mm":round(target_center.z*1000,2),
    "target_center_mm":[round(v*1000,2) for v in target_center],
    "new_shoe_bounds_mm":bb,"new_shoe_dimensions_mm":dims,
    "face_direction_in_stowage":"upward",
    "within_base_envelope":all(envelope.values()),
    "envelope_checks":envelope
   })

# Delete appended source objects after new world-space meshes are built.
for obj in list(source_objects.values()):
 if obj and obj.name in bpy.data.objects:
  bpy.data.objects.remove(obj,do_unlink=True)

scene["scene_purpose"]="Retracted/stowed arrangement of the V6 conformal contact shoes."
scene["source_retracted_assembly"]=str(RETRACTED_SOURCE)
scene["source_deployed_shoes"]=str(DEPLOYED_SOURCE)
scene["validation_scope"]="Geometry fit within nominal compact-v2 frame envelope; no folding kinematics or physical validation."

# Use a top orthographic camera to inspect the two stowed axle modules.
cam_data=bpy.data.cameras.new("Stowed_Shoes_Top_Camera_Data")
cam=bpy.data.objects.new("Stowed_Shoes_Top_Camera",cam_data)
scene.collection.objects.link(cam)
cam.location=(0.0,0.0,6.5)
cam.rotation_euler=(0.0,0.0,0.0)
cam_data.type='ORTHO'
cam_data.ortho_scale=5.3
scene.camera=cam
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x=1800
scene.render.resolution_y=1200
scene.render.resolution_percentage=80
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(RENDER_DIR/"contact_shoes_stowed_v3_top.png")
bpy.ops.render.render(write_still=True)

# Save the derived scene; source files are left untouched.
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))
report={
 "schema_version":"1.0",
 "status":"stowage_geometry_prototype_created",
 "retracted_source":str(RETRACTED_SOURCE),
 "deployed_shoe_source":str(DEPLOYED_SOURCE),
 "output_scene":str(OUTPUT),
 "removed_legacy_rectangular_pad_objects":removed,
 "shoe_count":len(rows),
 "stowed_shoes":rows,
 "all_shoes_within_nominal_robot_base_envelope":all(r["within_base_envelope"] for r in rows),
 "design_notes":[
  "The existing four folded arm/telescope sets per axle are retained.",
  "Only the old rectangular pad blocks are replaced by the conformal rubber/backing meshes from the deployed V6 shoe geometry.",
  "Each shoe is rotated 90 degrees around X so its contact face faces upward during storage.",
  "The stowed target positions use the pre-existing pad slot centres.",
  "The contact rubber retains the V6 shape; for storage only, the backing shell is reduced from 12 mm deployed thickness to 3 mm.",
  "Each stowed shoe is shifted 30 mm toward its axle robot centre to clear the folded telescopes.",
  "A deployable/hinged support must expand or re-lock the backing to the 12 mm deployed geometry; this motion is not yet simulated.",
  "This is a stowage geometry arrangement only; no hinge actuation, collision-free folding path, retention latch, fasteners or load behaviour is simulated."
 ],
 "render":str(RENDER_DIR/"contact_shoes_stowed_v3_top.png")
}
REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print(json.dumps({
 "output_scene":str(OUTPUT),
 "shoe_count":len(rows),
 "all_shoes_within_nominal_robot_base_envelope":report["all_shoes_within_nominal_robot_base_envelope"],
 "shoe_dimensions_mm":[r["new_shoe_dimensions_mm"] for r in rows],
 "render":report["render"],
 "report":str(REPORT)
},indent=2))
