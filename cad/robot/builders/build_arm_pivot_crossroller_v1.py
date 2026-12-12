#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan17 arm pivot: THK RB20035H cross-roller ring concept and load screen.

Geometry is a packaging/visualization study. The THK catalog values and
combined-load equations are explicit. The design is not a release drawing.
"""
from __future__ import annotations
import json, math, csv
from pathlib import Path
import vtk
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
CAD = ROOT / "cad/exports/robot"
REPORT_DIR = ROOT / "cad/reports/robot"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
RENDER = ROOT / "assets/renders"
RES = ROOT / "simulation/results"
for p in (CAD, RENDER, RES): p.mkdir(parents=True, exist_ok=True)

GLTF = CAD / "arm_pivot_crossroller_v1.gltf"
REPORT = REPORT_DIR / "arm_pivot_crossroller_v1_report.json"
MAIN = RENDER / "arm_pivot_crossroller_v1.png"
TOP = RENDER / "arm_pivot_crossroller_v1_top.png"
BOARD = RENDER / "arm_pivot_crossroller_v1_board.png"
CSV = RES / "arm_pivot_crossroller_v1_load_cases.csv"

# ---------------------- VEHICLE / PIVOT DESIGN CASE -------------------------
G = 9.81
VEHICLE_MASS = 1600.0          # inherited provisional scenario, not verified
FRONT_FRACTION = 0.60
DYNAMIC_FACTOR = 1.50
ARM_IMBALANCE = 0.60
ARM_SPAN_MM = 668.0
PIVOT_FACTOR = 1.30            # added pivot study factor
Fr_CASES_KN = (0.0, 5.0, 10.0) # lateral/radial sensitivity; not a measured load
DESIGN_STATIC_FACTOR_TARGET = 7.0

weight = VEHICLE_MASS * G
front_design_per_wheel = weight * FRONT_FRACTION * DYNAMIC_FACTOR / 2.0
arm_vertical_N = front_design_per_wheel * ARM_IMBALANCE
M_nominal_Nm = arm_vertical_N * ARM_SPAN_MM / 1000.0
Fa_design_N = arm_vertical_N * PIVOT_FACTOR
M_design_Nm = M_nominal_Nm * PIVOT_FACTOR

# ------------------------- THK RB-H CATALOG INPUTS ---------------------------
# THK RB20035H: inner ring rotation, outer ring retained/fixed.
# Source: THK RB-H/RE-H/RU-H catalog, model RB20035H row.
BEARING = {
    "manufacturer": "THK",
    "series": "RB-H crossed-roller ring",
    "designation": "RB20035H",
    "configuration": "inner ring rotation; split outer ring fixed in support housing",
    "bore_d_mm": 200.0,
    "outer_d_D_mm": 295.0,
    "roller_pitch_d_dp_mm": 247.7,
    "width_B_mm": 35.0,
    "dynamic_load_C_kN": 175.0,
    "static_load_C0_kN": 296.0,
    "mass_kg": 9.82,
    "source_catalog": "THK RB-H/RE-H/RU-H Cross-Roller Ring, Specification Table RB-H"
}
X0, Y0 = 1.0, 0.44
X, Y = 1.0, 0.45
dp_m = BEARING["roller_pitch_d_dp_mm"] / 1000.0
dp_mm = BEARING["roller_pitch_d_dp_mm"]
C0_N = BEARING["static_load_C0_kN"] * 1000.0
C_N = BEARING["dynamic_load_C_kN"] * 1000.0

def bearing_case(Fr_kN: float):
    Fr = Fr_kN * 1000.0
    moment_radial_equivalent = 2.0 * M_design_Nm / dp_m
    axial_static_component = Y0 * Fa_design_N
    P0 = X0 * (Fr + moment_radial_equivalent) + axial_static_component
    ratio = Fa_design_N / max(Fr + moment_radial_equivalent, 1e-9)
    Xdyn, Ydyn = (X, Y) if ratio <= 1.5 else (0.67, 0.67)
    Pc = Xdyn * (Fr + moment_radial_equivalent) + Ydyn * Fa_design_N
    fs = C0_N / P0
    return {
        "Fr_sensitivity_kN": Fr_kN,
        "Fa_design_kN": Fa_design_N / 1000.0,
        "M_design_kNm": M_design_Nm / 1000.0,
        "2M_over_dp_kN": moment_radial_equivalent / 1000.0,
        "static_equivalent_radial_P0_kN": P0 / 1000.0,
        "static_safety_factor_C0_over_P0": fs,
        "dynamic_equivalent_radial_Pc_kN": Pc / 1000.0,
        "C_over_Pc_ratio": C_N / Pc,
        "passes_THK_recommended_static_factor_7": fs >= DESIGN_STATIC_FACTOR_TARGET,
        "formula_load_ratio_Fa_over_Fr_plus_2Mdp": ratio
    }

load_cases = [bearing_case(x) for x in Fr_CASES_KN]
M0_kNm = BEARING["static_load_C0_kN"] * (dp_mm / 2.0) * 1e-3
moment_ratio = M0_kNm / (M_design_Nm / 1000.0)
base_P0_kN = load_cases[0]["static_equivalent_radial_P0_kN"]
max_Fr_for_fs7_kN = BEARING["static_load_C0_kN"]/DESIGN_STATIC_FACTOR_TARGET - base_P0_kN

# Hub shaft screening: an 80 mm solid central neck, S355 assumption.
STEEL_YIELD_MPa = 355.0
SHAFT_D_MM = 80.0
shaft_Z_mm3 = math.pi * SHAFT_D_MM**3 / 32.0
shaft_bending_stress_MPa = (M_design_Nm * 1000.0) / shaft_Z_mm3
shaft_yield_FOS = STEEL_YIELD_MPa / shaft_bending_stress_MPa

# Current Robot v2 base and pivot placement from the Plan17 V2 linkage.
FRAME_X_MM, FRAME_Y_MM = 620.0, 384.0
FRAME_HALF_X, FRAME_HALF_Y = FRAME_X_MM/2, FRAME_Y_MM/2
PIVOT_X_MM, PIVOT_Y_MM, PIVOT_Z_MM = 220.0, 168.0, 25.0
SUPPORT_FLANGE_D_MM = 350.0
SUPPORT_FLANGE_T_MM = 20.0
ROBOT_HEIGHT_REFERENCE_MM = 90.0
BEARING_BOTTOM_Z_MM = 20.0
BEARING_TOP_Z_MM = BEARING_BOTTOM_Z_MM + BEARING["width_B_mm"]
ROTOR_FLANGE_T_MM = 20.0
TOTAL_PIVOT_STACK_MM = SUPPORT_FLANGE_T_MM + BEARING["width_B_mm"] + ROTOR_FLANGE_T_MM
r_plate = SUPPORT_FLANGE_D_MM/2
bearing_r = BEARING["outer_d_D_mm"]/2
overhang_x_mm = abs(PIVOT_X_MM) + r_plate - FRAME_HALF_X
overhang_y_mm = PIVOT_Y_MM + r_plate - FRAME_HALF_Y
overhang_inboard_y_mm = max(0.0, -FRAME_HALF_Y - (PIVOT_Y_MM-r_plate))
fit_current_frame = (overhang_x_mm <= 0 and overhang_y_mm <= 0 and overhang_inboard_y_mm <= 0)

# Candidate alternatives from THK catalogs; all using the same THK equations.
CANDIDATES = [
    {"model":"RB20030H","dp_mm":240.0,"D_mm":280.0,"B_mm":30.0,"C_kN":130.0,"C0_kN":229.0,"mass_kg":6.82},
    {"model":"RB20035H","dp_mm":247.7,"D_mm":295.0,"B_mm":35.0,"C_kN":175.0,"C0_kN":296.0,"mass_kg":9.82},
    {"model":"RB25030H","dp_mm":287.5,"D_mm":330.0,"B_mm":30.0,"C_kN":147.0,"C0_kN":283.0,"mass_kg":8.27},
    {"model":"RB25040H","dp_mm":300.7,"D_mm":355.0,"B_mm":40.0,"C_kN":224.0,"C0_kN":403.0,"mass_kg":15.1},
]
candidate_table = []
for c in CANDIDATES:
    p0 = (5.0 + 2.0*M_design_Nm/(c["dp_mm"]/1000.0)/1000.0 + 0.44*Fa_design_N/1000.0)
    candidate_table.append({
        **c,
        "P0_kN_at_Fr5": p0,
        "static_safety_factor_at_Fr5": c["C0_kN"]/p0,
        "static_moment_M0_kNm": c["C0_kN"]*(c["dp_mm"]/2.0)*1e-3
    })

# -------------------------------- VTK TOOLS ---------------------------------
COL = {
    "base": (0.12,0.21,0.30), "beam": (0.18,0.39,0.59),
    "beam2": (0.68,0.74,0.79), "bearing": (0.65,0.69,0.72),
    "inner": (0.88,0.62,0.16), "outer": (0.48,0.55,0.62),
    "roller": (0.25,0.63,0.48), "plate": (0.25,0.35,0.45),
    "bolt": (0.20,0.22,0.25), "warning": (0.87,0.27,0.16),
    "pin": (0.93,0.68,0.14), "ghost": (0.20,0.58,0.77)
}

def actor_from_poly(renderer, poly, name, color, opacity=1.0, metallic=0.25):
    mapper = vtk.vtkPolyDataMapper(); mapper.SetInputData(poly)
    a = vtk.vtkActor(); a.SetMapper(mapper); a.SetObjectName(name)
    p = a.GetProperty(); p.SetColor(*color); p.SetOpacity(opacity)
    p.SetMetallic(metallic); p.SetRoughness(0.38); p.SetAmbient(0.28); p.SetDiffuse(0.9)
    renderer.AddActor(a)
    return a

def add_box(renderer, name, center, size, color, opacity=1.0, angle_deg=0.0):
    src = vtk.vtkCubeSource()
    src.SetXLength(size[0]); src.SetYLength(size[1]); src.SetZLength(size[2])
    src.SetCenter(0,0,0); src.Update()
    tr = vtk.vtkTransform()
    tr.RotateZ(angle_deg); tr.Translate(*center)
    tf = vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr)
    tf.SetInputConnection(src.GetOutputPort()); tf.Update()
    return actor_from_poly(renderer, tf.GetOutput(), name, color, opacity)

def add_annulus(renderer, name, center, r_inner, r_outer, height, color, opacity=1.0):
    disc = vtk.vtkDiskSource()
    disc.SetInnerRadius(r_inner); disc.SetOuterRadius(r_outer)
    disc.SetCircumferentialResolution(128); disc.SetRadialResolution(1)
    disc.SetCenter(center[0], center[1], center[2]); disc.Update()
    ext = vtk.vtkLinearExtrusionFilter()
    ext.SetInputConnection(disc.GetOutputPort()); ext.SetExtrusionTypeToVectorExtrusion()
    ext.SetVector(0,0,height); ext.CappingOn(); ext.Update()
    return actor_from_poly(renderer, ext.GetOutput(), name, color, opacity)

def add_cylinder(renderer, name, center, radius, length, axis, color, opacity=1.0):
    src = vtk.vtkCylinderSource(); src.SetRadius(radius); src.SetHeight(length)
    src.SetResolution(48); src.CappingOn(); src.SetCenter(0,0,0); src.Update()
    tr = vtk.vtkTransform()
    if axis == "x": tr.RotateZ(-90)
    elif axis == "z": tr.RotateX(90)
    tr.Translate(*center)
    tf = vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr)
    tf.SetInputConnection(src.GetOutputPort()); tf.Update()
    return actor_from_poly(renderer, tf.GetOutput(), name, color, opacity)

def add_line(renderer, name, points, color, radius=2.0):
    pts = vtk.vtkPoints()
    for p in points: pts.InsertNextPoint(*p)
    line = vtk.vtkPolyLine(); line.GetPointIds().SetNumberOfIds(len(points))
    for i in range(len(points)): line.GetPointIds().SetId(i,i)
    cells = vtk.vtkCellArray(); cells.InsertNextCell(line)
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetLines(cells)
    tube = vtk.vtkTubeFilter(); tube.SetInputData(pd); tube.SetRadius(radius)
    tube.SetNumberOfSides(12); tube.CappingOn(); tube.Update()
    return actor_from_poly(renderer, tube.GetOutput(), name, color)

def add_cross_rollers(renderer, cx, cy, z0):
    dp_r = dp_mm/2.0
    count = 32
    for i in range(count):
        theta = 2*math.pi*i/count
        x = cx + dp_r*math.cos(theta)
        y = cy + dp_r*math.sin(theta)
        # Crossed roller appearance proxy: alternating oblique cylinders.
        axis = (math.cos(theta), math.sin(theta), (1 if i%2==0 else -1)*0.72)
        norm = math.sqrt(sum(v*v for v in axis)); axis = tuple(v/norm for v in axis)
        src = vtk.vtkCylinderSource(); src.SetRadius(5.5); src.SetHeight(22.0)
        src.SetResolution(16); src.CappingOn(); src.Update()
        direction = vtk.vtkVector3d(*axis)
        yaxis = vtk.vtkVector3d(0,1,0)
        rot_axis = vtk.vtkVector3d()
        vtk.vtkMath.Cross(yaxis, direction, rot_axis)
        angle = vtk.vtkMath.AngleBetweenVectors(yaxis, direction)
        tr = vtk.vtkTransform()
        if vtk.vtkMath.Norm(rot_axis) > 1e-8:
            tr.RotateWXYZ(angle, rot_axis)
        tr.Translate(x,y,z0+BEARING["width_B_mm"]/2)
        tf = vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr)
        tf.SetInputConnection(src.GetOutputPort()); tf.Update()
        actor_from_poly(renderer, tf.GetOutput(), f"cross_roller_{i:02d}", COL["roller"], 1.0)

def build_scene():
    win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetMultiSamples(0)
    win.SetSize(1600,1100)
    ren = vtk.vtkRenderer(); ren.SetBackground(0.91,0.94,0.97)
    ren.SetBackground2(0.72,0.82,0.89); ren.GradientBackgroundOn()
    win.AddRenderer(ren)
    for pos,intensity in [((1100,-1200,1600),1.0),((-900,900,1100),0.55)]:
        l = vtk.vtkLight(); l.SetLightTypeToSceneLight()
        l.SetPosition(*pos); l.SetFocalPoint(PIVOT_X_MM,PIVOT_Y_MM,30)
        l.SetIntensity(intensity); ren.AddLight(l)

    cx,cy = PIVOT_X_MM,PIVOT_Y_MM
    # Current chassis envelope, transparent reference.
    add_box(ren,"current_robot_frame_envelope",(0,0,0),(FRAME_X_MM,FRAME_Y_MM,18),
            COL["base"],0.16)
    # Thin outline of the current robot footprint.
    x0,x1=-FRAME_HALF_X,FRAME_HALF_X; y0,y1=-FRAME_HALF_Y,FRAME_HALF_Y
    add_line(ren,"robot_footprint_outline",[(x0,y0,10),(x1,y0,10),(x1,y1,10),
            (x0,y1,10),(x0,y0,10)],COL["ghost"],2.5)

    # Full-circumference stationary support flange. It deliberately extends
    # beyond the current base envelope; this is a packaging finding.
    add_annulus(ren,"full_circumference_support_flange",(cx,cy,0),
                128.0,SUPPORT_FLANGE_D_MM/2, SUPPORT_FLANGE_T_MM,COL["plate"])
    # Stiff outrigger webs tying flange to the robot rails/cross-members.
    # These are conceptual load-path plates, not sized weldments.
    add_box(ren,"outrigger_web_inboard",(cx,cy-90,28),(175,22,20),COL["plate"])
    add_box(ren,"outrigger_web_xminus",(cx-125,cy,28),(22,175,20),COL["plate"])
    add_box(ren,"outrigger_web_xplus",(cx+125,cy,28),(22,175,20),COL["plate"])
    add_box(ren,"outrigger_cross_tie",(cx-35,cy-125,28),(260,22,20),COL["plate"])

    # Stationary outer ring carrier/clamp and RB20035H bearing envelope.
    add_annulus(ren,"outer_ring_clamp_housing",(cx,cy,20),
                BEARING["outer_d_D_mm"]/2, 165.0, BEARING["width_B_mm"],COL["outer"])
    add_annulus(ren,"bearing_outer_race",(cx,cy,20),
                129.0,BEARING["outer_d_D_mm"]/2,BEARING["width_B_mm"],COL["bearing"])
    add_annulus(ren,"bearing_inner_race",(cx,cy,20),
                BEARING["bore_d_mm"]/2,117.0,BEARING["width_B_mm"],COL["inner"])
    add_cross_rollers(ren,cx,cy,20)

    # Stationary clamp ring / bolt heads (bolt pattern is illustrative only).
    add_annulus(ren,"outer_ring_retainer",(cx,cy,55),
                BEARING["outer_d_D_mm"]/2,165.0,10.0,COL["plate"])
    for i in range(16):
        a=2*math.pi*i/16
        bx=cx+156*math.cos(a); by=cy+156*math.sin(a)
        add_cylinder(ren,f"outer_clamp_bolt_{i:02d}",(bx,by,61),6,12,"z",COL["bolt"])

    # Rotating inner ring flange and hollow hub, linked to the arm root.
    add_annulus(ren,"rotating_inner_flange",(cx,cy,55),
                98.0,132.0,20.0,COL["inner"])
    add_annulus(ren,"hollow_rotating_hub_sleeve",(cx,cy,0),
                70.0,99.0,75.0,COL["inner"])
    add_annulus(ren,"hub_lower_retainer",(cx,cy,8),
                70.0,116.0,12.0,COL["plate"])
    for i in range(12):
        a=2*math.pi*i/12
        bx=cx+108*math.cos(a); by=cy+108*math.sin(a)
        add_cylinder(ren,f"inner_ring_bolt_{i:02d}",(bx,by,80),5,10,"z",COL["bolt"])

    # Arm root shoe, gussets and a beam segment extending toward the tire.
    add_box(ren,"arm_root_saddle",(cx,cy+60,25),(110,140,45),COL["beam"])
    add_box(ren,"arm_root_gusset_left",(cx-48,cy+65,50),(14,120,60),COL["inner"],1,0)
    add_box(ren,"arm_root_gusset_right",(cx+48,cy+65,50),(14,120,60),COL["inner"],1,0)
    add_box(ren,"support_arm_main",(cx,cy+220,25),(70,300,45),COL["beam"])
    add_box(ren,"support_arm_telescopic",(cx,cy+540,24),(62,340,28),COL["beam2"])
    add_box(ren,"arm_wear_strip",(cx,cy+540,40),(42,300,4),COL["pin"])

    # Deployed/stowed yaw-lock sector. Lock pin is shown only as a positional
    # interlock proxy; it is NOT rated as the vertical-load or moment support.
    add_cylinder(ren,"deployed_lock_pin",(cx+168,cy+10,84),10,28,"z",COL["pin"])
    add_box(ren,"deployed_lock_lug",(cx+168,cy+10,73),(28,32,12),COL["inner"])
    add_box(ren,"fixed_lock_bracket",(cx+178,cy-25,63),(28,70,18),COL["plate"])
    add_cylinder(ren,"stowed_lock_pin_placeholder",(cx+168,cy-10,84),10,28,"z",COL["pin"],0.32)

    # Vertical load arrow and moment annotation reference.
    tip=(cx,cy+ARM_SPAN_MM,25)
    add_line(ren,"vertical_load_arrow",[(tip[0],tip[1],100),(tip[0],tip[1],32)],COL["warning"],4)
    add_line(ren,"load_arrow_head_left",[(tip[0],tip[1],32),(tip[0]-18,tip[1],50)],COL["warning"],4)
    add_line(ren,"load_arrow_head_right",[(tip[0],tip[1],32),(tip[0]+18,tip[1],50)],COL["warning"],4)

    return win,ren

def capture(win,ren,path,view):
    cam=ren.GetActiveCamera(); cam.ParallelProjectionOn()
    if view=="main":
        cam.SetFocalPoint(220,400,30); cam.SetPosition(1500,-1200,1150)
        cam.SetViewUp(0,0,1); cam.SetParallelScale(540)
    elif view=="top":
        cam.SetFocalPoint(200,220,10); cam.SetPosition(200,220,2500)
        cam.SetViewUp(0,1,0); cam.SetParallelScale(480)
    ren.ResetCameraClippingRange(); win.Render()
    im=vtk.vtkWindowToImageFilter(); im.SetInput(win)
    im.SetInputBufferTypeToRGBA(); im.ReadFrontBufferOff(); im.Update()
    wr=vtk.vtkPNGWriter(); wr.SetFileName(str(path)); wr.SetInputConnection(im.GetOutputPort()); wr.Write()

def main():
    win,ren=build_scene()
    capture(win,ren,MAIN,"main")
    capture(win,ren,TOP,"top")
    exporter=vtk.vtkGLTFExporter(); exporter.SetRenderWindow(win)
    exporter.SetFileName(str(GLTF)); exporter.SetInlineData(True); exporter.Write()
    win.Finalize()

    board=Image.new("RGB",(2200,1540),(238,242,246)); d=ImageDraw.Draw(board)
    try:
        ft=ImageFont.truetype("DejaVuSans-Bold.ttf",30)
        fh=ImageFont.truetype("DejaVuSans-Bold.ttf",20)
        fb=ImageFont.truetype("DejaVuSans.ttf",18)
    except OSError: ft=fh=fb=ImageFont.load_default()
    d.text((38,20),"PLAN 17 — LOW-PROFILE CROSS-ROLLER PIVOT / RB20035H STUDY",font=ft,fill=(25,42,58))
    for title,path,box in [
        ("OBLIQUE — ARM / BEARING / SUPPORT FLANGE",MAIN,(25,75,1110,890)),
        ("TOP — BEARING FOOTPRINT VS CURRENT FRAME",TOP,(1130,75,2175,890))
    ]:
        x0,y0,x1,y1=box
        d.rounded_rectangle(box, radius=14, fill="white", outline=(180,194,205), width=2)
        d.text((x0+16,y0+12),title,font=fh,fill=(28,45,62))
        im=Image.open(path).convert("RGB"); im.thumbnail((x1-x0-28,y1-y0-58))
        board.paste(im,(x0+(x1-x0-im.width)//2,y0+48+(y1-y0-58-im.height)//2))

    # Right/lower technical panel.
    x0,y0,x1,y1=25,915,2175,1510
    d.rounded_rectangle((x0,y0,x1,y1),radius=14,fill=(25,41,57))
    left=[
        f"THK candidate: {BEARING['designation']} — RB-H, inner ring rotates",
        f"Bore / OD / width: {BEARING['bore_d_mm']:.0f} / {BEARING['outer_d_D_mm']:.0f} / {BEARING['width_B_mm']:.0f} mm",
        f"Roller pitch circle: {dp_mm:.1f} mm | C={BEARING['dynamic_load_C_kN']:.0f} kN | C0={BEARING['static_load_C0_kN']:.0f} kN",
        f"Mass: {BEARING['mass_kg']:.2f} kg | Static permissible moment M0={M0_kNm:.2f} kN.m",
        f"Design vertical force Fa: {Fa_design_N/1000:.2f} kN | design moment M: {M_design_Nm/1000:.2f} kN.m",
        f"THK P0 at Fr=5 kN: {load_cases[1]['static_equivalent_radial_P0_kN']:.2f} kN",
        f"Static factor C0/P0: {load_cases[1]['static_safety_factor_C0_over_P0']:.2f} (THK recommendation >7)",
        f"Moment ratio M0/M: {moment_ratio:.2f} | Allowable Fr at fs>=7: {max_Fr_for_fs7_kN:.2f} kN",
        f"80 mm solid neck screening stress: {shaft_bending_stress_MPa:.1f} MPa, yield ratio {shaft_yield_FOS:.2f}",
        "",
        f"Current support plate OD {SUPPORT_FLANGE_D_MM:.0f} mm extends +{overhang_x_mm:.1f} mm beyond frame X half-length",
        f"and +{overhang_y_mm:.1f} mm beyond frame Y side. Existing frame does NOT contain the full support flange.",
        "",
        "Important: bolt patterns, clamp flange, load sharing, preload,",
        "housing stiffness and fatigue still require detailed design."
    ]
    yy=y0+22
    for line in left:
        d.text((x0+24,yy),line,font=fb,fill=(241,246,250)); yy+=38
    board.save(BOARD)

    checks={
        "bearing_model_has_catalog_dimensions": BEARING["outer_d_D_mm"]>BEARING["bore_d_mm"] and BEARING["width_B_mm"]>0,
        "THK_static_equivalent_load_formula_applied": abs(load_cases[1]["static_equivalent_radial_P0_kN"] -
            (5.0+2*M_design_Nm/dp_m/1000.0+0.44*Fa_design_N/1000.0))<1e-6,
        "THK_dynamic_equivalent_load_formula_applied": abs(load_cases[1]["dynamic_equivalent_radial_Pc_kN"] -
            (5.0+2*M_design_Nm/dp_m/1000.0+0.45*Fa_design_N/1000.0))<1e-6,
        "static_factor_meets_THK_recommended_7_at_Fr5kN": load_cases[1]["static_safety_factor_C0_over_P0"]>=7,
        "static_moment_rating_exceeds_design_moment": M0_kNm > M_design_Nm/1000.0,
        "hub_neck_nominal_yield_factor_above_2": shaft_yield_FOS>2.0,
        "bearing_plus_support_flange_stack_below_90mm": TOTAL_PIVOT_STACK_MM<=ROBOT_HEIGHT_REFERENCE_MM,
        "support_flange_covers_bearing_OD": SUPPORT_FLANGE_D_MM>=BEARING["outer_d_D_mm"]+40.0,
        "overhang_from_current_base_is_quantified": overhang_x_mm>0 and overhang_y_mm>0
    }
    report={
        "model":"arm_pivot_crossroller_v1",
        "status":"preliminary load-screen and visual assembly; not production design",
        "basis":{
            "vehicle_mass_kg":VEHICLE_MASS,"front_axle_fraction":FRONT_FRACTION,
            "dynamic_factor":DYNAMIC_FACTOR,"arm_imbalance_fraction":ARM_IMBALANCE,
            "arm_span_mm":ARM_SPAN_MM,"pivot_factor":PIVOT_FACTOR,
            "controlling_arm_vertical_load_N":arm_vertical_N,
            "nominal_root_moment_Nm":M_nominal_Nm,
            "design_axial_load_N":Fa_design_N,
            "design_tilting_moment_Nm":M_design_Nm,
            "radial_load_sensitivity_kN":list(Fr_CASES_KN)
        },
        "bearing":BEARING,
        "THK_equations":{
            "static_equivalent_load":"P0 = X0*(Fr + 2*M/dp) + Y0*Fa; X0=1, Y0=0.44",
            "dynamic_equivalent_load":"Pc = X*(Fr + 2*M/dp) + Y*Fa; X=1, Y=0.45 for Fa/(Fr+2M/dp)<=1.5",
            "static_permissible_moment":"M0 = C0*(dp/2)*1e-3",
            "THK_static_factor_guidance":"minimum 1-2 normal, 2-3 impact; THK recommends 7 or above for better life/performance",
            "source":"THK Cross-Roller Ring Series catalogue and RB-H/RE-H/RU-H catalogue"
        },
        "loads":{"cases":load_cases,"static_permissible_moment_M0_kNm":M0_kNm,
            "M0_over_design_moment":moment_ratio,
            "max_radial_sensitivity_for_static_factor_7_kN":max_Fr_for_fs7_kN,
            "candidate_comparison_at_Fr5kN":candidate_table},
        "shaft_screen":{
            "central_neck_diameter_mm":SHAFT_D_MM,
            "material_yield_assumed_MPa":STEEL_YIELD_MPa,
            "solid_circular_section_modulus_mm3":shaft_Z_mm3,
            "nominal_bending_stress_MPa":shaft_bending_stress_MPa,
            "nominal_yield_factor":shaft_yield_FOS,
            "limitations":"Nominal section screening only; no stress concentrations, flange flexibility, keyways, bolt group, weld, fatigue or finite-element analysis."
        },
        "packaging":{
            "current_frame_mm":[FRAME_X_MM,FRAME_Y_MM],
            "current_pivot_mm":[PIVOT_X_MM,PIVOT_Y_MM,PIVOT_Z_MM],
            "support_flange_od_mm":SUPPORT_FLANGE_D_MM,
            "support_flange_thickness_mm":SUPPORT_FLANGE_T_MM,
            "bearing_height_mm":BEARING["width_B_mm"],
            "rotor_flange_thickness_mm":ROTOR_FLANGE_T_MM,
            "pivot_stack_height_mm":TOTAL_PIVOT_STACK_MM,
            "robot_height_reference_mm":ROBOT_HEIGHT_REFERENCE_MM,
            "current_frame_fit":fit_current_frame,
            "overhang_x_mm":overhang_x_mm,
            "overhang_outboard_y_mm":overhang_y_mm,
            "overhang_inboard_y_mm":overhang_inboard_y_mm,
            "finding":"The bearing and support flange cannot be fully supported inside the current 620x384 mm frame at the current pivot location (220,168). A local outrigger/frame redesign or pivot relocation is mandatory before integration."
        },
        "checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),
        "integration_ready":False,
        "limitations":[
            "Vehicle mass, axle distribution, dynamic factor and arm imbalance are inherited preliminary assumptions, not verified vehicle data.",
            "The 5 kN radial load is a sensitivity case, not a measured or complete lateral load case.",
            "The catalogue RB20035H load ratings are not a substitute for THK's application-specific selection and approval.",
            "The bearing support flange and outer-ring clamp must support the raceway over the full circumference; the current base envelope does not do this.",
            "The outer ring split/clamp, bolt pattern, bolt preloads, flange thickness, local frame stiffness, flatness and surface finish have not been designed.",
            "The 80 mm hub neck calculation is a simple nominal bending screen and is not a finished shaft design.",
            "The pivot yaw-lock pin is a position-lock placeholder only; its shear, bearing, impact and fail-safe behavior are not calculated.",
            "No fatigue/life calculation for oscillatory motion, lubrication, fretting, contamination, thermal, tolerance, stress/FEA or physical testing is complete."
        ],
        "outputs":{"gltf":str(GLTF.relative_to(ROOT)),"main":str(MAIN.relative_to(ROOT)),
            "top":str(TOP.relative_to(ROOT)),"board":str(BOARD.relative_to(ROOT)),
            "load_cases_csv":str(CSV.relative_to(ROOT))}
    }
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    with CSV.open("w",newline="") as f:
        fields=list(load_cases[0].keys())
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(load_cases)
    print(json.dumps(report,indent=2,ensure_ascii=False))
    print("CHECKS")
    for k,v in checks.items(): print(("PASS" if v else "FAIL"),k)
    print("CHECKS_PASSED",sum(checks.values()),"/",len(checks))
    print("INTEGRATION_READY",report["integration_ready"])

if __name__=="__main__": main()
