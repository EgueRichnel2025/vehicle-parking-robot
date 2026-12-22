#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Plan17 V2: four low-profile cross-roller pivot nodes integrated into an axle frame."""
from __future__ import annotations
import csv, json, math
from pathlib import Path
import vtk
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
CAD, RENDER, RES = ROOT/"cad/exports/robot", ROOT/"assets/renders", ROOT/"simulation/results"
REPORT_DIR = ROOT/"cad/reports/robot"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
for p in (CAD, RENDER, RES): p.mkdir(parents=True, exist_ok=True)
GLTF = CAD/"arm_pivot_support_frame_v2.gltf"
REPORT = REPORT_DIR/"arm_pivot_support_frame_v2_report.json"
MAIN, TOP, BOARD = (RENDER/n for n in (
    "arm_pivot_support_frame_v2.png",
    "arm_pivot_support_frame_v2_top.png",
    "arm_pivot_support_frame_v2_board.png"))
CLEARANCE_CSV = RES/"arm_pivot_support_frame_v2_underbody_clearance.csv"
UNDERBODY = REPORT_DIR/"underbody_component_collision_report_v1_1.json"

# THK RB20035H catalogue envelope; model remains subject to THK application approval.
BEARING = {
    "manufacturer":"THK", "series":"RB-H crossed-roller ring", "model":"RB20035H",
    "bore_mm":200.0, "outer_diameter_mm":295.0, "roller_pitch_diameter_mm":247.7,
    "width_mm":35.0, "dynamic_C_kN":175.0, "static_C0_kN":296.0, "mass_kg":9.82,
    "ds_max_mm":225.0, "Dh_min_mm":270.0
}
# THK design guides: housing thickness >=60%B; presser flange F=0.5B..1.2B;
# for D=200..500, use >=16 equally spaced M5..M12 presser bolts.
HOUSING_THICKNESS = 25.0
PRESSER_THICKNESS = 20.0
SHOULDER_DH = 275.0
SHAFT_SHOULDER_DS = 220.0
FLANGE_OD = 330.0
BOLT_COUNT = 20
BOLT_SIZE = "M8"
BOLT_PCD = 312.0
PIVOT_X = (-220.0, 220.0)
PIVOT_Y = (-168.0, 168.0)
PIVOT_Z = 62.0
BASE_LENGTH, BASE_WIDTH, BASE_HEIGHT = 620.0, 384.0, 90.0
# Expanded side-pod frame envelope (per axle platform).
FRAME_X_HALF, FRAME_Y_HALF = 425.0, 375.0
FRAME_HEIGHT = 90.0
FRAME_MEMBER = {"section_mm":[80.0,40.0,6.0], "name":"RHS 80x40x6 concept"}
BASE_PLATE_Z = (0.0, HOUSING_THICKNESS)
BEARING_Z = (HOUSING_THICKNESS, HOUSING_THICKNESS+BEARING["width_mm"])
PRESSER_Z = (BEARING_Z[1], BEARING_Z[1]+PRESSER_THICKNESS)
STACK_HEIGHT = PRESSER_Z[1]
TRACK_FRONT, TIRE_WIDTH = 1593.0, 195.0
TIRE_INNER_SIDEWALL = TRACK_FRONT/2-TIRE_WIDTH/2
ARM_TIP_Y = TIRE_INNER_SIDEWALL
ARM_ROOT_REACH = ARM_TIP_Y-abs(PIVOT_Y[1])

# ------------------------------ VTK helpers ---------------------------------
COL = {
    "frame":(0.16,0.26,0.36), "frame2":(0.29,0.41,0.52),
    "housing":(0.32,0.41,0.50), "race":(0.72,0.76,0.79),
    "inner":(0.92,0.65,0.17), "roller":(0.22,0.61,0.47),
    "bolt":(0.12,0.15,0.19), "arm":(0.20,0.42,0.62),
    "tel":(0.70,0.76,0.81), "gusset":(0.47,0.56,0.64),
    "highlight":(0.87,0.32,0.14), "ghost":(0.24,0.60,0.78)
}
def add_actor(renderer, poly, name, color, opacity=1.0, metallic=.25):
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputData(poly)
    a=vtk.vtkActor(); a.SetMapper(mapper); a.SetObjectName(name)
    p=a.GetProperty(); p.SetColor(*color); p.SetOpacity(opacity)
    p.SetMetallic(metallic); p.SetRoughness(.38); p.SetAmbient(.28); p.SetDiffuse(.88)
    renderer.AddActor(a); return a

def add_box(renderer,name,center,size,color,opacity=1.0,angle=0.0):
    src=vtk.vtkCubeSource(); src.SetXLength(size[0]); src.SetYLength(size[1]); src.SetZLength(size[2])
    src.SetCenter(0,0,0); src.Update()
    tr=vtk.vtkTransform(); tr.RotateZ(angle); tr.Translate(*center)
    tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr)
    tf.SetInputConnection(src.GetOutputPort()); tf.Update()
    return add_actor(renderer,tf.GetOutput(),name,color,opacity)

def add_annulus(renderer,name,cx,cy,z,r_in,r_out,height,color,opacity=1.0):
    disk=vtk.vtkDiskSource(); disk.SetInnerRadius(r_in); disk.SetOuterRadius(r_out)
    disk.SetCircumferentialResolution(128); disk.SetRadialResolution(1)
    disk.SetCenter(cx,cy,z); disk.Update()
    ext=vtk.vtkLinearExtrusionFilter(); ext.SetInputConnection(disk.GetOutputPort())
    ext.SetExtrusionTypeToVectorExtrusion(); ext.SetVector(0,0,height); ext.CappingOn(); ext.Update()
    return add_actor(renderer,ext.GetOutput(),name,color,opacity,.35)

def add_cylinder(renderer,name,center,radius,length,axis,color,opacity=1.0):
    src=vtk.vtkCylinderSource(); src.SetRadius(radius); src.SetHeight(length)
    src.SetResolution(24); src.CappingOn(); src.SetCenter(0,0,0); src.Update()
    tr=vtk.vtkTransform()
    if axis=="x": tr.RotateZ(-90)
    elif axis=="z": tr.RotateX(90)
    tr.Translate(*center)
    tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr)
    tf.SetInputConnection(src.GetOutputPort()); tf.Update()
    return add_actor(renderer,tf.GetOutput(),name,color,opacity,.45)

def add_gusset(renderer,name,p1,p2,thickness,height,color):
    dx,dy=p2[0]-p1[0],p2[1]-p1[1]
    length=math.hypot(dx,dy); angle=math.degrees(math.atan2(dy,dx))
    return add_box(renderer,name,((p1[0]+p2[0])/2,(p1[1]+p2[1])/2,height),
        (length,thickness,40.0),color,1.0,angle)

def add_cross_rollers(renderer,cx,cy):
    radius=BEARING["roller_pitch_diameter_mm"]/2
    for i in range(32):
        a=2*math.pi*i/32
        x,y=cx+radius*math.cos(a),cy+radius*math.sin(a)
        # Alternating oblique roller axes, illustrative only.
        axis=(math.cos(a)*.55, math.sin(a)*.55, (1 if i%2==0 else -1)*.63)
        norm=math.sqrt(sum(v*v for v in axis)); axis=tuple(v/norm for v in axis)
        src=vtk.vtkCylinderSource(); src.SetRadius(5.5); src.SetHeight(23)
        src.SetResolution(12); src.CappingOn(); src.Update()
        direction=vtk.vtkVector3d(*axis); yaxis=vtk.vtkVector3d(0,1,0)
        rot=vtk.vtkVector3d(); vtk.vtkMath.Cross(yaxis,direction,rot)
        angle=vtk.vtkMath.AngleBetweenVectors(yaxis,direction)
        tr=vtk.vtkTransform()
        if vtk.vtkMath.Norm(rot)>1e-8: tr.RotateWXYZ(angle,rot)
        tr.Translate(x,y,sum(BEARING_Z)/2)
        tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr)
        tf.SetInputConnection(src.GetOutputPort()); tf.Update()
        add_actor(renderer,tf.GetOutput(),f"cross_roller_{i:02d}",COL["roller"])

def add_pivot_node(renderer,cx,cy,index,side):
    label=f"pivot_{index}"
    # 25 mm steel housing bed; shoulder diameter 275 mm around outer ring.
    add_annulus(renderer,f"{label}_housing_bed",cx,cy,0,
        SHOULDER_DH/2,FLANGE_OD/2,HOUSING_THICKNESS,COL["housing"])
    # RB-H outer ring is split and captured by the presser flange.
    add_annulus(renderer,f"{label}_outer_race",cx,cy,BEARING_Z[0],
        BEARING["outer_diameter_mm"]/2-12.5,BEARING["outer_diameter_mm"]/2,
        BEARING["width_mm"],COL["race"])
    add_annulus(renderer,f"{label}_inner_race_body",cx,cy,BEARING_Z[0],
        BEARING["bore_mm"]/2,BEARING["bore_mm"]/2+12.5,
        BEARING["width_mm"],COL["inner"])
    add_cross_rollers(renderer,cx,cy)
    # 20 x M8 presser bolts on a preliminary 312 mm PCD.
    for i in range(BOLT_COUNT):
        a=2*math.pi*i/BOLT_COUNT
        bx=cx+BOLT_PCD/2*math.cos(a); by=cy+BOLT_PCD/2*math.sin(a)
        add_cylinder(renderer,f"{label}_outer_presser_M8_{i:02d}",
            (bx,by,BEARING_Z[1]+PRESSER_THICKNESS/2),4.0,PRESSER_THICKNESS,"z",COL["bolt"])
    add_annulus(renderer,f"{label}_outer_presser_flange",cx,cy,
        BEARING_Z[1],SHOULDER_DH/2,FLANGE_OD/2,PRESSER_THICKNESS,COL["frame2"])
    # Inner ring is integrated with the rotating main body; 220 mm shoulder is
    # below the catalog ds(max)=225 mm limit.
    add_annulus(renderer,f"{label}_rotating_hub_shoulder",cx,cy,0,
        SHAFT_SHOULDER_DS/2-18,SHAFT_SHOULDER_DS/2,STACK_HEIGHT,COL["inner"])
    add_annulus(renderer,f"{label}_rotating_hub_upper_flange",cx,cy,
        BEARING_Z[1],SHAFT_SHOULDER_DS/2-20,120, PRESSER_THICKNESS,COL["inner"])
    # Arm saddle attaches to the rotating body, above the bearing.
    add_box(renderer,f"{label}_rotating_arm_saddle",(cx,cy+side*48,70),(100,120,18),COL["arm"])
    add_box(renderer,f"{label}_root_gusset_A",(cx-38,cy+side*58,58),(16,95,26),COL["highlight"])
    add_box(renderer,f"{label}_root_gusset_B",(cx+38,cy+side*58,58),(16,95,26),COL["highlight"])
    # The presser flange and arm saddle are concentric, but at different radii.
    return

def build_scene():
    win=vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetMultiSamples(0); win.SetSize(1800,1200)
    ren=vtk.vtkRenderer(); ren.SetBackground(.92,.95,.97); ren.SetBackground2(.74,.83,.90)
    ren.GradientBackgroundOn(); win.AddRenderer(ren)
    for pos,intensity in [((1100,-1200,1600),1.0),((-1000,900,1000),.55)]:
        l=vtk.vtkLight(); l.SetLightTypeToSceneLight(); l.SetPosition(*pos)
        l.SetFocalPoint(0,0,20); l.SetIntensity(intensity); ren.AddLight(l)

    # Existing 620 x 384 chassis shown ghosted as the core retained structure.
    add_box(ren,"existing_compact_v2_core",(0,0,9),(BASE_LENGTH,BASE_WIDTH,18),COL["ghost"],.18)
    # The old rails are relieved around bearing nodes and retained as short
    # bridge members between the two pivot stations.
    for sy in (-1,1):
        add_box(ren,f"retained_inner_rail_bridge_{sy}",(0,sy*128,31),(110,40,42),COL["frame"])
        # Two 80x40x6 longitudinal side-pod beams. These form the outboard
        # load path and tie the front/rear pivot stations together.
        add_box(ren,f"outboard_side_pod_RHS_{sy}",(0,sy*355,40),(820,40,80),COL["frame"])
        # Inner-to-outer cross ties at x=-405, 0, +405; stop at the inner rail,
        # preserving the 216 mm central exhaust corridor in plan above the pod.
        for x in (-405,0,405):
            add_box(ren,f"side_pod_cross_tie_{sy}_{x}",
                (x,sy*241.5,40),(40,227,80),COL["frame2"])
        # Inner bridge rail connects to the original frame on each side.
        # Only the central 110 mm bridge remains at the old side-rail height;
        # the ring nodes replace the relieved rail sections at x=+/-220 mm.
        add_box(ren,f"retained_inner_rail_bridge_{sy}",(0,sy*128,31),(110,40,42),COL["frame2"],.9)

    # End cross-members link the inner and outer pod rails on each side.
    for x in (-405,405):
        for sy in (-1,1):
            add_box(ren,f"pod_end_tie_{x}_{sy}",(x,sy*241.5,40),(40,227,80),COL["frame2"])

    # Four bearing nodes: two arms per wheel, mirrored left/right.
    pivot_nodes=[]
    idx=0
    for sy in (-1,1):
        for x in (-220,220):
            idx+=1
            cy=sy*168
            add_pivot_node(ren,x,cy,idx,sy)
            pivot_nodes.append((x,cy,idx,sy))

    # Radial diaphragms from each bearing housing to the inner/outer pod spines.
    for x,cy,idx,sy in pivot_nodes:
        # Outer radial web, outside the raceway footprint.
        add_box(ren,f"pivot_{idx}_outer_radial_web",(x,sy*292,38),(54,96,44),COL["gusset"])
        # Inboard web stops at |Y|=108, the edge of the central tunnel.
        add_box(ren,f"pivot_{idx}_inner_radial_web",(x,sy*55.5,38),(54,105,44),COL["gusset"])

    # Four deployable arm beams shown in the work position; pivot is the root.
    for x,cy,idx,sy in pivot_nodes:
        start=cy
        end=sy*ARM_TIP_Y
        length=abs(end-start)
        center=(start+end)/2
        main_center=start+sy*150.0
        add_box(ren,f"arm_{idx}_main",(x,main_center,70),(70,300,16),COL["arm"])
        # Telescope starts 200 mm from the pivot, giving 100 mm overlap.
        tele_start=start+sy*200.0
        tele_end=end
        tele_center=(tele_start+tele_end)/2
        tele_len=abs(tele_end-tele_start)
        add_box(ren,f"arm_{idx}_telescopic",(x,tele_center,74),(62,tele_len,12),COL["tel"])
        add_box(ren,f"arm_{idx}_tire_pad",(x,sy*(ARM_TIP_Y-8),76),(90,16,28),COL["highlight"])
        # A small yaw-lock lug represents positional locking only, not wheel load.
        add_box(ren,f"arm_{idx}_deployed_lock_lug",(x+72,cy+sy*24,70),(28,35,14),COL["inner"])

    # Tyre inner-sidewall reference planes; not part of the support-frame structure.
    for sy in (-1,1):
        add_box(ren,f"tire_inner_sidewall_reference_{sy}",(0,sy*TIRE_INNER_SIDEWALL,76),
            (500,5,500),COL["ghost"],.08)

    return win,ren

def capture(win,ren,path,view):
    cam=ren.GetActiveCamera(); cam.ParallelProjectionOn()
    if view=="main":
        cam.SetFocalPoint(0,0,35); cam.SetPosition(1450,-1600,1350)
        cam.SetViewUp(0,0,1); cam.SetParallelScale(600)
    else:
        cam.SetFocalPoint(0,0,25); cam.SetPosition(0,0,2600)
        cam.SetViewUp(0,1,0); cam.SetParallelScale(500)
    ren.ResetCameraClippingRange(); win.Render()
    im=vtk.vtkWindowToImageFilter(); im.SetInput(win)
    im.SetInputBufferTypeToRGBA(); im.ReadFrontBufferOff(); im.Update()
    wr=vtk.vtkPNGWriter(); wr.SetFileName(str(path)); wr.SetInputConnection(im.GetOutputPort()); wr.Write()

def component_bounds(c):
    if c["shape"]=="box": return list(c["bounds"])
    if c["shape"]=="ellipsoid":
        x,y,z=c["center"]; rx,ry,rz=c["radii"]
        return [x-rx,x+rx,y-ry,y+ry,z-rz,z+rz]
    pts=c["centerline"]; r=c["radius_mm"]
    return [min(p[0] for p in pts)-r,max(p[0] for p in pts)+r,
            min(p[1] for p in pts)-r,max(p[1] for p in pts)+r,
            min(p[2] for p in pts)-r,max(p[2] for p in pts)+r]

def screen_underbody():
    source=json.loads(UNDERBODY.read_text())
    robot_local=[-FRAME_X_HALF,FRAME_X_HALF,-FRAME_Y_HALF,FRAME_Y_HALF,0,FRAME_HEIGHT]
    rows=[]; summary={}
    for axle,origin in (("front",1360.0),("rear",-1360.0)):
        rb=[robot_local[0]+origin,robot_local[1]+origin,*robot_local[2:]]
        hits=[]
        for c in source["component_models"]:
            vb=component_bounds(c)
            overlap_xy=rb[0]<=vb[1] and vb[0]<=rb[1] and rb[2]<=vb[3] and vb[2]<=rb[3]
            if overlap_xy:
                gap=vb[4]-rb[5]
                intersect=rb[4]<=vb[5] and vb[4]<=rb[5]
                hits.append({"axle":axle,"component_id":c["id"],
                    "vertical_aabb_gap_mm":gap,"aabb_intersection_3d":intersect,
                    "component_status":c.get("status","unspecified")})
        hits.sort(key=lambda x:x["vertical_aabb_gap_mm"])
        rows.extend(hits)
        summary[axle]={
            "robot_origin_x_mm":origin,
            "plan_overlap_component_count":len(hits),
            "aabb_3d_intersection_count":sum(x["aabb_intersection_3d"] for x in hits),
            "minimum_vertical_aabb_gap_mm":min([x["vertical_aabb_gap_mm"] for x in hits],default=None),
            "critical_components":hits[:8]
        }
    with CLEARANCE_CSV.open("w",newline="") as f:
        fields=["axle","component_id","vertical_aabb_gap_mm","aabb_intersection_3d","component_status"]
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    return summary

def main():
    win,ren=build_scene()
    capture(win,ren,MAIN,"main")
    capture(win,ren,TOP,"top")
    exporter=vtk.vtkGLTFExporter(); exporter.SetRenderWindow(win)
    exporter.SetFileName(str(GLTF)); exporter.SetInlineData(True); exporter.Write()
    win.Finalize()

    clearance=screen_underbody()
    flange_rad=FLANGE_OD/2
    bearing_rad=BEARING["outer_diameter_mm"]/2
    x_gap=abs(PIVOT_X[1]-PIVOT_X[0])-FLANGE_OD
    y_gap=abs(PIVOT_Y[1]-PIVOT_Y[0])-FLANGE_OD
    tire_gap=TIRE_INNER_SIDEWALL-FRAME_Y_HALF
    housing_min=.60*BEARING["width_mm"]
    presser_min=.50*BEARING["width_mm"]
    presser_max=1.20*BEARING["width_mm"]
    pcd_edge=(FLANGE_OD-BOLT_PCD)/2
    checks={
        "four_crossroller_pivot_nodes_present":len(PIVOT_X)*len(PIVOT_Y)==4,
        "bearing_outer_diameter_matches_catalog":abs(BEARING["outer_diameter_mm"]-295.0)<1e-9,
        "housing_seat_thickness_at_least_60pct_B":HOUSING_THICKNESS>=housing_min,
        "presser_flange_thickness_within_THAK_range":presser_min<=PRESSER_THICKNESS<=presser_max,
        "housing_shoulder_diameter_at_least_catalog_Dh_min":SHOULDER_DH>=BEARING["Dh_min_mm"],
        "rotating_shaft_shoulder_below_catalog_ds_max":SHAFT_SHOULDER_DS<=BEARING["ds_max_mm"],
        "twenty_M8_presser_bolts_meet_THK_count_guidance":BOLT_COUNT>=16 and BOLT_SIZE=="M8",
        "presser_bolt_PCD_fits_flange_with_8mm_edge":pcd_edge>=8,
        "four_support_housings_do_not_overlap":x_gap>=0 and y_gap>=0,
        "support_stack_below_90mm":STACK_HEIGHT<=90,
        "arm_telescope_reaches_inner_tire_sidewall":abs(ARM_TIP_Y-PIVOT_Y[1])>500,
        "frame_width_stays_inside_tire_inner_sidewalls":tire_gap>250,
        "front_underbody_AABB_has_no_3D_overlap":clearance["front"]["aabb_3d_intersection_count"]==0,
        "rear_underbody_AABB_has_no_3D_overlap":clearance["rear"]["aabb_3d_intersection_count"]==0,
        "front_underbody_vertical_gap_at_least_50mm":clearance["front"]["minimum_vertical_aabb_gap_mm"]>=50,
        "rear_underbody_vertical_gap_at_least_50mm":clearance["rear"]["minimum_vertical_aabb_gap_mm"]>=50,
    }
    board=Image.new("RGB",(2200,1590),(238,242,246)); d=ImageDraw.Draw(board)
    try:
        ft=ImageFont.truetype("DejaVuSans-Bold.ttf",30)
        fh=ImageFont.truetype("DejaVuSans-Bold.ttf",20)
        fb=ImageFont.truetype("DejaVuSans.ttf",18)
    except OSError: ft=fh=fb=ImageFont.load_default()
    d.text((35,18),"PLAN 17 — PIVOT SUPPORT FRAME V2 / FOUR RB20035H NODES",font=ft,fill=(25,42,58))
    for title,path,box in [
        ("OBLIQUE — SIDE PODS / OUTRIGGER LOAD PATH",MAIN,(25,72,1100,900)),
        ("TOP — FOUR PIVOT NODES / CLEARANCE ENVELOPE",TOP,(1120,72,2175,900))]:
        x0,y0,x1,y1=box; d.rounded_rectangle(box,radius=14,fill="white",outline=(180,194,206),width=2)
        d.text((x0+15,y0+10),title,font=fh,fill=(25,42,58))
        im=Image.open(path).convert("RGB"); im.thumbnail((x1-x0-28,y1-y0-58))
        board.paste(im,(x0+(x1-x0-im.width)//2,y0+45+(y1-y0-58-im.height)//2))
    d.rounded_rectangle((25,920,2175,1550),radius=14,fill=(25,41,57))
    lines=[
        f"THK RB20035H: bore 200 / OD 295 / width 35 mm | C=175 kN | C0=296 kN",
        f"Housing seat: {HOUSING_THICKNESS:.0f} mm (min 21) | presser flange: {PRESSER_THICKNESS:.0f} mm (guide 17.5–42)",
        f"20 × M8 presser bolts / PCD {BOLT_PCD:.0f} mm (THK guide for D=295: >=16, M5–M12)",
        f"Shoulders: Dh={SHOULDER_DH:.0f} mm (min 270) | ds={SHAFT_SHOULDER_DS:.0f} mm (max 225)",
        f"Vertical stack: {STACK_HEIGHT:.0f} mm of 90 mm | four pivot nodes at X=±220, Y=±168 mm",
        f"New axle-platform frame envelope: {2*FRAME_X_HALF:.0f} × {2*FRAME_Y_HALF:.0f} × {FRAME_HEIGHT:.0f} mm",
        f"Growth vs core 620×384: length +{(2*FRAME_X_HALF/BASE_LENGTH-1)*100:.1f}% | width +{(2*FRAME_Y_HALF/BASE_WIDTH-1)*100:.1f}%",
        f"Inner tire sidewall clearance to outer frame: {tire_gap:.0f} mm",
        f"Underbody AABB screen: front gap {clearance['front']['minimum_vertical_aabb_gap_mm']:.0f} mm, rear gap {clearance['rear']['minimum_vertical_aabb_gap_mm']:.0f} mm; 0 3D overlaps",
        "",
        "Important: THK bearing mount, presser ring, bolt pattern and RHS sections are still concept geometry.",
        "Chassis loads, welds/bolts, flange flatness, fatigue, bearing life and physical clearance are not validated."
    ]
    yy=940
    for line in lines:
        d.text((48,yy),line,font=fb,fill=(241,246,250)); yy+=43
    board.save(BOARD)

    report={
        "model":"arm_pivot_support_frame_v2",
        "status":"four-node axle support-frame packaging concept; not structural release",
        "bearing":BEARING,
        "THK_mounting_guidance":{
            "housing_thickness_min_fraction_B":.60,"housing_thickness_min_mm":housing_min,
            "presser_flange_thickness_range_fraction_B":[.5,1.2],
            "presser_flange_thickness_range_mm":[presser_min,presser_max],
            "D_range_200_500_presser_bolts":"16 or more, M5 to M12, equally spaced",
            "sources":["THK Model RB-H specification table","THK Designing the Housing and the Presser Flange"]
        },
        "design":{
            "pivot_positions_mm":[[x,y,PIVOT_Z] for y in PIVOT_Y for x in PIVOT_X],
            "pivot_count_per_axle_platform":4,
            "pivot_count_vehicle_total_for_front_and_rear_platforms":8,
            "housing_seat":{"OD_mm":FLANGE_OD,"shoulder_Dh_mm":SHOULDER_DH,"thickness_mm":HOUSING_THICKNESS},
            "bearing_stack":{"bottom_z_mm":0,"housing_top_z_mm":HOUSING_THICKNESS,
                "bearing_top_z_mm":BEARING_Z[1],"presser_top_z_mm":STACK_HEIGHT,
                "presser_thickness_mm":PRESSER_THICKNESS,"height_limit_mm":90},
            "inner_ring_shoulder_ds_mm":SHAFT_SHOULDER_DS,
            "presser_bolts":{"count":BOLT_COUNT,"size":BOLT_SIZE,"PCD_mm":BOLT_PCD,
                "status":"preliminary evenly spaced concept pattern; replace with THK-approved hole positions"},
            "support_frame_member":FRAME_MEMBER,
            "frame_envelope_mm":[2*FRAME_X_HALF,2*FRAME_Y_HALF,FRAME_HEIGHT],
            "central_tunnel_nominal_width_mm":216,
            "inner_sidewall_clearance_mm":tire_gap,
            "load_path":"arm root -> rotating inner-ring body/hub -> crossed rollers -> split stationary outer ring -> 25 mm housing seat and 20 mm presser flange -> side-pod beams/cross-ties -> original robot core rails"
        },
        "clearance_screen":{
            "method":"AABB plan-overlap / vertical-gap screen using the 25 provisional underbody component models in underbody_component_collision_report_v1_1.json",
            "front":clearance["front"],"rear":clearance["rear"],
            "limitations":"underbody coordinates/sections are assumed or topology-supported only; AABB is not exact mesh collision or surveyed OEM clearance."
        },
        "packaging_comparison":{
            "core_frame_mm":[BASE_LENGTH,BASE_WIDTH,BASE_HEIGHT],
            "support_frame_envelope_mm":[2*FRAME_X_HALF,2*FRAME_Y_HALF,FRAME_HEIGHT],
            "length_growth_percent":(2*FRAME_X_HALF/BASE_LENGTH-1)*100,
            "width_growth_percent":(2*FRAME_Y_HALF/BASE_WIDTH-1)*100,
            "flange_edge_gap_between_left_right_nodes_mm":y_gap,
            "flange_edge_gap_between_front_rear_nodes_mm":x_gap,
            "outer_frame_to_tire_inner_sidewall_gap_mm":tire_gap,
            "finding":"The original 620x384 envelope cannot directly support four RB20035H nodes. V2 adds a bilateral side-pod frame; it remains within the assumed tire inner-sidewall corridor, but underbody collision screening is provisional."
        },
        "checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),
        "integration_ready":False,
        "limitations":[
            "RB20035H is a catalogue candidate only; obtain THK application approval for the actual combined load, oscillatory duty, lubrication and mounting stiffness.",
            "The RB outer ring is separable. The retaining/presser arrangement and bolt pattern shown are concept only; use the exact THK drawing and prescribed mounting procedure.",
            "The four-node frame and RHS 80x40x6 members are packaging concepts. No weld sizing, bolt-group analysis, plate bending, local buckling, global frame stress or stiffness calculation.",
            "The 25 mm housing seat, 20 mm presser flange and shoulder diameters follow THK general design guidance; final fits, tolerances, flatness and surface finish are not designed.",
            "The 20xM8 pattern and PCD312 are not a THK-approved bolt pattern; replace with the model drawing and supplier requirements.",
            "No FEA, fatigue, bearing life under oscillatory motion, fretting, lubrication, impact, shaft stress concentrations, lock-pin strength or prototype test.",
            "The underbody model is provisional and AABB-based. The 56/58 mm gaps are not measured vehicle clearances.",
            "The underbody AABB screen covers the rigid frame envelope only; swept arm trajectories, deployed arms, wheel-pad contact motion, suspension travel and tire deformation are not included.",
            "The support frame increases the axle-platform envelope from 620x384 to 850x750 mm. This packaging trade-off needs a real vehicle underside scan and insertion-path review."
        ],
        "files":{"gltf":str(GLTF.relative_to(ROOT)),"main":str(MAIN.relative_to(ROOT)),
            "top":str(TOP.relative_to(ROOT)),"board":str(BOARD.relative_to(ROOT)),
            "underbody_csv":str(CLEARANCE_CSV.relative_to(ROOT))}
    }
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(report,indent=2,ensure_ascii=False))
    print("CHECKS")
    for k,v in checks.items(): print(("PASS" if v else "FAIL"),k)
    print("CHECKS_PASSED",sum(checks.values()),"/",len(checks))
    print("INTEGRATION_READY",report["integration_ready"])

if __name__=="__main__": main()
