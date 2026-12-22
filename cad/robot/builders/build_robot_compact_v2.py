#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compact split-frame parking robot v2 for improved underbody clearance.

Design target (concept, not validated hardware):
- retract envelope 620 x 384 x 90 mm (versus v1: 900 x 460 x 110 mm)
- twin longitudinal side rails leave a 216 mm central tunnel
- 90 mm drive wheels; folded arms stay inside the envelope
- arms swing outward to the inner sidewalls of the two tires after insertion

All component sizes and placements are design assumptions. This script also
compares conservative AABBs against the current underbody component envelopes.
"""
from pathlib import Path
import json, math, csv
from collections import defaultdict
import vtk
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
ROBOT_DIR=ROOT/"cad/robot"
EXPORT_DIR=ROOT/"cad/exports/robot"
RENDER_DIR=ROOT/"assets/renders"
REPORT_DIR=ROOT/"cad/reports/robot"
ROBOT_DIR.mkdir(parents=True,exist_ok=True)
EXPORT_DIR.mkdir(parents=True,exist_ok=True)
RENDER_DIR.mkdir(parents=True,exist_ok=True)
REPORT_DIR.mkdir(parents=True,exist_ok=True)
(REPORT_DIR/"data").mkdir(parents=True,exist_ok=True)

VEHICLE=ROOT/"cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf"
UNDERBODY_REPORT=REPORT_DIR/"underbody_component_collision_report_v1_1.json"
EXHAUST_UNION_REPORT=REPORT_DIR/"exhaust_robot_clearance_comparison_v1.json"

# Reference dimensions (mm)
TRACK_FRONT=1593.0
TRACK_REAR=1603.0
TIRE_WIDTH=195.0
TIRE_RADIUS=317.25
AXLE_X={"front":1360.0,"rear":-1360.0}
MIN_GROUND_CLEARANCE=139.7

P={
 "configuration":"compact_split_frame_v2",
 "units":"mm",
 "retracted_envelope":{"length_x":620.0,"width_y":384.0,"height_z":90.0},
 "base":{"side_rail_length":560.0,"side_rail_width":40.0,"side_rail_height":42.0,
         "side_rail_center_y":[-128.0,128.0],"side_rail_center_z":33.0,
         "end_crossmember_x":[-280.0,280.0],"end_crossmember_length_x":60.0,
         "end_crossmember_width_y":380.0,"end_crossmember_height_z":36.0,
         "end_crossmember_center_z":30.0,"central_tunnel_width":216.0},
 "drive":{"wheel_diameter":90.0,"wheel_width":44.0,"wheel_center_z":45.0,
          "wheel_x_offsets":[-180.0,180.0],"wheel_y_offsets":[-170.0,170.0],
          "motor_box":[85.0,45.0,38.0]},
 "arms":{"count":4,"pivot_x_offsets":[-208.0,208.0],"pivot_y_offsets":[-120.0,120.0],
         "stowed_length":145.0,"stowed_beam_width":40.0,"stowed_beam_thickness":10.0,
         "deployed_reach_mm":[579.0,584.0],
         "deployment":"each arm pivots approximately 90 degrees from longitudinal stowage to lateral extension, then telescopes to the inner tire sidewall"},
 "tire_contact":{"front_inner_sidewall_y":TRACK_FRONT/2-TIRE_WIDTH/2,
                 "rear_inner_sidewall_y":TRACK_REAR/2-TIRE_WIDTH/2,
                 "nominal_contact_z":76.0,"pad_outer_face_contacts_inner_sidewall":True},
 "height_reference":{"published_global_min_clearance_mm":MIN_GROUND_CLEARANCE,
                     "raw_nominal_margin_mm":round(MIN_GROUND_CLEARANCE-90.0,2)},
 "design_tradeoffs":[
   "Drive-wheel diameter reduced from 110 mm to 90 mm to reduce the total robot envelope to 90 mm.",
   "Smaller wheels may reduce the ability to cross floor joints, thresholds, debris and uneven surfaces.",
   "Wheel torque, axle loads, tyre material, traction and thermal limits require separate calculation.",
   "Twin side rails leave a central 216 mm tunnel for longitudinal exhaust routing; end crossmembers remain at the extreme ends of the 620 mm envelope.",
   "Four lateral arms are stored longitudinally within the envelope and extend only after the robot is beneath the axle."
 ],
 "validation_status":"concept geometry and assumption-based AABB screening only; not a vehicle clearance or load-capacity validation"
}

COLORS={
 "frame":(0.20,0.31,0.40),
 "frame_light":(0.34,0.46,0.55),
 "dark":(0.055,0.075,0.09),
 "wheel":(0.055,0.065,0.075),
 "metal":(0.68,0.72,0.75),
 "orange":(0.91,0.34,0.08),
 "yellow":(0.96,0.69,0.12),
 "sensor":(0.10,0.48,0.56),
 "tire":(0.12,0.13,0.14)
}

# Part records include exact local AABBs used for collision screening.
PARTS=[]

def add_box(renderer,name,center,size,color,meshes=None,opacity=1.0,metallic=0.0):
    src=vtk.vtkCubeSource()
    src.SetCenter(*center); src.SetXLength(size[0]); src.SetYLength(size[1]); src.SetZLength(size[2])
    src.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(src.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(name)
    prop=actor.GetProperty(); prop.SetColor(*color); prop.SetOpacity(opacity)
    prop.SetMetallic(metallic); prop.SetRoughness(0.42); prop.SetAmbient(0.32); prop.SetDiffuse(0.82)
    renderer.AddActor(actor)
    if meshes is not None:
        pd=vtk.vtkPolyData(); pd.DeepCopy(src.GetOutput()); meshes.append(pd)
    box=[center[0]-size[0]/2,center[0]+size[0]/2,
         center[1]-size[1]/2,center[1]+size[1]/2,
         center[2]-size[2]/2,center[2]+size[2]/2]
    PARTS.append({"id":name,"shape":"box","center":list(center),"size":list(size),"bounds":box})
    return actor

def add_cylinder_y(renderer,name,center,radius,length,color,meshes=None,metallic=0.0):
    src=vtk.vtkCylinderSource()
    src.SetCenter(*center); src.SetRadius(radius); src.SetHeight(length); src.SetResolution(40); src.CappingOn()
    src.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(src.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(name)
    prop=actor.GetProperty(); prop.SetColor(*color); prop.SetMetallic(metallic)
    prop.SetRoughness(0.4); prop.SetAmbient(0.32); prop.SetDiffuse(0.84)
    renderer.AddActor(actor)
    if meshes is not None:
        pd=vtk.vtkPolyData(); pd.DeepCopy(src.GetOutput()); meshes.append(pd)
    box=[center[0]-radius,center[0]+radius,
         center[1]-length/2,center[1]+length/2,
         center[2]-radius,center[2]+radius]
    PARTS.append({"id":name,"shape":"cylinder_y","center":list(center),
                  "radius":radius,"length":length,"bounds":box})
    return actor

def add_cylinder_z(renderer,name,center,radius,length,color,meshes=None,metallic=0.0):
    src=vtk.vtkCylinderSource()
    src.SetCenter(0,0,0); src.SetRadius(radius); src.SetHeight(length); src.SetResolution(32); src.CappingOn()
    # Explicit rigid transform: local cylinder axis +Y becomes world +Z,
    # then translated to the exact requested centre.
    matrix=vtk.vtkMatrix4x4()
    matrix.Identity()
    matrix.SetElement(1,1,0.0); matrix.SetElement(1,2,-1.0)
    matrix.SetElement(2,1,1.0); matrix.SetElement(2,2,0.0)
    for row in range(3):
        matrix.SetElement(row,3,float(center[row]))
    transform=vtk.vtkTransform(); transform.SetMatrix(matrix)
    tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(transform); tf.SetInputConnection(src.GetOutputPort()); tf.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(tf.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(name)
    prop=actor.GetProperty(); prop.SetColor(*color); prop.SetMetallic(metallic); prop.SetAmbient(0.32); prop.SetDiffuse(0.82)
    renderer.AddActor(actor)
    if meshes is not None:
        pd=vtk.vtkPolyData(); pd.DeepCopy(tf.GetOutput()); meshes.append(pd)
    box=[center[0]-radius,center[0]+radius,
         center[1]-radius,center[1]+radius,
         center[2]-length/2,center[2]+length/2]
    PARTS.append({"id":name,"shape":"cylinder_z","center":list(center),
                  "radius":radius,"length":length,"bounds":box})
    return actor

def add_robot(renderer,prefix,origin_x=0.0,deployed=False,meshes=None,include_tires=False):
    # Two independent longitudinal rails keep the exhaust tunnel open.
    for sy in (-1,1):
        add_box(renderer,f"{prefix}_side_rail_{'L' if sy>0 else 'R'}",
                (origin_x,sy*128,33),(560,40,42),COLORS["frame"],meshes,metallic=0.22)
        add_box(renderer,f"{prefix}_rail_top_cover_{'L' if sy>0 else 'R'}",
                (origin_x,sy*128,57),(260,34,6),COLORS["frame_light"],meshes,opacity=0.92,metallic=0.25)
        # Battery / controller is kept to the outboard side rail, not in the exhaust tunnel.
        add_box(renderer,f"{prefix}_power_module_{'L' if sy>0 else 'R'}",
                (origin_x,sy*128,33),(210,30,26),COLORS["dark"],meshes,metallic=0.35)

    # End ties only; the center span between them remains open above the exhaust tunnel.
    for sx in (-1,1):
        add_box(renderer,f"{prefix}_end_cross_tie_{sx}",
                (origin_x+sx*280,0,30),(60,370,36),COLORS["frame_light"],meshes,metallic=0.2)

    # Four compact traction modules.
    for sx in (-1,1):
        for sy in (-1,1):
            x=origin_x+sx*180
            y=sy*170
            add_cylinder_y(renderer,f"{prefix}_drive_wheel_{sx}_{sy}",(x,y,45),45,44,COLORS["wheel"],meshes,0.15)
            add_cylinder_y(renderer,f"{prefix}_wheel_hub_{sx}_{sy}",(x,sy*184,45),19,8,COLORS["metal"],meshes,0.75)
            add_box(renderer,f"{prefix}_motor_gearbox_{sx}_{sy}",
                    (origin_x+sx*180,sy*82,34),(85,42,38),COLORS["dark"],meshes,metallic=0.3)
            add_box(renderer,f"{prefix}_motor_controller_{sx}_{sy}",
                    (origin_x+sx*180,sy*82,57),(70,34,6),COLORS["sensor"],meshes,opacity=0.9)
            add_cylinder_y(renderer,f"{prefix}_wheel_drive_axle_{sx}_{sy}",
                           (origin_x+sx*180,sy*126,45),11,46,COLORS["metal"],meshes,0.78)

    # Arm pivots at x +/-208. In the folded mode, arms and pads remain inside
    # the 620 x 384 x 90 mm global envelope.
    for sx in (-1,1):
        for sy in (-1,1):
            pivot_x=origin_x+sx*208
            pivot_y=sy*120
            pivot=(pivot_x,pivot_y,62)
            # Gusset/mount bracket bridges the hinge down to the upper edge of
            # the side rail; without it the hinge would float above the frame.
            add_box(renderer,f"{prefix}_arm_hinge_mount_{sx}_{sy}",
                    (pivot_x,pivot_y,56),(60,50,8),COLORS["frame_light"],meshes,metallic=0.28)
            add_cylinder_z(renderer,f"{prefix}_arm_hinge_{sx}_{sy}",pivot,17,12,COLORS["metal"],meshes,0.75)

            if not deployed:
                tip_x=origin_x+sx*70
                beam_center_x=(pivot_x+tip_x)/2
                add_box(renderer,f"{prefix}_folded_swing_arm_{sx}_{sy}",
                        (beam_center_x,pivot_y,65),(138,42,10),COLORS["orange"],meshes,metallic=0.18)
                add_box(renderer,f"{prefix}_folded_telescope_{sx}_{sy}",
                        (beam_center_x,pivot_y,71),(112,25,4),COLORS["metal"],meshes,metallic=0.72)
                add_box(renderer,f"{prefix}_stowed_lift_pad_{sx}_{sy}",
                        (tip_x,pivot_y,79),(90,50,14),COLORS["yellow"],meshes,metallic=0.22)
            else:
                inner_face=TRACK_FRONT/2-TIRE_WIDTH/2 if sy>0 else -(TRACK_FRONT/2-TIRE_WIDTH/2)
                reach=abs(inner_face-pivot_y)
                arm_center_y=(pivot_y+inner_face)/2
                add_box(renderer,f"{prefix}_deployed_outer_arm_{sx}_{sy}",
                        (pivot_x,arm_center_y,63),(54,reach,16),COLORS["orange"],meshes,metallic=0.22)
                add_box(renderer,f"{prefix}_deployed_telescope_{sx}_{sy}",
                        (pivot_x,arm_center_y,72),(30,max(30,reach-60),5),COLORS["metal"],meshes,metallic=0.78)
                # Sidewall pad's outer face touches the tyre's inner sidewall plane.
                pad_y=inner_face-sy*8
                add_box(renderer,f"{prefix}_deployed_tire_pad_{sx}_{sy}",
                        (pivot_x,pad_y,80),(90,16,70),COLORS["yellow"],meshes,metallic=0.25)
                add_cylinder_z(renderer,f"{prefix}_lift_screw_extended_{sx}_{sy}",
                        (pivot_x,pad_y,77),12,38,COLORS["metal"],meshes,0.75)

    # Deployed view includes two simplified vehicle tires so the four pads'
    # contact arrangement can be assessed visually.
    if deployed and include_tires:
        for sy in (-1,1):
            tire_y=sy*(TRACK_FRONT/2)
            add_cylinder_y(renderer,f"{prefix}_reference_tire_{sy}",
                           (origin_x,tire_y,TIRE_RADIUS),TIRE_RADIUS,TIRE_WIDTH,COLORS["tire"],meshes,0.0)

def get_renderer(size=(1400,960)):
    win=vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1); win.SetMultiSamples(0); win.SetSize(*size)
    renderer=vtk.vtkRenderer()
    renderer.SetBackground(0.94,0.96,0.98); renderer.SetBackground2(0.78,0.85,0.90); renderer.GradientBackgroundOn()
    win.AddRenderer(renderer)
    light=vtk.vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(4200,-5100,6500); light.SetFocalPoint(0,0,100); light.SetIntensity(0.95)
    renderer.AddLight(light)
    return win,renderer

def camera(renderer,view,focus=(0,0,80),scale=900):
    cam=renderer.GetActiveCamera(); cam.ParallelProjectionOn()
    if view=="top":
        cam.SetFocalPoint(*focus); cam.SetPosition(focus[0],focus[1],14000); cam.SetViewUp(0,1,0); cam.SetParallelScale(500 if scale<700 else scale)
    elif view=="side":
        cam.SetFocalPoint(*focus); cam.SetPosition(focus[0],-15000,focus[2]+800); cam.SetViewUp(0,0,1); cam.SetParallelScale(500 if scale<700 else scale)
    else:
        cam.SetFocalPoint(*focus); cam.SetPosition(focus[0]+1500,focus[1]-1800,focus[2]+1900); cam.SetViewUp(0,0,1); cam.SetParallelScale(scale)
    renderer.ResetCameraClippingRange()

def save_scene(win,path):
    win.Render()
    cap=vtk.vtkWindowToImageFilter(); cap.SetInput(win); cap.SetInputBufferTypeToRGBA(); cap.ReadFrontBufferOff(); cap.Update()
    writer=vtk.vtkPNGWriter(); writer.SetFileName(str(path)); writer.SetInputConnection(cap.GetOutputPort()); writer.Write()

def export_gltf(win,path):
    exp=vtk.vtkGLTFExporter(); exp.SetRenderWindow(win); exp.SetFileName(str(path)); exp.SetInlineData(True); exp.Write()

def export_stl(meshes,path):
    append=vtk.vtkAppendPolyData()
    for pd in meshes: append.AddInputData(pd)
    append.Update()
    clean=vtk.vtkCleanPolyData(); clean.SetInputConnection(append.GetOutputPort()); clean.Update()
    stl=vtk.vtkSTLWriter(); stl.SetFileName(str(path)); stl.SetInputConnection(clean.GetOutputPort()); stl.SetFileTypeToBinary(); stl.Write()
    return clean.GetOutput().GetNumberOfPoints(),clean.GetOutput().GetNumberOfCells()

def add_underbody_components(renderer,components):
    colors={"subframe":(0.72,0.22,0.16),"steering":(0.27,0.34,0.43),"suspension":(0.88,0.32,0.15),
            "under_cover":(0.10,0.52,0.72),"exhaust_pipe":(0.64,0.66,0.68),
            "exhaust_canister":(0.79,0.48,0.13),"heat_shield":(0.87,0.66,0.28)}
    actors=[]
    for c in components:
        col=colors.get(c["kind"],(0.5,0.5,0.5))
        if c["shape"]=="box":
            b=c["bounds"]; src=vtk.vtkCubeSource(); src.SetBounds(*b)
        elif c["shape"]=="ellipsoid":
            src=vtk.vtkSphereSource(); src.SetRadius(1); src.SetThetaResolution(28); src.SetPhiResolution(18)
            trans=vtk.vtkTransform(); trans.PostMultiply(); trans.Scale(*c["radii"]); trans.Translate(*c["center"])
            tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(trans); tf.SetInputConnection(src.GetOutputPort()); src=tf
        elif c["shape"]=="tube":
            pts=vtk.vtkPoints()
            for point in c["centerline"]: pts.InsertNextPoint(*point)
            line=vtk.vtkPolyLine(); line.GetPointIds().SetNumberOfIds(len(c["centerline"]))
            for i in range(len(c["centerline"])): line.GetPointIds().SetId(i,i)
            cells=vtk.vtkCellArray(); cells.InsertNextCell(line)
            pd=vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetLines(cells)
            tf=vtk.vtkTubeFilter(); tf.SetInputData(pd); tf.SetRadius(c["radius_mm"]); tf.SetNumberOfSides(16); tf.CappingOn(); src=tf
        else: continue
        mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(src.GetOutputPort())
        actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(c["id"])
        actor.GetProperty().SetColor(*col); actor.GetProperty().SetOpacity(0.65 if c["kind"] not in ("under_cover","heat_shield") else 0.36)
        renderer.AddActor(actor); actors.append(actor)
    return actors

# Build isolated retracted unit.
PARTS.clear()
win,renderer=get_renderer((1400,980))
mesh=[]
add_robot(renderer,"Compact_v2",0.0,False,mesh)
camera(renderer,"iso",(0,0,55),620)
save_scene(win,RENDER_DIR/"parking_robot_compact_v2_iso.png")
export_gltf(win,EXPORT_DIR/"parking_robot_compact_v2_retracted.gltf")
unit_point_count,unit_cell_count=export_stl(mesh,EXPORT_DIR/"parking_robot_compact_v2_retracted.stl")
win.Finalize()
retracted_parts=list(PARTS)
actual_bounds=[
    min(p["bounds"][0] for p in retracted_parts), max(p["bounds"][1] for p in retracted_parts),
    min(p["bounds"][2] for p in retracted_parts), max(p["bounds"][3] for p in retracted_parts),
    min(p["bounds"][4] for p in retracted_parts), max(p["bounds"][5] for p in retracted_parts)
]
actual_envelope={
    "length_x":round(actual_bounds[1]-actual_bounds[0],3),
    "width_y":round(actual_bounds[3]-actual_bounds[2],3),
    "height_z":round(actual_bounds[5]-actual_bounds[4],3),
    "bounds":[round(v,3) for v in actual_bounds]
}
assert actual_envelope["length_x"]==620.0 and actual_envelope["width_y"]==384.0 and actual_envelope["height_z"]==90.0, actual_envelope

# Inspect internal AABB overlaps. Expected overlaps are limited to structural
# joints, embedded modules and shaft/hub/arm connections.
def expected_joint_pair(a,b):
    # Normalize generated actor prefixes so matching rules remain independent
    # of front/rear/unit naming.
    pair={x.split("Compact_v2_",1)[-1] for x in (a,b)}
    patterns=[
        ("side_rail_","power_module_"),
        ("side_rail_","end_cross_tie_"),
        ("side_rail_","wheel_drive_axle_"),
        ("side_rail_","arm_hinge_mount_"),
        ("arm_hinge_mount_","arm_hinge_"),
        ("drive_wheel_","wheel_hub_"),
        ("drive_wheel_","wheel_drive_axle_"),
        ("arm_hinge_","folded_swing_arm_"),
        ("folded_swing_arm_","folded_telescope_"),
        ("folded_telescope_","stowed_lift_pad_"),
    ]
    return any(any(x.startswith(pa) for x in pair) and any(x.startswith(pb) for x in pair)
               for pa,pb in patterns)

self_overlaps=[]
for i,a in enumerate(retracted_parts):
    for b in retracted_parts[i+1:]:
        ba,bb=a["bounds"],b["bounds"]
        overlap=[
            min(ba[1],bb[1])-max(ba[0],bb[0]),
            min(ba[3],bb[3])-max(ba[2],bb[2]),
            min(ba[5],bb[5])-max(ba[4],bb[4])
        ]
        if min(overlap)>0.01:
            self_overlaps.append({
                "part_a":a["id"],"part_b":b["id"],
                "overlap_xyz_mm":[round(v,2) for v in overlap],
                "classification":"expected_joint_or_embedded_module" if expected_joint_pair(a["id"],b["id"]) else "unclassified"
            })
unexpected_self_overlaps=[x for x in self_overlaps if x["classification"]=="unclassified"]

# Top and side views.
for view in ("top","side"):
    PARTS.clear(); w,r=get_renderer((1400,900)); m=[]
    add_robot(r,"Compact_v2",0.0,False,m)
    camera(r,view,(0,0,50),430)
    save_scene(w,RENDER_DIR/f"parking_robot_compact_v2_{view}.png")
    w.Finalize()

# Deployed arms plus tires.
PARTS.clear()
w,r=get_renderer((1500,1000)); deployed_mesh=[]
add_robot(r,"Compact_v2_deployed",0.0,True,deployed_mesh,include_tires=True)
camera(r,"iso",(0,0,250),1050)
save_scene(w,RENDER_DIR/"parking_robot_compact_v2_deployed_iso.png")
export_gltf(w,EXPORT_DIR/"parking_robot_compact_v2_deployed.gltf")
w.Finalize()
deployed_parts=list(PARTS)

# Full reference vehicle + two compact robots in retracted state.
PARTS.clear()
sys_win,sys_renderer=get_renderer((1600,1100))
imp=vtk.vtkGLTFImporter(); imp.SetFileName(str(VEHICLE)); imp.SetRenderWindow(sys_win); imp.Update()
sys_renderer=imp.GetRenderer()
sys_renderer.SetBackground(0.94,0.96,0.98); sys_renderer.SetBackground2(0.78,0.85,0.90); sys_renderer.GradientBackgroundOn()
actors=imp.GetImportedActors(); actors.InitTraversal()
for _ in range(actors.GetNumberOfItems()):
    a=actors.GetNextActor(); a.GetProperty().SetOpacity(0.18); a.GetProperty().SetAmbient(0.42)
lamp=vtk.vtkLight(); lamp.SetLightTypeToSceneLight(); lamp.SetPosition(4800,-5600,6700); lamp.SetFocalPoint(0,0,100); lamp.SetIntensity(0.95); sys_renderer.AddLight(lamp)
system_parts=[]
add_robot(sys_renderer,"Front_compact_v2",AXLE_X["front"],system_parts)
add_robot(sys_renderer,"Rear_compact_v2",AXLE_X["rear"],system_parts)
sys_cam=sys_renderer.GetActiveCamera(); sys_cam.ParallelProjectionOn(); sys_cam.SetFocalPoint(0,0,680); sys_cam.SetPosition(5600,-7200,8800); sys_cam.SetViewUp(0,0,1); sys_cam.SetParallelScale(3500)
sys_renderer.ResetCameraClippingRange()
save_scene(sys_win,RENDER_DIR/"vehicle_parking_robot_compact_v2_system.png")
export_gltf(sys_win,EXPORT_DIR/"vehicle_parking_robot_compact_v2_system.gltf")
sys_win.Finalize()

# Collision screening using the separate solid AABBs (not one large outer box).
under=json.loads(UNDERBODY_REPORT.read_text(encoding="utf-8"))
vehicle_components=list(under["component_models"])
# Add mutually exclusive rear-cat canister and both connecting pipes to conservative union.
optional=[
 {"id":"rear_catalytic_converter_option","kind":"exhaust_canister","shape":"ellipsoid","center":[-1110,0,230],"radii":[140,72,55]},
 {"id":"center_pipe_to_rear_cat_option","kind":"exhaust_pipe","shape":"tube","centerline":[[-790,65,176],[-900,42,180],[-980,18,180]],"radius_mm":26},
 {"id":"rear_cat_to_rear_muffler_pipe_option","kind":"exhaust_pipe","shape":"tube","centerline":[[-1240,-18,180],[-1340,-24,176],[-1430,-25,174]],"radius_mm":26}
]
vehicle_components += optional

def component_bounds(c):
    if c["shape"]=="box": return list(c["bounds"])
    if c["shape"]=="ellipsoid":
        x,y,z=c["center"]; rx,ry,rz=c["radii"]; return [x-rx,x+rx,y-ry,y+ry,z-rz,z+rz]
    pts=c["centerline"]; radius=c["radius_mm"]
    return [min(p[0] for p in pts)-radius,max(p[0] for p in pts)+radius,
            min(p[1] for p in pts)-radius,max(p[1] for p in pts)+radius,
            min(p[2] for p in pts)-radius,max(p[2] for p in pts)+radius]

def intersect_xy(a,b):
    return a[0]<=b[1] and b[0]<=a[1] and a[2]<=b[3] and b[2]<=a[3]

def intersect_3d(a,b):
    return intersect_xy(a,b) and a[4]<=b[5] and b[4]<=a[5]

def translate_box(b,x):
    return [b[0]+x,b[1]+x,b[2],b[3],b[4],b[5]]

def check_robot(robot_parts,origin_x):
    robot_boxes=[(p["id"],translate_box(p["bounds"],origin_x)) for p in robot_parts]
    by_vehicle=defaultdict(list)
    pair_hits=[]
    for vc in vehicle_components:
        vb=component_bounds(vc)
        for rid,rb in robot_boxes:
            if intersect_xy(rb,vb):
                gap=vb[4]-rb[5]
                row={"robot_part":rid,"vehicle_component":vc["id"],
                     "component_z_min_mm":round(vb[4],2),
                     "robot_part_z_max_mm":round(rb[5],2),
                     "vertical_aabb_gap_mm":round(gap,2),
                     "aabb_intersection_3d":bool(intersect_3d(rb,vb))}
                by_vehicle[vc["id"]].append(row); pair_hits.append(row)
    unique=[]
    for cid,rows in by_vehicle.items():
        minrow=min(rows,key=lambda x:x["vertical_aabb_gap_mm"])
        unique.append({"component_id":cid,"robot_parts_overlapping_xy":len(rows),
                       "minimum_vertical_aabb_gap_mm":minrow["vertical_aabb_gap_mm"],
                       "critical_robot_part":minrow["robot_part"],
                       "aabb_intersection_count":sum(x["aabb_intersection_3d"] for x in rows)})
    unique.sort(key=lambda x:(x["minimum_vertical_aabb_gap_mm"],x["component_id"]))
    return {
      "robot_origin_x_mm":origin_x,
      "robot_solid_part_count":len(robot_boxes),
      "unique_vehicle_components_with_plan_overlap":len(unique),
      "solid_pair_plan_overlaps":len(pair_hits),
      "aabb_intersection_pair_count":sum(x["aabb_intersection_3d"] for x in pair_hits),
      "minimum_vertical_aabb_gap_mm":min([x["minimum_vertical_aabb_gap_mm"] for x in unique],default=None),
      "critical_components":unique[:10],
      "all_component_overlaps":unique
    }

# Old v1 coarse envelope, same underbody list.
def check_old(origin_x):
    old=[origin_x-450,origin_x+450,-230,230,0,110]
    hits=[]
    for vc in vehicle_components:
        b=component_bounds(vc)
        if intersect_xy(old,b):
            hits.append({"component_id":vc["id"],"vertical_gap_mm":round(b[4]-110,2),
                         "aabb_intersection_3d":bool(intersect_3d(old,b))})
    hits.sort(key=lambda x:x["vertical_gap_mm"])
    return {"robot_envelope_mm":[900,460,110],"unique_vehicle_components_with_plan_overlap":len(hits),
            "aabb_intersection_count":sum(x["aabb_intersection_3d"] for x in hits),
            "minimum_vertical_aabb_gap_mm":min([x["vertical_gap_mm"] for x in hits],default=None),
            "overlaps":hits}

collision={}
for axle,x in AXLE_X.items():
    collision[axle]={
      "old_v1_coarse_envelope":check_old(x),
      "compact_v2_solid_parts":check_robot(retracted_parts,x)
    }

# Entry path along vehicle X axis; keep robot fixed orientation and translate its
# AABBs from outside the car to the target axle station.
def path_check(origin_start,origin_end):
    swept=[min(origin_start,origin_end)-310,max(origin_start,origin_end)+310,-192,192,0,90]
    hits=[]
    for vc in vehicle_components:
        vb=component_bounds(vc)
        if intersect_xy(swept,vb):
            hits.append({"component_id":vc["id"],"vertical_gap_mm":round(vb[4]-90,2),
                         "aabb_intersection_3d":bool(intersect_3d(swept,vb))})
    hits.sort(key=lambda x:x["vertical_gap_mm"])
    return {"swept_path_bounds_mm":swept,"unique_vehicle_components_with_plan_overlap":len(hits),
            "aabb_intersection_count":sum(x["aabb_intersection_3d"] for x in hits),
            "minimum_vertical_aabb_gap_mm":min([x["vertical_gap_mm"] for x in hits],default=None),
            "overlaps":hits}

paths={
 "front":path_check(2800.0,AXLE_X["front"]),
 "rear":path_check(-2800.0,AXLE_X["rear"])
}

# Mechanical envelope / arm reach checks.
inner_front=TRACK_FRONT/2-TIRE_WIDTH/2
inner_rear=TRACK_REAR/2-TIRE_WIDTH/2
arm_reach_front=inner_front-155.0
arm_reach_rear=inner_rear-155.0
new_report={
 "schema_version":"1.0",
 "configuration":"compact_split_frame_v2",
 "vehicle_reference":"2025 Hyundai Elantra SE 2.0L; global minimum clearance reference only",
 "robot_quantity_per_vehicle":2,
 "robot_parameters":P,
 "measured_retracted_envelope_mm":actual_envelope,
 "self_intersection_screening":{
    "method":"positive-volume pairwise AABB overlap among individual robot part bounds; this is not an exact mesh Boolean test",
    "expected_joint_or_embedded_module_pairs":sum(x["classification"]=="expected_joint_or_embedded_module" for x in self_overlaps),
    "unclassified_aabb_overlap_pairs":len(unexpected_self_overlaps),
    "unclassified_pairs":unexpected_self_overlaps,
    "all_positive_volume_aabb_overlap_pairs":self_overlaps
 },
 "comparison_to_v1":{
    "v1_envelope_mm":[900,460,110],
    "v2_envelope_mm":[actual_envelope["length_x"],actual_envelope["width_y"],actual_envelope["height_z"]],
    "length_reduction_percent":round((1-620/900)*100,2),
    "width_reduction_percent":round((1-384/460)*100,2),
    "height_reduction_percent":round((1-90/110)*100,2),
    "raw_global_clearance_margin_v1_mm":round(MIN_GROUND_CLEARANCE-110,2),
    "raw_global_clearance_margin_v2_mm":round(MIN_GROUND_CLEARANCE-90,2),
    "raw_margin_gain_mm":20.0
 },
 "open_central_tunnel":{"width_mm":216.0,"rail_inner_edges_y_mm":[-108.0,108.0],
                        "purpose":"leave central longitudinal path for exhaust and centre-floor components"},
 "tire_contact_geometry":{
    "front_track_mm":TRACK_FRONT,"rear_track_mm":TRACK_REAR,"tire_width_mm":TIRE_WIDTH,
    "front_inner_sidewall_y_mm":round(inner_front,2),"rear_inner_sidewall_y_mm":round(inner_rear,2),
    "arm_base_y_mm":120.0,"required_front_lateral_reach_mm":round(arm_reach_front,2),
    "required_rear_lateral_reach_mm":round(arm_reach_rear,2),
    "nominal_contact_z_mm":76.0,
    "sidewall_contact_x_offset_mm":round(math.sqrt(TIRE_RADIUS**2-(TIRE_RADIUS-76.0)**2),2),
    "design_note":"arm-pivot x position should match the lower sidewall contact patch; v2 uses ±208 mm as a first approximation"
 },
 "underbody_component_screening":collision,
 "entry_path_screening":paths,
 "limitations":[
    "All underbody component XYZ positions and sections remain assumptions from the existing concept scene.",
    "Published Hyundai 139.7 mm minimum ground clearance is a global figure and is not a local free-corridor map.",
    "AABB tests are conservative rectangular approximations; zero AABB intersections under assumptions is not proof of real clearance.",
    "90 mm wheels are smaller than v1's 110 mm wheels and may reduce threshold/joint crossing and load capacity; floor tolerance and wheel sizing require study.",
    "The 4 deployed sidewall pads and their contact heights are conceptual; tire deformation, sidewall strength and lift-force distribution are not validated.",
    "No mass, acceleration, braking, structural stress, fatigue, motor torque, battery thermal or stability design has been completed.",
    "The exact 2025 SE exhaust variant remains VIN/emissions dependent; the conservative union was used in this screen."
 ],
 "outputs":{
    "retracted_gltf":"cad/exports/robot/parking_robot_compact_v2_retracted.gltf",
    "retracted_stl":"cad/exports/robot/parking_robot_compact_v2_retracted.stl",
    "deployed_gltf":"cad/exports/robot/parking_robot_compact_v2_deployed.gltf",
    "system_gltf":"cad/assemblies/vehicle-robot/vehicle_parking_robot_compact_v2_system.gltf",
    "render_iso":"assets/renders/parking_robot_compact_v2_iso.png",
    "render_top":"assets/renders/parking_robot_compact_v2_top.png",
    "render_side":"assets/renders/parking_robot_compact_v2_side.png",
    "render_deployed":"assets/renders/parking_robot_compact_v2_deployed_iso.png",
    "render_system":"assets/renders/vehicle_parking_robot_compact_v2_system.png"
 }
}
if unexpected_self_overlaps:
    raise RuntimeError("Unclassified internal AABB overlaps: " + json.dumps(unexpected_self_overlaps,ensure_ascii=False))
(REPORT_DIR/"robot_compact_v2_validation.json").write_text(json.dumps(new_report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

with (REPORT_DIR/"data"/"robot_compact_v2_clearance_pairs.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["axle","version","vehicle_component","robot_parts_overlapping_xy","minimum_vertical_aabb_gap_mm","aabb_intersection_count"])
    for axle,entry in collision.items():
        for version in ["old_v1_coarse_envelope","compact_v2_solid_parts"]:
            val=entry[version]
            if version=="old_v1_coarse_envelope":
                for c in val["overlaps"]:
                    w.writerow([axle,version,c["component_id"],1,c["vertical_gap_mm"],int(c["aabb_intersection_3d"])])
            else:
                for c in val["all_component_overlaps"]:
                    w.writerow([axle,version,c["component_id"],c["robot_parts_overlapping_xy"],c["minimum_vertical_aabb_gap_mm"],c["aabb_intersection_count"]])

# Clearance view: all underbody zones (including both exhaust alternatives) and
# two compact robots, rendered with the vehicle outline lightly in the background.
sys2,ren2=get_renderer((1600,1100))
imp=vtk.vtkGLTFImporter(); imp.SetFileName(str(VEHICLE)); imp.SetRenderWindow(sys2); imp.Update()
ren2=imp.GetRenderer(); ren2.SetBackground(0.94,0.96,0.98); ren2.SetBackground2(0.78,0.85,0.90); ren2.GradientBackgroundOn()
ca=imp.GetImportedActors(); ca.InitTraversal()
for _ in range(ca.GetNumberOfItems()):
    a=ca.GetNextActor(); a.GetProperty().SetOpacity(0.14)
lamp=vtk.vtkLight(); lamp.SetLightTypeToSceneLight(); lamp.SetPosition(4800,-5600,6700); lamp.SetFocalPoint(0,0,100); lamp.SetIntensity(0.95); ren2.AddLight(lamp)
for c in vehicle_components:
    if c["shape"]=="box":
        b=c["bounds"]; src=vtk.vtkCubeSource(); src.SetBounds(*b)
    elif c["shape"]=="ellipsoid":
        src=vtk.vtkSphereSource(); src.SetRadius(1); src.SetThetaResolution(24); src.SetPhiResolution(16)
        tr=vtk.vtkTransform(); tr.PostMultiply(); tr.Scale(*c["radii"]); tr.Translate(*c["center"])
        tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr); tf.SetInputConnection(src.GetOutputPort()); src=tf
    else:
        pts=vtk.vtkPoints()
        for point in c["centerline"]: pts.InsertNextPoint(*point)
        line=vtk.vtkPolyLine(); line.GetPointIds().SetNumberOfIds(len(c["centerline"]))
        for i in range(len(c["centerline"])): line.GetPointIds().SetId(i,i)
        cells=vtk.vtkCellArray(); cells.InsertNextCell(line)
        pd=vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetLines(cells)
        tf=vtk.vtkTubeFilter(); tf.SetInputData(pd); tf.SetRadius(c["radius_mm"]); tf.SetNumberOfSides(16); tf.CappingOn(); src=tf
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(src.GetOutputPort())
    a=vtk.vtkActor(); a.SetMapper(mapper); a.SetObjectName("OB_"+c["id"])
    if c["kind"]=="exhaust_canister" and c["id"]=="rear_catalytic_converter_option": a.GetProperty().SetColor(0.82,0.12,0.48)
    elif c["kind"]=="exhaust_pipe": a.GetProperty().SetColor(0.68,0.69,0.70)
    elif c["kind"] in ("subframe","suspension","steering"): a.GetProperty().SetColor(0.78,0.24,0.15)
    else: a.GetProperty().SetColor(0.12,0.52,0.72)
    a.GetProperty().SetOpacity(0.42)
    ren2.AddActor(a)
sys_parts=[]
add_robot(ren2,"Front_compact_v2",AXLE_X["front"],False,sys_parts)
add_robot(ren2,"Rear_compact_v2",AXLE_X["rear"],False,sys_parts)
cam=ren2.GetActiveCamera(); cam.ParallelProjectionOn(); cam.SetFocalPoint(0,0,300); cam.SetPosition(5600,-7200,8800); cam.SetViewUp(0,0,1); cam.SetParallelScale(3500)
ren2.ResetCameraClippingRange()
save_scene(sys2,RENDER_DIR/"vehicle_parking_robot_compact_v2_clearance.png")
export_gltf(sys2,EXPORT_DIR/"vehicle_parking_robot_compact_v2_clearance.gltf")
sys2.Finalize()

print(json.dumps({
 "v1":new_report["comparison_to_v1"],
 "front_old":collision["front"]["old_v1_coarse_envelope"]["unique_vehicle_components_with_plan_overlap"],
 "front_v2":collision["front"]["compact_v2_solid_parts"]["unique_vehicle_components_with_plan_overlap"],
 "front_v2_min_gap":collision["front"]["compact_v2_solid_parts"]["minimum_vertical_aabb_gap_mm"],
 "rear_old":collision["rear"]["old_v1_coarse_envelope"]["unique_vehicle_components_with_plan_overlap"],
 "rear_v2":collision["rear"]["compact_v2_solid_parts"]["unique_vehicle_components_with_plan_overlap"],
 "rear_v2_min_gap":collision["rear"]["compact_v2_solid_parts"]["minimum_vertical_aabb_gap_mm"],
 "front_global_margin_mm":49.7,
 "files":new_report["outputs"]
},indent=2))
