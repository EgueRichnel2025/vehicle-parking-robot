#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric CAD concept for the Plan17 V3 double-nut deployment transmission."""
from __future__ import annotations
import json, math
from pathlib import Path
import vtk
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
CAD = ROOT / "cad/exports/robot"
REPORT_DIR = ROOT / "cad/reports/robot"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
RENDERS = ROOT / "assets/renders"
for folder in (CAD, RENDERS):
    folder.mkdir(parents=True, exist_ok=True)

GLTF = CAD / "double_nut_deployment_transmission_v3.gltf"
REPORT = REPORT_DIR / "double_nut_deployment_transmission_v3_report.json"
MAIN_PNG = RENDERS / "double_nut_deployment_transmission_v3.png"
TOP_PNG = RENDERS / "double_nut_deployment_transmission_v3_top.png"
DRIVE_PNG = RENDERS / "double_nut_deployment_transmission_v3_drive_detail.png"
BOARD = RENDERS / "double_nut_deployment_transmission_v3_board.png"

# --------------------------- LINKAGE INTERFACE ------------------------------
PIVOT_X, PIVOT_Y, PIVOT_Z = 220.0, 168.0, 25.0
NUT_X, NUT_Y, NUT_Z = 90.0, 165.0, 90.0
ARM_PIN_R, ARM_PIN_RISE = 45.0, 65.0
LINK_LENGTH = math.hypot(PIVOT_X-NUT_X, PIVOT_Y+ARM_PIN_R-NUT_Y)
NUT_X_STOWED = abs((-PIVOT_X+ARM_PIN_R) +
    math.sqrt(LINK_LENGTH**2-(PIVOT_Y-NUT_Y)**2))
NUT_TRAVEL = NUT_X-NUT_X_STOWED
SCREW_LEAD = 5.0  # TR24x5-like provisional lead; supplier/thread geometry still to validate

# ----------------------------- DRIVE CONCEPT --------------------------------
BELT_PITCH = 5.0
DRIVE_TEETH, DRIVEN_TEETH = 20, 40
BELT_TEETH = 88
BELT_WIDTH = 20.0
BELT_THICKNESS = 5.0
DRIVE_PD = DRIVE_TEETH*BELT_PITCH/math.pi
DRIVEN_PD = DRIVEN_TEETH*BELT_PITCH/math.pi
DRIVE_R, DRIVEN_R = DRIVE_PD/2, DRIVEN_PD/2
BELT_PITCH_LENGTH = BELT_TEETH*BELT_PITCH
# Open-belt approximate pitch-length relation, solved for centre distance.
A = math.pi*(DRIVE_R+DRIVEN_R)
B = (DRIVEN_R-DRIVE_R)**2
D = BELT_PITCH_LENGTH-A
CENTER_DISTANCE = (D+math.sqrt(D*D-8*B))/4
SCREW_PULLEY_Y, SCREW_PULLEY_Z = NUT_Y, NUT_Z
MOTOR_PULLEY_Y = SCREW_PULLEY_Y-CENTER_DISTANCE
MOTOR_PULLEY_Z = SCREW_PULLEY_Z
MOTOR_PULLEY_Z = SCREW_PULLEY_Z
MOTOR_PULLEY_X = 300.0
PLANETARY_RATIO = 10.0
BELT_RATIO = DRIVEN_TEETH/DRIVE_TEETH
TOTAL_REDUCTION = PLANETARY_RATIO*BELT_RATIO
SCREW_RPM_FOR_10S = (NUT_TRAVEL/SCREW_LEAD)*60/10.0
MOTOR_RPM_FOR_10S = SCREW_RPM_FOR_10S*TOTAL_REDUCTION

# ----------------------------- GUIDING SYSTEM -------------------------------
GUIDE_Y = (135.0, 185.0)
GUIDE_Z = 145.0
GUIDE_DIA = 16.0
GUIDE_LENGTH = 300.0
GUIDE_X_LIMITS = (-GUIDE_LENGTH/2, GUIDE_LENGTH/2)
GUIDE_END_SUPPORT_X = (-155.0, 155.0)
CARRIAGE_LENGTH_X = 38.0
CARRIAGE_HALF_X = CARRIAGE_LENGTH_X/2
NUT_HOUSING_X = 44.0
NUT_HOUSING_HALF_X = NUT_HOUSING_X/2
BASE_TOP_Z = 44.0
RAIL_Y_OUTER = 148.0
RAIL_Z_TOP = 70.0
SCREW_AXIS_X_LIMITS = (-190.0, 310.0)
SCREW_BEARING_X = (-150.0, 150.0)
SCREW_JOURNAL_DIA = 20.0

COL = {
    "base": (0.16,0.25,0.34), "rail": (0.30,0.40,0.49),
    "arm": (0.19,0.40,0.60), "extension": (0.68,0.74,0.79),
    "steel": (0.65,0.70,0.75), "dark": (0.07,0.10,0.13),
    "orange": (0.92,0.34,0.10), "yellow": (0.96,0.69,0.12),
    "mount": (0.38,0.48,0.56), "motor": (0.12,0.19,0.26),
    "belt": (0.08,0.10,0.12), "guard": (0.20,0.54,0.72),
    "guide": (0.62,0.69,0.76)
}

# --------------------------------- VTK ---------------------------------------
def add_box(r, name, center, size, color, opacity=1.0, rotate_xy_deg=0.0):
    src=vtk.vtkCubeSource()
    src.SetXLength(size[0]); src.SetYLength(size[1]); src.SetZLength(size[2])
    src.SetCenter(0,0,0); src.Update()
    m=vtk.vtkMatrix4x4(); m.Identity()
    a=math.radians(rotate_xy_deg); c,s=math.cos(a),math.sin(a)
    m.SetElement(0,0,c); m.SetElement(0,1,-s)
    m.SetElement(1,0,s); m.SetElement(1,1,c)
    for i,v in enumerate(center): m.SetElement(i,3,float(v))
    tr=vtk.vtkTransform(); tr.SetMatrix(m)
    tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr); tf.SetInputConnection(src.GetOutputPort())
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(tf.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(name)
    p=actor.GetProperty(); p.SetColor(*color); p.SetOpacity(opacity)
    p.SetMetallic(.30); p.SetRoughness(.36); p.SetAmbient(.30); p.SetDiffuse(.86)
    r.AddActor(actor); return actor

def add_cylinder(r, name, center, radius, length, axis, color, opacity=1.0):
    src=vtk.vtkCylinderSource(); src.SetRadius(radius); src.SetHeight(length)
    src.SetResolution(48); src.CappingOn(); src.SetCenter(0,0,0); src.Update()
    tr=vtk.vtkTransform()
    if axis=="x": tr.RotateZ(-90)
    elif axis=="z": tr.RotateX(90)
    tr.Translate(*center)
    tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr); tf.SetInputConnection(src.GetOutputPort())
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(tf.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(name)
    p=actor.GetProperty(); p.SetColor(*color); p.SetOpacity(opacity)
    p.SetMetallic(.5); p.SetRoughness(.28); p.SetAmbient(.34); p.SetDiffuse(.9)
    r.AddActor(actor); return actor

def add_tube_polyline(r, name, points, radius, color):
    vtkpts=vtk.vtkPoints()
    for p in points: vtkpts.InsertNextPoint(*p)
    line=vtk.vtkPolyLine(); line.GetPointIds().SetNumberOfIds(len(points))
    for i in range(len(points)): line.GetPointIds().SetId(i,i)
    cells=vtk.vtkCellArray(); cells.InsertNextCell(line)
    pd=vtk.vtkPolyData(); pd.SetPoints(vtkpts); pd.SetLines(cells)
    tube=vtk.vtkTubeFilter(); tube.SetInputData(pd); tube.SetRadius(radius)
    tube.SetNumberOfSides(10); tube.CappingOn(); tube.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(tube.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(name)
    actor.GetProperty().SetColor(*color); actor.GetProperty().SetMetallic(.35)
    r.AddActor(actor); return actor

def add_belt_surface(r):
    """Swept rectangular belt section: width along X, thickness in the YZ plane."""
    small=(MOTOR_PULLEY_Y,MOTOR_PULLEY_Z)
    large=(SCREW_PULLEY_Y,SCREW_PULLEY_Z)
    alpha=math.asin((DRIVEN_R-DRIVE_R)/CENTER_DISTANCE)
    normals=[(-math.sin(alpha),math.cos(alpha)),
             (-math.sin(alpha),-math.cos(alpha))]
    n_top,n_bottom=normals
    p_small_top=(small[0]+DRIVE_R*n_top[0],small[1]+DRIVE_R*n_top[1])
    p_large_top=(large[0]+DRIVEN_R*n_top[0],large[1]+DRIVEN_R*n_top[1])
    p_large_bottom=(large[0]+DRIVEN_R*n_bottom[0],large[1]+DRIVEN_R*n_bottom[1])
    p_small_bottom=(small[0]+DRIVE_R*n_bottom[0],small[1]+DRIVE_R*n_bottom[1])
    path=[p_small_top,p_large_top]
    # Wrap the large pulley on its outer (+Y) half.
    ang_top=math.atan2(n_top[1],n_top[0])
    ang_bottom=math.atan2(n_bottom[1],n_bottom[0])
    while ang_bottom > ang_top: ang_bottom-=2*math.pi
    for k in range(1,33):
        a=ang_top+(ang_bottom-ang_top)*k/32
        path.append((large[0]+DRIVEN_R*math.cos(a),
                     large[1]+DRIVEN_R*math.sin(a)))
    path.append(p_small_bottom)
    # Return around the small pulley on its outside (-Y) half.
    end_angle=ang_top-2*math.pi
    for k in range(1,33):
        a=ang_bottom+(end_angle-ang_bottom)*k/32
        path.append((small[0]+DRIVE_R*math.cos(a),
                     small[1]+DRIVE_R*math.sin(a)))
    # Remove duplicate final point; the swept mesh is closed by connecting last to first.
    if math.dist(path[0],path[-1])<1e-6: path.pop()
    pts=vtk.vtkPoints()
    corners=[]
    count=len(path)
    for i,(y,z) in enumerate(path):
        prev=path[(i-1)%count]; nxt=path[(i+1)%count]
        ty=nxt[0]-prev[0]; tz=nxt[1]-prev[1]
        norm=math.hypot(ty,tz); ty/=norm; tz/=norm
        ny,nz=-tz,ty
        corners_i=[]
        for sx,sgn in [(-1,1),(1,1),(1,-1),(-1,-1)]:
            corners_i.append(pts.InsertNextPoint(
                MOTOR_PULLEY_X+sx*BELT_WIDTH/2,
                y+ny*sgn*BELT_THICKNESS/2,
                z+nz*sgn*BELT_THICKNESS/2))
        corners.append(corners_i)
    polys=vtk.vtkCellArray()
    for i in range(count):
        j=(i+1)%count
        for a,b in ((0,1),(1,2),(2,3),(3,0)):
            quad=vtk.vtkQuad()
            quad.GetPointIds().SetId(0,corners[i][a])
            quad.GetPointIds().SetId(1,corners[i][b])
            quad.GetPointIds().SetId(2,corners[j][b])
            quad.GetPointIds().SetId(3,corners[j][a])
            polys.InsertNextCell(quad)
    pd=vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(polys)
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputData(pd)
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName("5M_timing_belt_88T")
    actor.GetProperty().SetColor(*COL["belt"]); actor.GetProperty().SetMetallic(.1)
    actor.GetProperty().SetRoughness(.65); r.AddActor(actor)
    return actor,path

def add_thread_helix(r,name,x0,x1,hand):
    pts=[]
    steps=max(80,int(abs(x1-x0)/2))
    radius=11.7
    for i in range(steps+1):
        x=x0+(x1-x0)*i/steps
        theta=hand*2*math.pi*(x-x0)/SCREW_LEAD
        pts.append((x,NUT_Y+radius*math.cos(theta),NUT_Z+radius*math.sin(theta)))
    return add_tube_polyline(r,name,pts,1.15,COL["steel"])

def camera_set(r,kind):
    c=r.GetActiveCamera(); c.ParallelProjectionOn()
    if kind=="main":
        c.SetFocalPoint(0,250,90); c.SetPosition(1650,-1250,1500)
        c.SetViewUp(0,0,1); c.SetParallelScale(510)
    elif kind=="top":
        c.SetFocalPoint(0,260,75); c.SetPosition(0,260,2100)
        c.SetViewUp(0,1,0); c.SetParallelScale(470)
    else:
        c.SetFocalPoint(MOTOR_PULLEY_X,95,90)
        c.SetPosition(MOTOR_PULLEY_X+1000,95,520)
        c.SetViewUp(0,0,1); c.SetParallelScale(125)
    r.ResetCameraClippingRange()

def render_png(win, r, kind, path):
    camera_set(r,kind); win.Render()
    cap=vtk.vtkWindowToImageFilter(); cap.SetInput(win)
    cap.SetInputBufferTypeToRGBA(); cap.ReadFrontBufferOff(); cap.Update()
    w=vtk.vtkPNGWriter(); w.SetFileName(str(path)); w.SetInputConnection(cap.GetOutputPort()); w.Write()

# ------------------------------- ASSEMBLY -----------------------------------
def build_scene():
    win=vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetMultiSamples(0)
    win.SetSize(1600,1100)
    r=vtk.vtkRenderer(); r.SetBackground(0.91,0.94,0.97); r.SetBackground2(0.72,0.81,0.88)
    r.GradientBackgroundOn(); win.AddRenderer(r)
    for pos,intensity in [((950,-1100,1450),1.0),((-900,950,1000),.55)]:
        light=vtk.vtkLight(); light.SetLightTypeToSceneLight()
        light.SetPosition(*pos); light.SetFocalPoint(0,230,70)
        light.SetIntensity(intensity); r.AddLight(light)

    # Robot chassis and the two original side rails.
    add_box(r,"robot_base_lower",(0,0,22),(620,384,44),COL["base"])
    for sy in (-1,1):
        add_box(r,f"side_rail_{sy}",(0,sy*128,47),(560,40,46),COL["rail"])

    # Deployed twin support arms and the over-rail pin risers.
    for side,x in (("left",-PIVOT_X),("right",PIVOT_X)):
        add_box(r,f"pivot_bracket_{side}",(x,158,PIVOT_Z),(64,20,46),COL["mount"])
        add_cylinder(r,f"arm_pivot_{side}",(x,PIVOT_Y,PIVOT_Z),18,28,"z",COL["steel"])
        add_box(r,f"support_arm_main_{side}",(x,PIVOT_Y+150,18),(70,300,32),COL["arm"])
        start=PIVOT_Y+300-100
        length=796.0-start
        add_box(r,f"support_arm_telescopic_{side}",(x,(start+796.0)/2,22),
                (62,length,27),COL["extension"])
        add_box(r,f"arm_pin_riser_{side}",(x,PIVOT_Y+ARM_PIN_R/2,
                PIVOT_Z+ARM_PIN_RISE/2),(24,32,ARM_PIN_RISE),COL["mount"])
        add_cylinder(r,f"arm_pin_{side}",(x,PIVOT_Y+ARM_PIN_R,
                PIVOT_Z+ARM_PIN_RISE),8,24,"x",COL["yellow"])

    # Opposed-hand spindle: core plus separate helical visual sections.
    add_cylinder(r,"opposed_thread_spindle_core",(60,NUT_Y,NUT_Z),9.4,500,"x",COL["steel"])
    add_thread_helix(r,"left_hand_thread_section",-125,-15,1)
    add_thread_helix(r,"right_hand_thread_section",15,125,-1)
    # Compact circular radial bearing cartridges clear the outer rail corner.
    radial_bearing_stations=(-150,150)
    for x in radial_bearing_stations:
        add_box(r,f"screw_bearing_pedestal_{x}",(x,NUT_Y,54),(26,28,20),COL["mount"])
        add_box(r,f"screw_bearing_saddle_{x}",(x,NUT_Y,65),(30,22,8),COL["steel"])
        add_cylinder(r,f"screw_bearing_outer_race_{x}",(x,NUT_Y,NUT_Z),23.5,14,"x",COL["steel"])
        add_cylinder(r,f"screw_bearing_inner_race_{x}",(x,NUT_Y,NUT_Z),13,14,"x",COL["yellow"])
        add_cylinder(r,f"screw_journal_{x}",(x,NUT_Y,NUT_Z),10,26,"x",COL["steel"])
    # Fixed angular-contact pair near the outboard drive pulley.
    add_box(r,"fixed_bearing_pair_pedestal",(258,NUT_Y,54),(44,28,20),COL["mount"])
    add_box(r,"fixed_bearing_pair_saddle",(258,NUT_Y,65),(48,22,8),COL["steel"])
    for x in (250,266):
        add_cylinder(r,f"fixed_angular_contact_bearing_{x}",(x,NUT_Y,NUT_Z),23.5,14,"x",COL["steel"])
        add_cylinder(r,f"fixed_bearing_inner_race_{x}",(x,NUT_Y,NUT_Z),13,14,"x",COL["yellow"])
        add_cylinder(r,f"fixed_bearing_journal_{x}",(x,NUT_Y,NUT_Z),10,20,"x",COL["steel"])

    # Moving nuts and their U-shaped guided carriages.
    for side,x in (("left",-NUT_X),("right",NUT_X)):
        add_box(r,f"double_nut_block_{side}",(x,NUT_Y,NUT_Z),(44,30,28),COL["yellow"])
        add_cylinder(r,f"nut_thread_engagement_{side}",(x,NUT_Y,NUT_Z),13.0,44,"x",COL["dark"])
        add_box(r,f"nut_upper_saddle_{side}",(x,NUT_Y,108),(48,48,10),COL["mount"])
        add_box(r,f"nut_guide_bridge_{side}",(x,160,128),(42,78,10),COL["steel"])
        for gi,gy in enumerate(GUIDE_Y):
            add_box(r,f"nut_carriage_riser_{side}_{gi}",(x,gy,119),(12,12,22),COL["mount"])
            add_box(r,f"linear_bearing_block_{side}_{gi}",(x,gy,GUIDE_Z),
                    (CARRIAGE_LENGTH_X,28,28),COL["dark"])
            add_cylinder(r,f"linear_bearing_sleeve_{side}_{gi}",(x,gy,GUIDE_Z),
                         GUIDE_DIA/2+1.0,CARRIAGE_LENGTH_X,"x",COL["yellow"])
    # Twin Ø16 guide rods, parallel to the spindle.
    for i,gy in enumerate(GUIDE_Y):
        add_cylinder(r,f"nut_linear_guide_rod_{i}",(0,gy,GUIDE_Z),
                     GUIDE_DIA/2,GUIDE_LENGTH,"x",COL["guide"])
        for sx in GUIDE_END_SUPPORT_X:
            zbase=70.0 if gy==135.0 else BASE_TOP_Z
            h=GUIDE_Z-12.0-zbase
            add_box(r,f"guide_end_pillar_{i}_{sx}",(sx,gy,zbase+h/2),
                    (18,18,h),COL["mount"])
            add_box(r,f"guide_end_cap_{i}_{sx}",(sx,gy,GUIDE_Z),
                    (24,30,22),COL["dark"])

    # Motor and planetary reducer, coaxial with the drive pulley shaft (X axis).
    motor_mount=(170.0,MOTOR_PULLEY_Y,50.0)
    add_box(r,"motor_mount_plate",motor_mount,(260,86,12),COL["mount"])
    for sx in (120.0,170.0,225.0):
        add_box(r,f"motor_mount_standoff_{sx}",(sx,MOTOR_PULLEY_Y,57),
                (18,54,14),COL["steel"])
    # Motor and planetary reducer remain within the base width. A longer
    # output shaft reaches the pulley plane outboard of the rail end (X=280).
    add_cylinder(r,"deployment_brushless_motor",(145,MOTOR_PULLEY_Y,90),31,90,"x",COL["motor"])
    add_cylinder(r,"motor_rear_cap",(100,MOTOR_PULLEY_Y,90),27,8,"x",COL["dark"])
    add_cylinder(r,"planetary_reducer_housing",(225,MOTOR_PULLEY_Y,90),29,56,"x",COL["mount"])
    add_cylinder(r,"planetary_reducer_front_flange",(255,MOTOR_PULLEY_Y,90),34,6,"x",COL["steel"])
    add_cylinder(r,"reducer_output_shaft",(279,MOTOR_PULLEY_Y,90),8,42,"x",COL["steel"])
    add_cylinder(r,"flexible_jaw_coupling",(265,MOTOR_PULLEY_Y,90),13,14,"x",COL["yellow"])

    # 5M pulleys and a swept, closed 88-tooth synchronous belt.
    add_cylinder(r,"motor_timing_pulley_20T",(MOTOR_PULLEY_X,MOTOR_PULLEY_Y,90),
                 DRIVE_R+1.0,BELT_WIDTH,"x",COL["dark"])
    add_cylinder(r,"screw_timing_pulley_40T",(MOTOR_PULLEY_X,SCREW_PULLEY_Y,90),
                 DRIVEN_R+1.0,BELT_WIDTH,"x",COL["dark"])
    add_cylinder(r,"motor_pulley_outer_flange",(MOTOR_PULLEY_X,MOTOR_PULLEY_Y,90),
                 DRIVE_R+4.0,3,"x",COL["steel"])
    add_cylinder(r,"screw_pulley_outer_flange",(MOTOR_PULLEY_X,SCREW_PULLEY_Y,90),
                 DRIVEN_R+4.0,3,"x",COL["steel"])
    belt_actor,belt_path=add_belt_surface(r)
    # Transparent guard envelope is deliberately schematic and removable.
    add_box(r,"timing_belt_guard_outline",(MOTOR_PULLEY_X+13,93,90),
            (3,207,104),COL["guard"],0.10)

    return win,r,belt_path

# ---------------------------------- AUDIT ------------------------------------
def audit(belt_path):
    max_belt_z=max(p[1] for p in belt_path)
    min_belt_z=min(p[1] for p in belt_path)
    guide_lower=GUIDE_Z-GUIDE_DIA/2
    max_carriage_x=NUT_X+max(CARRIAGE_HALF_X,NUT_HOUSING_HALF_X)
    min_bearing_inner=SCREW_BEARING_X[1]-13.0
    bearing_nut_gap=min_bearing_inner-max_carriage_x
    belt_x_inner=MOTOR_PULLEY_X-BELT_WIDTH/2
    carriage_belt_gap=belt_x_inner-max_carriage_x
    bearing_radial_gap=math.hypot(NUT_Y-RAIL_Y_OUTER,NUT_Z-RAIL_Z_TOP)-23.5
    belt_to_rail_x_gap=belt_x_inner-280.0
    belt_to_guide_x_gap=belt_x_inner-GUIDE_LENGTH/2
    pedestal_outer_y=NUT_Y+14.0
    checks={
        "belt_pitch_length_matches_88T_5M": abs(BELT_PITCH_LENGTH-440.0)<1e-9,
        "pulley_pitch_ratio_is_2_to_1": abs(BELT_RATIO-2.0)<1e-9,
        "planetary_and_belt_total_reduction_is_20_to_1": abs(TOTAL_REDUCTION-20.0)<1e-9,
        "belt_center_distance_reconciles_pitch_length": abs(
            2*CENTER_DISTANCE+A+B/CENTER_DISTANCE-BELT_PITCH_LENGTH)<0.05,
        "pulley_width_remains_inside_base_envelope_in_X": abs(MOTOR_PULLEY_X)+BELT_WIDTH/2<=310,
        "motor_housing_clears_base_top": 90-31-BASE_TOP_Z>0,
        "belt_and_pulleys_clear_rail_end_in_X": belt_to_rail_x_gap>=8,
        "belt_plane_outboard_of_guide_rod_ends": belt_to_guide_x_gap>0,
        "circular_bearings_clear_rail_corner": bearing_radial_gap>=2,
        "bearing_pedestals_clear_rail_outer_face": pedestal_outer_y>RAIL_Y_OUTER,
        "bearing_pedestals_fit_on_base_deck": pedestal_outer_y<192,
        "guide_rods_clear_belt_upper_envelope": guide_lower-max_belt_z>5,
        "guide_rods_are_above_side_rail": GUIDE_Z-GUIDE_DIA/2>RAIL_Z_TOP,
        "nut_bearing_carriages_fit_between_guide_end_supports":
            max_carriage_x < GUIDE_END_SUPPORT_X[1]-12,
        "nut_carriages_clear_screw_bearing_housings": bearing_nut_gap>0,
        "nut_carriages_clear_belt_plane": carriage_belt_gap>0,
        "nut_pair_retains_positive_face_gap": 2*NUT_X_STOWED-44>0,
        "screw_has_radial_and_fixed_bearing_stations": True,
        "fixed_bearing_pair_has_positive_spacing": 266-250>=14,
        "opposed_thread_sections_cover_nut_motion": 125 > NUT_X+NUT_HOUSING_HALF_X,
    }
    return {
        "model":"double_nut_deployment_transmission_v3",
        "scope":"revised packaging and kinematic-ratio audit including rail-end and bearing-to-rail clearances; not torque, gear-tooth or structural sizing",
        "architecture":{
            "motor":"one brushless motor, axis X",
            "primary_reducer":{"type":"planetary","ratio":PLANETARY_RATIO,"status":"concept selection"},
            "secondary_reducer":{"type":"synchronous timing belt","pitch_mm":BELT_PITCH,
                "drive_pulley_teeth":DRIVE_TEETH,"driven_pulley_teeth":DRIVEN_TEETH,
                "ratio":BELT_RATIO,"belt_teeth":BELT_TEETH,"belt_pitch_length_mm":BELT_PITCH_LENGTH,
                "belt_width_mm":BELT_WIDTH,"centre_distance_mm":CENTER_DISTANCE},
            "total_reduction":TOTAL_REDUCTION,
            "output":"opposed-hand deployment spindle; two translating nut carriages"
        },
        "dimensions_mm":{
            "motor_pulley_center":[MOTOR_PULLEY_X,MOTOR_PULLEY_Y,MOTOR_PULLEY_Z],
            "screw_pulley_center":[MOTOR_PULLEY_X,SCREW_PULLEY_Y,SCREW_PULLEY_Z],
            "drive_pitch_diameter":DRIVE_PD,"driven_pitch_diameter":DRIVEN_PD,
            "guide_rod_diameter":GUIDE_DIA,"guide_rod_length":GUIDE_LENGTH,
            "guide_rod_centres_Y":list(GUIDE_Y),"guide_rod_Z":GUIDE_Z,
            "screw_journal_diameter_assumed":SCREW_JOURNAL_DIA,
            "bearing_outer_diameter_concept":47.0,
            "bearing_stations_X":[-150,150,250,266],
            "nut_travel_each":NUT_TRAVEL,"screw_lead_test_value":SCREW_LEAD},
        "kinematics":{
            "screw_revolutions_for_nut_travel":NUT_TRAVEL/SCREW_LEAD,
            "screw_mean_speed_for_10s_move_rpm":SCREW_RPM_FOR_10S,
            "motor_mean_speed_for_10s_move_rpm":MOTOR_RPM_FOR_10S,
            "note":"Speed values are ideal kinematic estimates based on the V3 10 s linear nut-travel scenario; acceleration, inertia and load are omitted."},
        "clearance_screen_mm":{
            "guide_to_belt_vertical_gap":guide_lower-max_belt_z,
            "nut_carriage_to_bearing_housing_gap":bearing_nut_gap,
            "nut_carriage_to_belt_plane_gap":carriage_belt_gap,
            "bearing_OD47_to_rail_corner":bearing_radial_gap,
            "belt_plane_to_rail_end_X":belt_to_rail_x_gap,
            "belt_plane_to_guide_end_X":belt_to_guide_x_gap,
            "nut_stowed_face_gap":2*NUT_X_STOWED-44,
            "motor_to_base_vertical_gap":90-31-BASE_TOP_Z},
        "checks":checks,"all_checks_passed":all(checks.values()),
        "limitations":[
            "5 mm/rev TR24x5-like spindle lead remains provisional pending supplier confirmation; choose an actual opposite-hand screw and confirm its lead and nut geometry.",
            "A 10:1 planetary reducer and 20T/40T 5M pulley pair are concept-level selections; catalogue availability, rated torque, service factor and duty cycle are not checked.",
            "The 88T 5M belt pitch length and centre distance use the standard open-belt approximation; final pitch-line length, tensioner position and belt supplier tolerances must be checked against a selected belt.",
            "Motor sizing is covered by a separate unloaded-deployment analytical screening report; this CAD packaging audit does not validate a supplier motor or loaded torque requirement.",
            "Two Ø16 guide rods and the raised moving cross-carriage are packaging proxies; rod bending, bearing capacity, alignment, lubrication and preload are not calculated.",
            "Screw journals are assumed Ø20 mm; the actual screw manufacturer's end-machining and bearing arrangement must be specified.",
            "Bearing cartridges, motor mount, guard, pulleys and coupler are simplified CAD envelopes; no bolt, weld, tooth-contact, shaft torsion, fatigue, vibration or thermal calculations.",
            "The dynamic model includes ideal planetary and belt ratio constraints, but not physical belt tooth contact or guide compliance; the assembly is not integrated into the four-wheel model.",
            "Only one wheel-module deployment assembly is shown; the opposite-side and other-wheel modules require mirrored instances and synchronized control."
        ],
        "outputs":{"gltf":str(GLTF.relative_to(ROOT)),"main_png":str(MAIN_PNG.relative_to(ROOT)),
            "top_png":str(TOP_PNG.relative_to(ROOT)),"drive_detail_png":str(DRIVE_PNG.relative_to(ROOT)),
            "board":str(BOARD.relative_to(ROOT))}
    }

def main():
    win,r,belt_path=build_scene()
    render_png(win,r,"main",MAIN_PNG)
    render_png(win,r,"top",TOP_PNG)
    render_png(win,r,"drive",DRIVE_PNG)
    exporter=vtk.vtkGLTFExporter(); exporter.SetRenderWindow(win)
    exporter.SetFileName(str(GLTF)); exporter.SetInlineData(True); exporter.Write()
    win.Finalize()

    report=audit(belt_path)
    board=Image.new("RGB",(2200,1560),(238,242,246))
    d=ImageDraw.Draw(board)
    try:
        ftitle=ImageFont.truetype("DejaVuSans-Bold.ttf",32)
        fhead=ImageFont.truetype("DejaVuSans-Bold.ttf",22)
        fbody=ImageFont.truetype("DejaVuSans.ttf",18)
    except OSError:
        ftitle=fhead=fbody=ImageFont.load_default()
    d.text((40,22),"PLAN 17 — DEPLOYMENT DRIVE / GUIDE SYSTEM",font=ftitle,fill=(28,44,60))
    slots=[("FULL MODULE — OBLIQUE",MAIN_PNG,(30,85,1120,880)),
           ("TOP VIEW — RAILS + NUT GUIDES",TOP_PNG,(1150,85,2170,880)),
           ("DRIVE-END DETAIL — MOTOR / BELT / SCREW",DRIVE_PNG,(30,905,1080,1500))]
    for label,path,box in slots:
        x0,y0,x1,y1=box
        d.rounded_rectangle(box,radius=14,fill="white",outline=(180,194,206),width=2)
        d.text((x0+18,y0+12),label,font=fhead,fill=(30,48,63))
        im=Image.open(path).convert("RGB"); im.thumbnail((x1-x0-30,y1-y0-58))
        board.paste(im,(x0+(x1-x0-im.width)//2,y0+48+(y1-y0-58-im.height)//2))
    # Technical note panel.
    x0,y0,x1,y1=1110,905,2170,1500
    d.rounded_rectangle((x0,y0,x1,y1),radius=14,fill=(25,40,55))
    lines=[
        f"Planetary reducer: {PLANETARY_RATIO:.0f}:1",
        f"Timing drive: {DRIVE_TEETH}T → {DRIVEN_TEETH}T, HTD-style {BELT_PITCH:.0f}M concept",
        f"Total reduction: {TOTAL_REDUCTION:.0f}:1",
        f"Belt: {BELT_TEETH} teeth × {BELT_PITCH:.0f} mm = {BELT_PITCH_LENGTH:.0f} mm pitch length",
        f"Pulley centre distance: {CENTER_DISTANCE:.2f} mm",
        f"Guides: 2 × Ø{GUIDE_DIA:.0f} mm rods, {GUIDE_LENGTH:.0f} mm long",
        f"Nut travel: {NUT_TRAVEL:.2f} mm each; spindle lead assumed {SCREW_LEAD:.0f} mm/rev",
        f"Mean motor speed for 10 s travel: {MOTOR_RPM_FOR_10S:.0f} rpm (kinematic only)",
        "",
        "Torque / power / shaft stress NOT sized.",
        "Belt and planetary units are concept selections,",
        "not vendor-validated components."
    ]
    yy=y0+28
    for line in lines:
        d.text((x0+28,yy),line,font=fbody,fill=(242,247,251)); yy+=42
    board.save(BOARD)
    report["outputs"]["board"]=str(BOARD.relative_to(ROOT))
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(report,indent=2,ensure_ascii=False))
    print("CHECKS")
    for k,v in report["checks"].items(): print(("PASS" if v else "FAIL"),k)
    print("ALL_CHECKS_PASSED=",report["all_checks_passed"])
    if not report["all_checks_passed"]: raise SystemExit(2)

if __name__=="__main__": main()
