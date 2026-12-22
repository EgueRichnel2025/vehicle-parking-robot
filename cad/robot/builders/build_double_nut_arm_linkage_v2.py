#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric V2 CAD preview for the rail-clear double-nut deployment linkage."""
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
CAD.mkdir(parents=True, exist_ok=True)
RENDERS.mkdir(parents=True, exist_ok=True)
GLTF = CAD / "double_nut_arm_linkage_v2.gltf"
PNG = RENDERS / "double_nut_arm_linkage_v2.png"
BOARD = RENDERS / "double_nut_arm_linkage_v2_board.png"
REPORT = REPORT_DIR / "double_nut_arm_linkage_v2_report.json"

# Dimensions in mm; shared with simulation/experiments/integration/simulate_double_nut_arm_link_plan17_v2.py
PIVOT_X, PIVOT_Y, PIVOT_Z = 220.0, 168.0, 25.0
NUT_X, NUT_Y, NUT_Z = 90.0, 165.0, 90.0
PIN_R, PIN_RISE = 45.0, 65.0
LINK_L = math.hypot(PIVOT_X-NUT_X, PIVOT_Y+PIN_R-NUT_Y)
LEFT_STOWED_X = -PIVOT_X + PIN_R
NUT_X_STOWED = abs(LEFT_STOWED_X + math.sqrt(LINK_L**2 - (PIVOT_Y-NUT_Y)**2))
NUT_TRAVEL = NUT_X - NUT_X_STOWED
ARM_END = 796.0
RAIL_X, RAIL_Y, RAIL_Z = 560.0, 40.0, 46.0
RAIL_CY, RAIL_CZ = 128.0, 47.0

COLORS = {
    "base": (0.16,0.25,0.34), "rail": (0.30,0.40,0.49),
    "arm": (0.20,0.43,0.62), "extension": (0.69,0.75,0.80),
    "steel": (0.62,0.68,0.73), "orange": (0.92,0.34,0.10),
    "yellow": (0.96,0.69,0.12), "dark": (0.08,0.11,0.14),
    "mount": (0.39,0.49,0.57), "screw": (0.72,0.76,0.80)
}

def add_box(r, name, center, size, color, opacity=1.0, angle=0.0):
    src=vtk.vtkCubeSource()
    src.SetXLength(size[0]); src.SetYLength(size[1]); src.SetZLength(size[2])
    src.SetCenter(0,0,0); src.Update()
    m=vtk.vtkMatrix4x4(); m.Identity()
    a=math.radians(angle); c,s=math.cos(a),math.sin(a)
    m.SetElement(0,0,c); m.SetElement(0,1,-s)
    m.SetElement(1,0,s); m.SetElement(1,1,c)
    for i,v in enumerate(center): m.SetElement(i,3,float(v))
    tr=vtk.vtkTransform(); tr.SetMatrix(m)
    tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr); tf.SetInputConnection(src.GetOutputPort())
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(tf.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(name)
    p=actor.GetProperty(); p.SetColor(*color); p.SetOpacity(opacity)
    p.SetMetallic(.35); p.SetRoughness(.36); p.SetAmbient(.30); p.SetDiffuse(.85)
    r.AddActor(actor); return actor

def add_cylinder(r,name,center,radius,length,axis,color):
    src=vtk.vtkCylinderSource(); src.SetRadius(radius); src.SetHeight(length)
    src.SetResolution(40); src.CappingOn(); src.SetCenter(0,0,0); src.Update()
    tr=vtk.vtkTransform()
    if axis=="x": tr.RotateZ(-90)
    elif axis=="z": tr.RotateX(90)
    tr.Translate(*center)
    tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr); tf.SetInputConnection(src.GetOutputPort())
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(tf.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.SetObjectName(name)
    p=actor.GetProperty(); p.SetColor(*color); p.SetMetallic(.55); p.SetRoughness(.28)
    p.SetAmbient(.35); p.SetDiffuse(.9); r.AddActor(actor); return actor

def add_link(r,name,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy); angle=math.degrees(math.atan2(dy,dx))
    return add_box(r,name,((a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2),
                   (length,14,12),COLORS["orange"],1.0,angle)

def scene():
    win=vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetMultiSamples(0); win.SetSize(1600,1100)
    r=vtk.vtkRenderer(); r.SetBackground(0.91,0.94,0.97); r.SetBackground2(0.73,0.81,0.88)
    r.GradientBackgroundOn(); win.AddRenderer(r)
    for pos,intensity in [((900,-1200,1500),1.0),((-1000,900,900),.55)]:
        light=vtk.vtkLight(); light.SetLightTypeToSceneLight()
        light.SetPosition(*pos); light.SetFocalPoint(0,250,45); light.SetIntensity(intensity); r.AddLight(light)
    # Robot base and both side rails establish the packaging envelope.
    add_box(r,"base_lower",(0,0,22),(620,384,44),COLORS["base"])
    for sy in (-1,1):
        add_box(r,f"side_rail_{sy}",(0,sy*RAIL_CY,RAIL_CZ),
                (RAIL_X,RAIL_Y,RAIL_Z),COLORS["rail"])
    # The current linkage is shown on the +Y module side; the opposite side is mirrored.
    add_cylinder(r,"common_double_nut_screw",(0,NUT_Y,NUT_Z),8,360,"x",COLORS["screw"])
    for side,x in (("left",-NUT_X),("right",NUT_X)):
        add_box(r,f"nut_{side}",(x,NUT_Y,NUT_Z),(44,30,28),COLORS["yellow"])
        add_box(r,f"pivot_mount_bracket_{side}",(math.copysign(PIVOT_X, x),158,PIVOT_Z),
                (64,20,46),COLORS["mount"])
        # Pivot shaft plus a visible circular bearing boss.
        add_cylinder(r,f"arm_pivot_{side}",(x*PIVOT_X/NUT_X,PIVOT_Y,PIVOT_Z),
                     18,28,"z",COLORS["steel"])
        add_cylinder(r,f"arm_pivot_cap_{side}",(x*PIVOT_X/NUT_X,PIVOT_Y,PIVOT_Z+15),
                     12,5,"z",COLORS["yellow"])
        # Main and telescopic beam are shown at their deployed CAD extension.
        sx=math.copysign(PIVOT_X,x)
        add_box(r,f"support_arm_main_{side}",(sx,PIVOT_Y+150,18),(70,300,32),COLORS["arm"])
        telescopic_start=PIVOT_Y+300-100
        telescopic_length=ARM_END-telescopic_start
        add_box(r,f"support_arm_telescopic_{side}",
                (sx,(telescopic_start+ARM_END)/2,22),(62,telescopic_length,27),COLORS["extension"])
        add_box(r,f"telescopic_wear_strip_{side}",
                (sx,(telescopic_start+ARM_END)/2,36),(42,telescopic_length-48,4),COLORS["yellow"])
        # Pin riser is an explicit bracket, not a floating link end.
        add_box(r,f"arm_link_pin_riser_{side}",(sx,PIVOT_Y+PIN_R/2,PIVOT_Z+PIN_RISE/2),
                (24,32,PIN_RISE),COLORS["mount"])
        add_cylinder(r,f"arm_link_pin_{side}",(sx,PIVOT_Y+PIN_R,PIVOT_Z+PIN_RISE),
                     8,24,"x",COLORS["yellow"])
        nut=(x,NUT_Y,NUT_Z)
        arm_pin=(sx,PIVOT_Y+PIN_R,PIVOT_Z+PIN_RISE)
        add_link(r,f"connecting_link_{side}",nut,arm_pin)
    # Camera tuned to show the rails, the above-rail linkage plane and the long support arms.
    cam=r.GetActiveCamera(); cam.ParallelProjectionOn()
    cam.SetFocalPoint(0,390,48); cam.SetPosition(1550,-1050,1450)
    cam.SetViewUp(0,0,1); cam.SetParallelScale(940); r.ResetCameraClippingRange()
    return win,r

def save_png(win,path):
    win.Render()
    cap=vtk.vtkWindowToImageFilter(); cap.SetInput(win); cap.SetInputBufferTypeToRGBA()
    cap.ReadFrontBufferOff(); cap.Update()
    writer=vtk.vtkPNGWriter(); writer.SetFileName(str(path))
    writer.SetInputConnection(cap.GetOutputPort()); writer.Write()

def main():
    win,r=scene()
    save_png(win,PNG)
    exporter=vtk.vtkGLTFExporter(); exporter.SetRenderWindow(win)
    exporter.SetFileName(str(GLTF)); exporter.SetInlineData(True); exporter.Write()
    win.Finalize()

    board=Image.new("RGB",(1900,1230),(239,243,247))
    draw=ImageDraw.Draw(board)
    try:
        title=ImageFont.truetype("DejaVuSans-Bold.ttf",30)
        body=ImageFont.truetype("DejaVuSans.ttf",20)
    except OSError:
        title=body=ImageFont.load_default()
    draw.text((42,26),"DOUBLE-NUT ARM LINKAGE — V2 CAD PACKAGING",fill=(25,43,59),font=title)
    im=Image.open(PNG).convert("RGB"); im.thumbnail((1810,980))
    board.paste(im,((1900-im.width)//2,85))
    draw.rounded_rectangle((42,1080,1858,1200),radius=16,fill=(28,43,58))
    text=[
        f"Link: {LINK_L:.2f} mm  |  Nut travel: {NUT_TRAVEL:.2f} mm each  |  stowed nut gap: {2*(NUT_X-NUT_TRAVEL)-44:.2f} mm",
        "Screw/nuts: Y=165 mm, Z=90 mm  |  pivot: Y=168 mm  |  link-pin plane: Z=90 mm",
        "Concept geometry only: pivot bracket fastening, local rail reinforcement and transmission drive are not sized."
    ]
    for i,line in enumerate(text): draw.text((65,1095+i*30),line,fill=(244,248,251),font=body)
    board.save(BOARD)
    report={
        "model":"double_nut_arm_linkage_v2",
        "sources":["cad/robot/builders/build_tire_lift_mechanism_v1.py","simulation/experiments/integration/simulate_double_nut_arm_link_plan17_v2.py"],
        "dimensions_mm":{"pivot":[PIVOT_X,PIVOT_Y,PIVOT_Z],"nut_axis":[NUT_X,NUT_Y,NUT_Z],
            "arm_pin_radius":PIN_R,"arm_pin_riser":PIN_RISE,"link_length":LINK_L,
            "nut_travel_each":NUT_TRAVEL,"final_nut_separation":2*(NUT_X-NUT_TRAVEL)},
        "clearance_screen_mm":{"screw_to_rail_y":NUT_Y-8-148,"nut_to_rail_y":NUT_Y-15-148,
            "nut_to_rail_z":NUT_Z-14-70,"link_to_rail_top":NUT_Z-6-70,
            "pivot_to_rail_y":PIVOT_Y-18-148,"arm_to_rail_y":PIVOT_Y-148},
        "outputs":{"gltf":str(GLTF.relative_to(ROOT)),"png":str(PNG.relative_to(ROOT)),
            "board":str(BOARD.relative_to(ROOT))},
        "limitations":["Visual CAD proxy, not production drawings.","Pivot bracket requires structural sizing and rail reinforcement detail.",
            "Drive motor/reducer mounting and shaft routing not redesigned in this revision.",
            "No stress, fatigue, bearing, tolerance-stack or physical validation."]
    }
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(report,indent=2,ensure_ascii=False))

if __name__=="__main__": main()
