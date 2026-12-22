#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""3D keyframe animation of the two-robot / four-wheel tread-lift sequence.
Kinematic concept model only; no rigid-body/contact solver is used.
"""
from pathlib import Path
import csv, json, math
import vtk
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"simulation/results"; FRAMES=OUT/"tire_lift_frames_v1"
ANIM=ROOT/"assets/animations"; RENDERS=ROOT/"assets/renders"
for d in (OUT,FRAMES,ANIM,RENDERS): d.mkdir(parents=True,exist_ok=True)
AXLES={"front":1360.0,"rear":-1360.0}
TRACK={"front":1593.0,"rear":1603.0}
TYRE_R=317.25; TYRE_W=195.0; ARM_X=(-220.0,220.0)
REACH=668.0; LIFT_MAX=40.0; WEDGE_ANGLE=math.radians(8)
ROLLER_R=15.0
TREAD_CONTACT_X=220.0
ROLLER_X_OFFSET=TREAD_CONTACT_X*(TYRE_R+ROLLER_R)/TYRE_R
ROLLER_Z0=TYRE_R-math.sqrt((TYRE_R+ROLLER_R)**2-ROLLER_X_OFFSET**2)
ROLLER_LENGTH=65.0
FRAME=(0.18,0.29,0.38); FRAME2=(0.33,0.45,0.54)
STEEL=(0.68,0.73,0.77); DARK=(0.05,0.07,0.09)
ORANGE=(0.91,0.34,0.09); YELLOW=(0.96,0.68,0.10)
RUBBER=(0.08,0.10,0.12); RIM=(0.63,0.69,0.73)

def style(a,color,opacity=1.0,metal=0.0):
    p=a.GetProperty(); p.SetColor(*color); p.SetOpacity(opacity); p.SetMetallic(metal)
    p.SetRoughness(0.42); p.SetAmbient(0.28); p.SetDiffuse(0.82); return a

def box(r,name,c,size,color,opacity=1.0,metal=0.0):
    s=vtk.vtkCubeSource(); s.SetCenter(*c); s.SetXLength(size[0]); s.SetYLength(max(size[1],0.5)); s.SetZLength(size[2])
    m=vtk.vtkPolyDataMapper(); m.SetInputConnection(s.GetOutputPort())
    a=vtk.vtkActor(); a.SetMapper(m); a.SetObjectName(name); style(a,color,opacity,metal); r.AddActor(a); return a

def cyl(r,name,c,rad,length,axis,color,opacity=1.0,metal=0.0):
    s=vtk.vtkCylinderSource(); s.SetRadius(rad); s.SetHeight(length); s.SetResolution(24); s.CappingOn()
    tf=vtk.vtkTransform()
    if axis=="x": tf.RotateZ(-90)
    elif axis=="z": tf.RotateX(90)
    tf.Translate(*c)
    f=vtk.vtkTransformPolyDataFilter(); f.SetTransform(tf); f.SetInputConnection(s.GetOutputPort())
    m=vtk.vtkPolyDataMapper(); m.SetInputConnection(f.GetOutputPort())
    a=vtk.vtkActor(); a.SetMapper(m); a.SetObjectName(name); style(a,color,opacity,metal); r.AddActor(a); return a

def wedge(r,x,side,lift):
    if lift<0.25: return
    run=lift/math.tan(WEDGE_ANGLE); inner=side*(796-run); outer=side*796
    x0=x-34; x1=x+34; z=4
    pts=vtk.vtkPoints()
    for v in ((x0,inner,z),(x0,outer,z),(x0,outer,z+lift),
              (x1,inner,z),(x1,outer,z),(x1,outer,z+lift)): pts.InsertNextPoint(*v)
    cells=vtk.vtkCellArray()
    for ids in ([0,1,2],[3,5,4],[0,3,4,1],[1,4,5,2],[0,2,5,3]):
        f=vtk.vtkPolygon(); f.GetPointIds().SetNumberOfIds(len(ids))
        for j,k in enumerate(ids): f.GetPointIds().SetId(j,k)
        cells.InsertNextCell(f)
    pd=vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(cells)
    m=vtk.vtkPolyDataMapper(); m.SetInputData(pd)
    a=vtk.vtkActor(); a.SetMapper(m); style(a,ORANGE,1,0.2); r.AddActor(a)

def base(r,ax):
    box(r,"robot_chassis",(ax,0,22),(620,384,44),FRAME,1,0.2)
    for sy in (-1,1):
        box(r,"side_rail",(ax,sy*128,47),(560,40,46),FRAME2,1,0.2)
        box(r,"power_pack",(ax,sy*128,22),(190,30,28),DARK,1,0.3)
    for sx in (-1,1):
        box(r,"end_tie",(ax+sx*280,0,30),(60,380,36),FRAME2,1,0.2)
        for sy in (-1,1): cyl(r,"traction_wheel",(ax+sx*180,sy*170,45),45,44,"y",DARK,1,0.2)

def wheel_module(r,ax,side,track,deploy,lift,lock):
    ty=side*track/2
    box(r,"lift_motor",(ax,side*190,49),(86,68,58),DARK,1,0.3)
    box(r,"lift_reducer",(ax,side*250,43),(62,48,48),FRAME2,1,0.3)
    box(r,"deployment_motor",(ax,side*70,66),(72,54,42),DARK,1,0.3)
    for arm_i,lx in enumerate(ARM_X):
        x=ax+lx; roller_x=ax+math.copysign(ROLLER_X_OFFSET,lx); reach=REACH*deploy
        main=min(300.0,reach); ext=max(0.0,reach-main); tip=128.0+reach
        if deploy<0.12:
            alpha=1.0-deploy/0.12
            box(r,"folded_arm_package",(x,side*118,24),(118,54,18),FRAME2,alpha,0.2)
            box(r,"folded_roller_head",(x,side*150,39),(66,46,12),YELLOW,alpha,0.2)
        if main>1: box(r,"primary_arm",(x,side*(128+main/2),20),(70,main,32),(0.28,0.43,0.56),1,0.25)
        if ext>1:
            box(r,"telescopic_arm",(x,side*(128+main+ext/2),22),(62,ext,27),(0.88,0.58,0.14),1,0.5)
            box(r,"wear_strip",(x,side*(128+main+ext/2),36),(42,ext*0.86,4),YELLOW,1,0.1)
        hy=side*tip; cz=10+lift; rz=ROLLER_Z0+lift
        for dx in (-40,40):
            box(r,"roller_carriage_crossbar",(x+dx,hy,cz),(12,195,12),FRAME2,1,0.25)
        for j,off in enumerate((-65.0,0.0,65.0)):
            yy=hy+side*off
            cyl(r,"tread_support_roller",(roller_x,yy,rz),ROLLER_R,ROLLER_LENGTH,"y",STEEL,1,0.7)
            for end_y in (yy-ROLLER_LENGTH/2,yy+ROLLER_LENGTH/2):
                box(r,"roller_bearing",(roller_x,end_y,rz),(22,12,24),FRAME2,1,0.3)
        for dx in (-60,60):
            cyl(r,"vertical_guide",(x+dx,hy,30+lift),7,56,"z",STEEL,1,0.7)
            box(r,"guide_bushing",(x+dx,hy,18+lift),(22,26,18),YELLOW,1,0.2)
        wedge(r,x,side,lift)
        if lift>0.25:
            run=lift/math.tan(WEDGE_ANGLE); sm=side*(796-run/2)
            cyl(r,"TR24x5_wedge_screw",(x,sm,10),8,285,"y",STEEL,1,0.75)
            box(r,"moving_wedge_nut",(x,sm,19),(30,34,20),YELLOW,1,0.2)
        if lock>0:
            box(r,"lock_clevis",(x+66,hy,57+lift),(26,34,28),FRAME,1,0.3)
            cyl(r,"mechanical_lock_pin",(x+92-26*lock,hy,57+lift),8,44,"x",YELLOW,1,0.7)
        stop=box(r,"tyre_retention_stop",(x,side*(tip+104),rz+8),
                 (66,44*(1-lock)+10*lock,10+48*lock),YELLOW,1,0.25)
    z=TYRE_R+lift
    cyl(r,"tyre",(ax,ty,z),TYRE_R,TYRE_W,"y",RUBBER,1,0)
    cyl(r,"wheel_rim",(ax,side*(abs(ty)+88),z),145,5,"y",RIM,1,0.4)

def at(t):
    if t<3: return "DEPLOY",min(1,t/3),0.0,0.0
    if t<3.5: return "CONTACT",1.0,0.0,0.0
    if t<11.5: return "LIFT",1.0,min(40,(t-3.5)*5),0.0
    if t<12.3: return "LOCK",1.0,40.0,min(1,(t-11.5)/0.8)
    return "READY",1.0,40.0,1.0

def render(t,index):
    state,deploy,lift,lock=at(t)
    win=vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetMultiSamples(0); win.SetSize(1100,820)
    r=vtk.vtkRenderer(); r.SetBackground(0.94,0.96,0.98); r.SetBackground2(0.78,0.85,0.90); r.GradientBackgroundOn(); win.AddRenderer(r)
    light=vtk.vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(5200,-6400,7600); light.SetFocalPoint(0,0,400); light.SetIntensity(0.95); r.AddLight(light)
    # Simplified transparent sedan envelope; detailed Elantra reference remains in CAD.
    box(r,"vehicle_lower_body",(0,0,590),(4320,1710,250),(0.42,0.53,0.62),0.055,0.15)
    box(r,"vehicle_cabin",(80,0,850),(2200,1450,340),(0.35,0.48,0.58),0.04,0.1)
    box(r,"floor",(0,0,-12),(6200,3000,20),(0.78,0.81,0.84),1,0)
    for axle,ax in AXLES.items():
        base(r,ax)
        for side in (-1,1): wheel_module(r,ax,side,TRACK[axle],deploy,lift,lock)
    cam=r.GetActiveCamera(); cam.ParallelProjectionOn()
    cam.SetFocalPoint(0,0,470); cam.SetPosition(5700,-7800,6100); cam.SetViewUp(0,0,1)
    cam.SetParallelScale(3000); r.ResetCameraClippingRange()
    title=vtk.vtkTextActor(); title.SetInput("PARKING ROBOT — 2 ROBOTS / 4 WHEELS")
    title.SetDisplayPosition(22,780); title.GetTextProperty().SetFontSize(23); title.GetTextProperty().SetBold(True); title.GetTextProperty().SetColor(0.05,0.09,0.13); r.AddViewProp(title)
    labels={"DEPLOY":"1  DEPLOY ARMS","CONTACT":"2  CONFIRM TREAD CONTACT",
            "LIFT":"3  RAISE ALL FOUR WHEELS","LOCK":"4  ENGAGE MECHANICAL LOCKS",
            "READY":"5  READY — TRANSLATION PERMITTED"}
    sub=vtk.vtkTextActor(); sub.SetInput(f"{labels[state]} | t={t:04.1f}s | lift={lift:04.1f}/40mm | arm extension={deploy*100:03.0f}%")
    sub.SetDisplayPosition(22,748); sub.GetTextProperty().SetFontSize(16); sub.GetTextProperty().SetColor(0.12,0.18,0.23); r.AddViewProp(sub)
    win.Render()
    cap=vtk.vtkWindowToImageFilter(); cap.SetInput(win); cap.SetInputBufferTypeToRGB(); cap.ReadFrontBufferOff(); cap.Update()
    path=FRAMES/f"frame_{index:03d}.png"
    wr=vtk.vtkPNGWriter(); wr.SetFileName(str(path)); wr.SetInputConnection(cap.GetOutputPort()); wr.Write()
    win.Finalize()
    return path,state,deploy,lift,lock

def main():
    timeline=[]; dt=0.25; duration=13.0; ts=[round(i*dt,2) for i in range(int(duration/dt)+1)]
    for i,t in enumerate(ts):
        path,state,dep,lift,lock=render(t,i)
        timeline.append({"time_s":t,"state":state,"arm_extension_fraction":round(dep,4),
            "lift_mm":round(lift,3),"lock_fraction":round(lock,3),"frame":str(path.relative_to(ROOT))})
        if i%8==0: print(f"Rendered {i+1}/{len(ts)} frames | t={t:.2f}s | {state} | lift={lift:.1f}mm",flush=True)
    with (OUT/"tire_lift_kinematics_v1.csv").open("w",newline="",encoding="utf-8") as f:
        wr=csv.DictWriter(f,fieldnames=list(timeline[0])); wr.writeheader(); wr.writerows(timeline)
    imgs=[Image.open(ROOT/x["frame"]).convert("RGB") for x in timeline]
    imgs[0].save(ANIM/"vehicle_lift_sequence_v1.gif",save_all=True,append_images=imgs[1:],duration=140,loop=0,optimize=True)
    picks=[0,12,14,26,46,49,52]; board=Image.new("RGB",(1640,3*445),(238,243,247)); draw=ImageDraw.Draw(board)
    try: font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",18)
    except OSError: font=ImageFont.load_default()
    for j,i in enumerate(picks):
        im=imgs[i].copy(); im.thumbnail((540,400)); col=j%3; row=j//3; x=20+col*545; y=12+row*445
        board.paste(im,(x,y+32)); q=timeline[i]
        draw.text((x,y),f"t={q['time_s']:.2f}s — {q['state']} — levée {q['lift_mm']:.1f}mm",font=font,fill=(20,40,55))
    board.save(RENDERS/"vehicle_lift_sequence_storyboard_v1.jpg",quality=92)
    summary={"model":"parametric 3D kinematic animation; simplified vehicle envelope",
      "frames":len(timeline),"time_step_s":dt,"simulated_duration_s":duration,
      "sequence":{"deployment_s":3.0,"contact_confirmation_s":0.5,"lift_speed_mm_s":5.0,
        "lift_mm":40.0,"lift_time_s":8.0,"lock_time_s":0.8,
        "synchronization":"same ideal command applied to all four wheel cassettes"},
      "checks":{"four_wheel_modules":4,"maximum_lift_mm":max(x["lift_mm"] for x in timeline),
        "final_state":timeline[-1]["state"],"final_lock_fraction":timeline[-1]["lock_fraction"]},
      "outputs":{"gif":"assets/animations/vehicle_lift_sequence_v1.gif",
        "storyboard":"assets/renders/vehicle_lift_sequence_storyboard_v1.jpg",
        "csv":"simulation/results/tire_lift_kinematics_v1.csv"},
      "limitations":["Kinematic visualization only: no rigid-body dynamics or collision/contact solver.",
        "Car body is a transparent simplified envelope; detailed Elantra reference remains separate.",
        "Arm deployment, tyre lift and wedge insertion are parameterized geometry, not a constrained CAD joint solve.",
        "All modules receive identical ideal commands; actuator mismatch, backlash, floor unevenness and suspension compliance are not solved.",
        "GIF playback is accelerated, not real-time.",
        "The animation uses its own time profile aligned to the nominal supervisor sequence; it does not yet call LiftSupervisor directly."]}
    (OUT/"tire_lift_kinematics_summary_v1.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    assert timeline[-1]["state"]=="READY" and timeline[-1]["lift_mm"]==40 and timeline[-1]["lock_fraction"]==1
    print(json.dumps(summary,indent=2,ensure_ascii=False))

if __name__=="__main__": main()
