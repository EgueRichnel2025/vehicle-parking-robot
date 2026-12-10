#!/usr/bin/env python3
"""Parametric wheel-tread lifting mechanism for the compact split-frame robot.

The wheel is supported from below on roller saddles, not clamped at the tyre
sidewall. A low-profile wedge raises the saddle 40 mm; a secondary lock pin
carries the load at full lift. Two support arms share one wheel load and their
wedge screws are synchronized by a cross-shaft. Four arms serve the two wheels
on one axle; two compact robots lift the front and rear axles.

All dimensions are preliminary design assumptions, not OEM drawings.
"""
from pathlib import Path
import json, math, csv
import vtk
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"cad/robot"
RENDERS=ROOT/"assets/renders"
DOCS=ROOT/"docs/mechanical-design"
OUT.mkdir(parents=True,exist_ok=True)
RENDERS.mkdir(parents=True,exist_ok=True)

# --------------------------- VEHICLE / DESIGN INPUTS ------------------------
G=9.81
VEHICLE_MASS_KG=1600.0        # provisional engineering mass, not verified curb mass
FRONT_LOAD_FRACTION=0.60      # provisional static axle distribution
REAR_LOAD_FRACTION=0.40
DYNAMIC_FACTOR=1.50
ARM_LOAD_IMBALANCE=0.60       # worst support arm takes 60% of a wheel load
LIFT_STROKE_MM=40.0
WEDGE_ANGLE_DEG=8.0
WEDGE_FRICTION=0.12
ACTUATOR_ALLOWANCE=1.25
SCREW_MEAN_DIA_MM=21.0        # TR24x5 nominal, simplified mean diameter
SCREW_ROOT_DIA_MM=18.5        # approximate root diameter; verify ISO nut/screw data
SCREW_LEAD_MM=5.0
SCREW_THREAD_MU=0.12
THREAD_HALF_ANGLE_DEG=15.0
BEARING_TORQUE_ALLOWANCE=1.15
GEAR_RATIO=20.0
GEARBOX_EFFICIENCY=0.80
STEEL_E_MPA=210000.0
STEEL_YIELD_MPA=355.0         # S355 assumption
ARM_B=70.0                    # section width along X
ARM_H=45.0                    # section height along Z
ARM_SPAN_MM=668.0
ROLLER_DIA_MM=30.0
ROLLER_PIN_DIA_MM=15.0
ROLLERS_PER_ARM=3
WHEELBASE_MM=2720.0
FRONT_TRACK_MM=1593.0
REAR_TRACK_MM=1603.0
TYRE_WIDTH_MM=195.0
TYRE_RADIUS_MM=317.25
AXLE_X={"front":1360.0,"rear":-1360.0}
TYRE_CENTRE_Z=TYRE_RADIUS_MM
TYRE_CENTRE_Y={"front":FRONT_TRACK_MM/2,"rear":REAR_TRACK_MM/2}

# --------------------------- ANALYTICAL SIZING ------------------------------
def calc_design():
    total_weight=VEHICLE_MASS_KG*G
    front_static=total_weight*FRONT_LOAD_FRACTION
    rear_static=total_weight*REAR_LOAD_FRACTION
    front_design=front_static*DYNAMIC_FACTOR
    rear_design=rear_static*DYNAMIC_FACTOR
    front_wheel=front_design/2
    rear_wheel=rear_design/2
    front_arm_nominal=front_wheel/2
    rear_arm_nominal=rear_wheel/2
    front_arm_worst=front_wheel*ARM_LOAD_IMBALANCE
    rear_arm_worst=rear_wheel*ARM_LOAD_IMBALANCE
    controlling_arm=max(front_arm_worst,rear_arm_worst)

    wedge_angle=math.radians(WEDGE_ANGLE_DEG)
    wedge_friction_angle=math.atan(WEDGE_FRICTION)
    wedge_stroke=LIFT_STROKE_MM/math.tan(wedge_angle)
    wedge_force_per_arm=controlling_arm*math.tan(wedge_angle+wedge_friction_angle)*ACTUATOR_ALLOWANCE

    lead_angle=math.atan(SCREW_LEAD_MM/(math.pi*SCREW_MEAN_DIA_MM))
    thread_friction_angle=math.atan(SCREW_THREAD_MU/math.cos(math.radians(THREAD_HALF_ANGLE_DEG)))
    torque_per_screw=(wedge_force_per_arm*(SCREW_MEAN_DIA_MM/1000)/2*
                      math.tan(lead_angle+thread_friction_angle))
    torque_per_screw*=BEARING_TORQUE_ALLOWANCE
    paired_screw_torque=2*torque_per_screw
    motor_torque=paired_screw_torque/(GEAR_RATIO*GEARBOX_EFFICIENCY)

    arm_i_mm4=ARM_B*ARM_H**3/12
    arm_z_mm3=ARM_B*ARM_H**2/6
    arm_moment_nmm=controlling_arm*ARM_SPAN_MM
    arm_stress_mpa=arm_moment_nmm/arm_z_mm3
    arm_deflection_mm=(controlling_arm*ARM_SPAN_MM**3)/(3*STEEL_E_MPA*arm_i_mm4)
    arm_fos=STEEL_YIELD_MPA/arm_stress_mpa

    roller_load=controlling_arm/ROLLERS_PER_ARM
    roller_pin_shear_mpa=4*roller_load/(math.pi*ROLLER_PIN_DIA_MM**2) # double shear
    screw_area=math.pi*SCREW_ROOT_DIA_MM**2/4
    screw_axial_stress_mpa=wedge_force_per_arm/screw_area
    screw_i_mm4=math.pi*SCREW_ROOT_DIA_MM**4/64
    free_length_mm=300.0
    screw_euler_n=(math.pi**2*STEEL_E_MPA*screw_i_mm4)/(free_length_mm**2)
    screw_buckling_fos=screw_euler_n/wedge_force_per_arm

    # Self-locking check: lead angle below thread friction angle.
    self_locking=lead_angle < thread_friction_angle

    return {
      "assumptions":{
        "vehicle_mass_kg":VEHICLE_MASS_KG,"front_static_load_fraction":FRONT_LOAD_FRACTION,
        "rear_static_load_fraction":REAR_LOAD_FRACTION,"dynamic_factor":DYNAMIC_FACTOR,
        "arm_load_imbalance_fraction":ARM_LOAD_IMBALANCE,
        "lift_stroke_mm":LIFT_STROKE_MM,"wedge_angle_deg":WEDGE_ANGLE_DEG,
        "wedge_friction_coefficient":WEDGE_FRICTION,"actuator_allowance_factor":ACTUATOR_ALLOWANCE,
        "steel_grade_assumed":"S355","elastic_modulus_MPa":STEEL_E_MPA,
        "steel_yield_MPa":STEEL_YIELD_MPA,
        "note":"Provisional sizing scenario; vehicle mass, axle distribution, friction, material and load factors must be verified."
      },
      "axle_loads":{
        "front_static_N":front_static,"rear_static_N":rear_static,
        "front_design_N":front_design,"rear_design_N":rear_design,
        "front_design_per_wheel_N":front_wheel,"rear_design_per_wheel_N":rear_wheel,
        "front_nominal_per_arm_N":front_arm_nominal,"rear_nominal_per_arm_N":rear_arm_nominal,
        "front_imbalanced_per_arm_N":front_arm_worst,"rear_imbalanced_per_arm_N":rear_arm_worst,
        "controlling_design_arm_load_N":controlling_arm
      },
      "wedge_actuator":{
        "angle_deg":WEDGE_ANGLE_DEG,"stroke_mm":wedge_stroke,
        "friction_angle_deg":math.degrees(wedge_friction_angle),
        "horizontal_force_per_wedge_N":wedge_force_per_arm,
        "two_wedge_screw_torque_Nm":paired_screw_torque,
        "motor_torque_before_gearbox_Nm":motor_torque,
        "selected_motor_nominal_torque_Nm":0.75,
        "lead_screw":"TR24x5 trapezoidal screw (conceptual selection)",
        "lead_angle_deg":math.degrees(lead_angle),
        "thread_friction_angle_deg":math.degrees(thread_friction_angle),
        "thread_self_locking_under_assumed_mu":self_locking,
        "secondary_mechanical_lock_required":True
      },
      "arm_beam":{
        "section_mm":[ARM_B,ARM_H],"cantilever_span_mm":ARM_SPAN_MM,
        "section_modulus_mm3":arm_z_mm3,"second_moment_mm4":arm_i_mm4,
        "bending_moment_Nmm":arm_moment_nmm,"bending_stress_MPa":arm_stress_mpa,
        "yield_factor_of_safety":arm_fos,"tip_deflection_mm":arm_deflection_mm,
        "status":"screening calculation only; holes, welds, local buckling and fatigue not included"
      },
      "roller_pin":{
        "roller_diameter_mm":ROLLER_DIA_MM,"roller_pin_diameter_mm":ROLLER_PIN_DIA_MM,
        "rollers_per_arm":ROLLERS_PER_ARM,"load_per_roller_N":roller_load,
        "pin_double_shear_stress_MPa":roller_pin_shear_mpa,
        "status":"pin shear only; bearing life, roller contact pressure and tyre pressure not checked"
      },
      "screw":{
        "nominal_diameter_mm":24.0,"root_diameter_assumed_mm":SCREW_ROOT_DIA_MM,
        "lead_mm":SCREW_LEAD_MM,"axial_stress_MPa":screw_axial_stress_mpa,
        "Euler_critical_load_N_pinned_pinned":screw_euler_n,
        "buckling_factor_of_safety":screw_buckling_fos,
        "free_length_mm":free_length_mm,
        "status":"approximate screw screening; nut engagement, fatigue, bearing and support details to verify"
      },
      "loads_per_car":{
        "lifting_modules":4,
        "support_arms":8,
        "roller_count":8*ROLLERS_PER_ARM,
        "wedge_screw_count":8,
        "wedge_pair_drive_motors":4,
        "deployment_double_nut_screws":4,
        "deployment_motors":4,
        "total_lift_and_deployment_motors":8,
        "robots":2
      }
    }

SIZING=calc_design()
(OUT/"wheel_lift_mechanism_sizing_v1.json").write_text(json.dumps(SIZING,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

# ------------------------------ VTK HELPERS ---------------------------------
def add_box(renderer,name,center,size,color,opacity=1.0,metallic=0.0):
    src=vtk.vtkCubeSource(); src.SetCenter(*center); src.SetXLength(size[0]); src.SetYLength(size[1]); src.SetZLength(size[2]); src.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(src.GetOutputPort())
    a=vtk.vtkActor(); a.SetMapper(mapper); a.SetObjectName(name)
    p=a.GetProperty(); p.SetColor(*color); p.SetOpacity(opacity); p.SetMetallic(metallic); p.SetRoughness(0.42); p.SetAmbient(0.28); p.SetDiffuse(0.82)
    renderer.AddActor(a); return a

def add_cylinder(renderer,name,center,radius,length,axis,color,opacity=1.0,metallic=0.0):
    src=vtk.vtkCylinderSource(); src.SetCenter(0,0,0); src.SetRadius(radius); src.SetHeight(length); src.SetResolution(32); src.CappingOn()
    m=vtk.vtkMatrix4x4(); m.Identity()
    if axis=="x":
        # local +Y axis maps to world +X
        m.SetElement(0,0,0); m.SetElement(0,1,1)
        m.SetElement(1,0,-1); m.SetElement(1,1,0)
    elif axis=="z":
        # local +Y axis maps to world +Z
        m.SetElement(1,1,0); m.SetElement(1,2,-1)
        m.SetElement(2,1,1); m.SetElement(2,2,0)
    for i in range(3): m.SetElement(i,3,float(center[i]))
    tr=vtk.vtkTransform(); tr.SetMatrix(m)
    tf=vtk.vtkTransformPolyDataFilter(); tf.SetTransform(tr); tf.SetInputConnection(src.GetOutputPort())
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(tf.GetOutputPort())
    a=vtk.vtkActor(); a.SetMapper(mapper); a.SetObjectName(name)
    p=a.GetProperty(); p.SetColor(*color); p.SetOpacity(opacity); p.SetMetallic(metallic); p.SetRoughness(0.36); p.SetAmbient(0.28); p.SetDiffuse(0.82)
    renderer.AddActor(a); return a

def add_wedge(renderer,name,x_center,inner_y,outer_y,z0,rise,width,side,color,opacity=1.0):
    # Triangular prism: low at inner edge, high at outer edge.
    x0=x_center-width/2; x1=x_center+width/2
    y_inner=inner_y; y_outer=outer_y
    pts=vtk.vtkPoints()
    pts.InsertNextPoint(x0,y_inner,z0)
    pts.InsertNextPoint(x0,y_outer,z0)
    pts.InsertNextPoint(x0,y_outer,z0+rise)
    pts.InsertNextPoint(x1,y_inner,z0)
    pts.InsertNextPoint(x1,y_outer,z0)
    pts.InsertNextPoint(x1,y_outer,z0+rise)
    faces=vtk.vtkCellArray()
    polys=[
      [0,1,2],[3,5,4],[0,3,4,1],[1,4,5,2],[0,2,5,3]
    ]
    for face in polys:
        cell=vtk.vtkPolygon(); cell.GetPointIds().SetNumberOfIds(len(face))
        for i,v in enumerate(face): cell.GetPointIds().SetId(i,v)
        faces.InsertNextCell(cell)
    pd=vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(faces)
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputData(pd)
    a=vtk.vtkActor(); a.SetMapper(mapper); a.SetObjectName(name)
    a.GetProperty().SetColor(*color); a.GetProperty().SetOpacity(opacity); a.GetProperty().SetMetallic(0.25); a.GetProperty().SetAmbient(0.3); a.GetProperty().SetDiffuse(0.8)
    renderer.AddActor(a); return a

def new_scene(size=(1500,1050)):
    win=vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetMultiSamples(0); win.SetSize(*size)
    r=vtk.vtkRenderer(); r.SetBackground(0.94,0.96,0.98); r.SetBackground2(0.78,0.85,0.90); r.GradientBackgroundOn(); win.AddRenderer(r)
    l=vtk.vtkLight(); l.SetLightTypeToSceneLight(); l.SetPosition(3500,-4200,5200); l.SetFocalPoint(0,0,100); l.SetIntensity(0.95); r.AddLight(l)
    return win,r

def set_camera(r,view,focus=(0,0,100),scale=950):
    c=r.GetActiveCamera(); c.ParallelProjectionOn()
    if view=="top":
        c.SetFocalPoint(*focus); c.SetPosition(focus[0],focus[1],14000); c.SetViewUp(0,1,0); c.SetParallelScale(scale)
    elif view=="side":
        c.SetFocalPoint(*focus); c.SetPosition(focus[0],-14000,focus[2]+700); c.SetViewUp(0,0,1); c.SetParallelScale(scale)
    else:
        c.SetFocalPoint(*focus); c.SetPosition(focus[0]+1700,focus[1]-1900,focus[2]+2100); c.SetViewUp(0,0,1); c.SetParallelScale(scale)
    r.ResetCameraClippingRange()

def save_png(win,path):
    win.Render()
    cap=vtk.vtkWindowToImageFilter(); cap.SetInput(win); cap.SetInputBufferTypeToRGBA(); cap.ReadFrontBufferOff(); cap.Update()
    w=vtk.vtkPNGWriter(); w.SetFileName(str(path)); w.SetInputConnection(cap.GetOutputPort()); w.Write()

def export_gltf(win,path):
    ex=vtk.vtkGLTFExporter(); ex.SetRenderWindow(win); ex.SetFileName(str(path)); ex.SetInlineData(True); ex.Write()

# -------------------------- MECHANISM GEOMETRY ------------------------------
FRAME=(0.18,0.29,0.38)
FRAME2=(0.33,0.45,0.54)
STEEL=(0.68,0.73,0.77)
DARK=(0.05,0.07,0.09)
ORANGE=(0.91,0.34,0.09)
YELLOW=(0.96,0.68,0.10)
ROLLER=(0.12,0.14,0.16)
MAGENTA=(0.75,0.12,0.42)
SENSOR=(0.12,0.55,0.62)

def add_robot_base(r,origin_x=0.0):
    add_box(r,"robot_base_lower",(origin_x,0,22),(620,384,44),FRAME,1.0,0.22)
    for sy in (-1,1):
        add_box(r,f"base_side_rail_{sy}",(origin_x,sy*128,47),(560,40,46),FRAME2,1.0,0.2)
        add_box(r,f"base_power_module_{sy}",(origin_x,sy*128,22),(190,30,28),DARK,1.0,0.35)
    for sx in (-1,1):
        add_box(r,f"base_end_tie_{sx}",(origin_x+sx*280,0,30),(60,380,36),FRAME2,1.0,0.2)
    # Four traction wheels from compact v2.
    for sx in (-1,1):
        for sy in (-1,1):
            add_cylinder(r,f"drive_wheel_{sx}_{sy}",(origin_x+sx*180,sy*170,45),45,44,"y",DARK,1.0,0.15)
            add_box(r,f"motor_gearbox_{sx}_{sy}",(origin_x+sx*180,sy*82,35),(80,42,38),DARK,1.0,0.25)

def add_tire(r,center,opacity=1.0,name="reference_tire",color=None):
    add_cylinder(r,name,center,TYRE_RADIUS_MM,TYRE_WIDTH_MM,"y",color or ROLLER,opacity,0.0)

def add_wheel_module(r,axle_x,side,track,lifted=False,show_ghost=False,show_drive=True):
    # Two cantilever arms approach the front and rear lower-quadrant tread of one tyre.
    tyre_y=side*track/2
    tread_contact_x=220.0
    roller_center_x=tread_contact_x*(TYRE_RADIUS_MM+ROLLER_DIA_MM/2)/TYRE_RADIUS_MM
    roller_z0=TYRE_RADIUS_MM-math.sqrt((TYRE_RADIUS_MM+ROLLER_DIA_MM/2)**2-roller_center_x**2)
    roller_center=roller_z0+(LIFT_STROKE_MM if lifted else 0.0)
    arm_xs=(-tread_contact_x,tread_contact_x)

    if show_ghost and lifted:
        add_tire(r,(axle_x,tyre_y,TYRE_CENTRE_Z),0.32,"ghost_tire_grounded",(0.12,0.58,0.82))

    for arm_index,local_x in enumerate(arm_xs):
        x=axle_x+local_x
        roller_x=axle_x+math.copysign(roller_center_x,local_x)
        sy=side
        # Pivot and two-piece telescopic beam.
        add_cylinder(r,f"arm_pivot_{side}_{arm_index}",(x,sy*128,25),18,28,"z",STEEL,1.0,0.7)
        add_box(r,f"arm_root_gusset_{side}_{arm_index}",(x,sy*155,22),(84,72,38),FRAME2,1.0,0.2)
        # Primary arm and nested extension. Length 600 mm deployed.
        add_box(r,f"support_arm_main_{side}_{arm_index}",(x,sy*278,18),(70,300,32),FRAME,1.0,0.25)
        add_box(r,f"support_arm_telescopic_{side}_{arm_index}",(x,sy*558,22),(62,280,27),STEEL,1.0,0.5)
        # Sliding overlap guide and wear strip.
        add_box(r,f"telescopic_wear_strip_{side}_{arm_index}",(x,sy*558,36),(42,240,4),YELLOW,1.0,0.15)

        # Low-profile wedge and vertical roller carriage.
        outer=side*796.0
        wedge_length=LIFT_STROKE_MM/math.tan(math.radians(WEDGE_ANGLE_DEG))
        inner=side*(796.0-wedge_length)
        z0=0.0
        rise=LIFT_STROKE_MM if lifted else 0.0
        if lifted:
            # The carriage crossbar bottom is at 4 mm + lift stroke. The wedge
            # starts at 4 mm and reaches exactly 44 mm at its outer end.
            add_wedge(r,f"lift_wedge_{side}_{arm_index}",x,inner,outer,4.0,rise,68,side,ORANGE,1.0)
        else:
            add_box(r,f"wedge_retracted_block_{side}_{arm_index}",(x,side*610,6),(68,100,12),ORANGE,1.0,0.25)
        # Ladder-frame roller carriage: two crossbars sit outside the roller
        # ends; each roller is supported by two bearing ears at its axle ends.
        carriage_base_z=10.0+(LIFT_STROKE_MM if lifted else 0.0)
        for dx in (-40,40):
            add_box(r,f"roller_carriage_crossbar_{side}_{arm_index}_{dx}",
                    (x+dx,side*796,carriage_base_z),(12,195,12),FRAME2,1.0,0.28)
        for roller_index,offset_y in enumerate((-65.0,0.0,65.0)):
            yy=tyre_y+side*offset_y
            add_cylinder(r,f"tread_support_roller_{side}_{arm_index}_{roller_index}",
                         (roller_x,yy,roller_center),ROLLER_DIA_MM/2,65,"y",STEEL,1.0,0.8)
            for end_y in (yy-32.5,yy+32.5):
                add_box(r,f"roller_bearing_ear_{side}_{arm_index}_{roller_index}_{int(end_y)}",
                        (roller_x,end_y,roller_center),(22,12,24),FRAME2,1.0,0.35)
        # Two vertical guides move with the carriage; lower ends remain above
        # the floor plane in both the contact and lifted positions.
        for dx in (-60,60):
            add_cylinder(r,f"vertical_guide_{side}_{arm_index}_{dx}",
                         (x+dx,side*796,30.0+(LIFT_STROKE_MM if lifted else 0.0)),7,56,"z",STEEL,1.0,0.75)
            add_box(r,f"guide_bushing_{side}_{arm_index}_{dx}",
                    (x+dx,side*796,18.0+(LIFT_STROKE_MM if lifted else 0.0)),(22,26,18),YELLOW,1.0,0.25)
        if lifted:
            # Horizontal cross-pin locks the raised carriage to the stationary
            # clevis: a separate load path from the lead screw/wedge.
            add_box(r,f"mechanical_lock_clevis_{side}_{arm_index}",
                    (x+66,side*796,57),(26,34,28),FRAME,1.0,0.35)
            add_cylinder(r,f"mechanical_lock_pin_{side}_{arm_index}",
                         (x+66,side*796,57),8,44,"x",YELLOW,1.0,0.7)
        # Trapezoidal screw, nuts and bearing blocks; one screw per support arm.
        wedge_mid_y=side*(796.0-wedge_length/2)
        add_cylinder(r,f"TR24x5_lift_screw_{side}_{arm_index}",
                     (x,wedge_mid_y,12),11,wedge_length,"y",STEEL,1.0,0.75)
        for ny in (side*(wedge_mid_y-38),side*(wedge_mid_y+38)):
            add_box(r,f"screw_nut_block_{side}_{arm_index}_{int(abs(ny))}",
                    (x,ny,18),(42,34,24),YELLOW,1.0,0.25)
        # Stopper, down when approaching, raised when lifted.
        add_cylinder(r,f"stopper_hinge_{side}_{arm_index}",
                     (x,side*900,roller_center+9),7,72,"x",STEEL,1.0,0.7)
        if lifted:
            add_box(r,f"tyre_retention_stopper_{side}_{arm_index}",
                    (x,side*900,roller_center+38),(66,10,58),YELLOW,1.0,0.25)
        else:
            add_box(r,f"tyre_retention_stopper_folded_{side}_{arm_index}",
                    (x,side*884,roller_center+5),(66,44,10),YELLOW,1.0,0.25)

    # Common cross-shaft synchronizes the two wedge screws under one wheel.
    add_cylinder(r,f"lift_pair_sync_shaft_{side}",(axle_x,side*455,15),9,310,"x",STEEL,1.0,0.75)
    add_box(r,f"lift_pair_motor_{side}",(axle_x,side*190,46),(86,68,58),DARK,1.0,0.3)
    add_box(r,f"lift_pair_reducer_{side}",(axle_x,side*250,42),(62,48,48),FRAME2,1.0,0.3)
    add_box(r,f"drive_coupling_{side}",(axle_x,side*330,18),(40,40,34),YELLOW,1.0,0.5)

    # Tyre is drawn in front of its lifting hardware for the isolated module;
    # the full system contains all four wheel positions.
    tyre_z=TYRE_CENTRE_Z+(LIFT_STROKE_MM if lifted else 0.0)
    add_tire(r,(axle_x,tyre_y,tyre_z),0.94,"wheel_lifted_tire" if lifted else "wheel_tire")

def add_deployment_transmission(r,origin_x,side):
    # Conceptual double-nut deployment screw and link pair, inspired by the
    # general arrangement described in Hyundai WIA patent WO2026089261A1.
    add_cylinder(r,f"deployment_double_nut_screw_{side}",(origin_x,side*100,65),8,360,"x",STEEL,1.0,0.8)
    for x in (-90,90):
        add_box(r,f"deployment_nut_{side}_{x}",(origin_x+x,side*100,65),(44,30,28),YELLOW,1.0,0.3)
        add_box(r,f"deployment_link_{side}_{x}",(origin_x+x*0.55,side*112,45),(110,14,12),ORANGE,1.0,0.2)
    add_box(r,f"deployment_motor_{side}",(origin_x,side*35,62),(72,60,48),DARK,1.0,0.3)
    add_box(r,f"deployment_reducer_{side}",(origin_x,side*68,62),(52,44,38),FRAME2,1.0,0.3)

def add_module_scene(state):
    w,r=new_scene()
    add_robot_base(r)
    add_deployment_transmission(r,0,1)
    if state=="stowed":
        # Arms collapsed and nested inside the vehicle envelope.
        for xsign in (-1,1):
            x=xsign*140.0
            add_cylinder(r,f"stowed_arm_pivot_{xsign}",(x,128,25),18,28,"z",STEEL,1.0,0.7)
            add_box(r,f"stowed_arm_outer_channel_{xsign}",(xsign*205,128,19),(210,58,26),FRAME,1.0,0.25)
            add_box(r,f"stowed_nested_extension_{xsign}",(xsign*180,128,33),(160,42,12),STEEL,1.0,0.5)
            add_box(r,f"stowed_roller_head_{xsign}",(xsign*95,128,41),(64,70,12),YELLOW,1.0,0.25)
        add_tire(r,(0,FRONT_TRACK_MM/2,TYRE_CENTRE_Z),0.95,"wheel_tire_stowed")
    else:
        add_wheel_module(r,0,1,FRONT_TRACK_MM,lifted=(state=="raised"),show_ghost=(state=="raised"))
        if state=="raised":
            # Magenta dimension arrow shows the 40 mm lift relative to the ghost tyre.
            line=vtk.vtkLineSource()
            line.SetPoint1(255,FRONT_TRACK_MM/2,TYRE_CENTRE_Z)
            line.SetPoint2(255,FRONT_TRACK_MM/2,TYRE_CENTRE_Z+LIFT_STROKE_MM)
            tube=vtk.vtkTubeFilter(); tube.SetInputConnection(line.GetOutputPort()); tube.SetRadius(2.8); tube.SetNumberOfSides(12); tube.Update()
            mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(tube.GetOutputPort())
            arrow=vtk.vtkActor(); arrow.SetMapper(mapper); arrow.GetProperty().SetColor(*MAGENTA); r.AddActor(arrow)
            cone=vtk.vtkConeSource(); cone.SetCenter(255,FRONT_TRACK_MM/2,TYRE_CENTRE_Z+LIFT_STROKE_MM); cone.SetDirection(0,0,1); cone.SetHeight(16); cone.SetRadius(6); cone.SetResolution(20)
            cm=vtk.vtkPolyDataMapper(); cm.SetInputConnection(cone.GetOutputPort())
            ca=vtk.vtkActor(); ca.SetMapper(cm); ca.GetProperty().SetColor(*MAGENTA); r.AddActor(ca)
    c=r.GetActiveCamera(); c.ParallelProjectionOn(); c.SetFocalPoint(0,410,120); c.SetPosition(1450,-1250,1700); c.SetViewUp(0,0,1); c.SetParallelScale(1080); r.ResetCameraClippingRange()
    title=vtk.vtkTextActor()
    title.SetInput({"stowed":"WHEEL LIFT MODULE — STOWED","deployed":"WHEEL LIFT MODULE — DEPLOYED / TREAD CONTACT","raised":"WHEEL LIFT MODULE — RAISED +40 mm"}[state])
    title.SetDisplayPosition(18,1010); title.GetTextProperty().SetFontSize(20); title.GetTextProperty().SetBold(True); title.GetTextProperty().SetColor(0.06,0.1,0.14); r.AddViewProp(title)
    subtitle=vtk.vtkTextActor()
    subtitle.SetInput("Blue ghost = original tyre height | Magenta arrow = 40 mm lift | Yellow flap = retention stop")
    if state=="stowed": subtitle.SetInput("Two nested support arms stored inside the 620 mm chassis envelope")
    subtitle.SetDisplayPosition(18,982); subtitle.GetTextProperty().SetFontSize(13); subtitle.GetTextProperty().SetColor(0.18,0.23,0.28); r.AddViewProp(subtitle)
    return w,r

def make_module_outputs():
    outputs={}
    for state in ("stowed","deployed","raised"):
        w,r=add_module_scene(state)
        png=RENDERS/f"wheel_lift_module_{state}_v1.png"; save_png(w,png)
        if state in ("deployed","raised"):
            gltf=OUT/f"wheel_lift_module_{state}_v1.gltf"; export_gltf(w,gltf)
            outputs[f"module_gltf_{state}"]=str(gltf.relative_to(ROOT))
        outputs[state]=str(png.relative_to(ROOT))
        w.Finalize()
    return outputs

def make_vehicle_system():
    w,r=new_scene((1800,1250))
    vehicle_path=ROOT/"cad/vehicle/elantra_se_2025_reference_envelope.gltf"
    imp=vtk.vtkGLTFImporter(); imp.SetFileName(str(vehicle_path)); imp.SetRenderWindow(w); imp.Update()
    r=imp.GetRenderer(); r.SetBackground(0.94,0.96,0.98); r.SetBackground2(0.78,0.85,0.90); r.GradientBackgroundOn()
    acts=imp.GetImportedActors(); acts.InitTraversal()
    for _ in range(acts.GetNumberOfItems()):
        a=acts.GetNextActor(); a.GetProperty().SetOpacity(0.12); a.GetProperty().SetAmbient(0.45)
    light=vtk.vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(5200,-6400,7200); light.SetFocalPoint(0,0,250); light.SetIntensity(0.95); r.AddLight(light)
    # Two compact robots: front and rear; two wheel-lift modules each.
    for axle,x in AXLE_X.items():
        add_robot_base(r,x)
        for side in (-1,1):
            add_deployment_transmission(r,x,side)
            track=FRONT_TRACK_MM if axle=="front" else REAR_TRACK_MM
            add_wheel_module(r,x,side,track,lifted=True,show_ghost=False)
    # Four explicit wheel cylinders make the tread-support contact visible
    # through the translucent body reference.
    c=r.GetActiveCamera(); c.ParallelProjectionOn(); c.SetFocalPoint(0,0,600); c.SetPosition(5600,-7600,9300); c.SetViewUp(0,0,1); c.SetParallelScale(3650); r.ResetCameraClippingRange()
    title=vtk.vtkTextActor(); title.SetInput("TWO-ROBOT SYSTEM — FOUR TYRE TREAD LIFT MODULES")
    title.SetDisplayPosition(18,1210); title.GetTextProperty().SetFontSize(20); title.GetTextProperty().SetBold(True); title.GetTextProperty().SetColor(0.06,0.1,0.14); r.AddViewProp(title)
    subtitle=vtk.vtkTextActor(); subtitle.SetInput("Each wheel: two support arms + six rollers + synchronized wedge carriage + retention stop + lock")
    subtitle.SetDisplayPosition(18,1182); subtitle.GetTextProperty().SetFontSize(13); subtitle.GetTextProperty().SetColor(0.18,0.23,0.28); r.AddViewProp(subtitle)
    png=RENDERS/"vehicle_two_robot_tread_lift_system_v1.png"; save_png(w,png)
    gltf=OUT/"vehicle_two_robot_tread_lift_system_v1.gltf"; export_gltf(w,gltf)
    w.Finalize()
    return str(png.relative_to(ROOT)),str(gltf.relative_to(ROOT))

def make_sizing_csv():
    p=OUT/"wheel_lift_mechanism_load_cases_v1.csv"
    with p.open("w",newline="",encoding="utf-8") as f:
        wr=csv.writer(f); wr.writerow(["case","axle_design_load_N","wheel_design_load_N","nominal_per_arm_N","imbalanced_per_arm_N"])
        a=SIZING["axle_loads"]
        wr.writerow(["front",a["front_design_N"],a["front_design_per_wheel_N"],a["front_nominal_per_arm_N"],a["front_imbalanced_per_arm_N"]])
        wr.writerow(["rear",a["rear_design_N"],a["rear_design_per_wheel_N"],a["rear_nominal_per_arm_N"],a["rear_imbalanced_per_arm_N"]])
    return str(p.relative_to(ROOT))

def make_comparison_board(module_outputs,system_outputs):
    W,H=1900,1450
    board=Image.new("RGB",(W,H),(239,243,247)); d=ImageDraw.Draw(board)
    def ft(n,b=False):
        for f in [("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
                  ("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if b else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf")]:
            try:return ImageFont.truetype(f,n)
            except OSError:pass
        return ImageFont.load_default()
    d.text((32,20),"TIRE LIFT MECHANISM — DESIGN V1",font=ft(34,True),fill=(22,38,53))
    d.text((32,68),"Tread-supported rollers + wedge lift carriage + mechanical lock",font=ft(18),fill=(76,88,101))
    imgs=[
      ("STOWED",ROOT/module_outputs["stowed"],(30,120,610,620)),
      ("DEPLOYED / CONTACT",ROOT/module_outputs["deployed"],(650,120,1230,620)),
      ("RAISED +40 mm",ROOT/module_outputs["raised"],(1270,120,1870,620)),
      ("TWO ROBOTS / FOUR WHEELS",ROOT/system_outputs[0],(30,650,1870,1110))
    ]
    for title,path,box in imgs:
        x0,y0,x1,y1=box
        d.rounded_rectangle(box,radius=15,fill="white",outline=(182,195,206),width=2)
        d.text((x0+16,y0+12),title,font=ft(18,True),fill=(30,48,63))
        im=Image.open(path).convert("RGB")
        im=ImageOps.contain(im,(x1-x0-20,y1-y0-54))
        board.paste(im,(x0+(x1-x0-im.width)//2,y0+45+(y1-y0-54-im.height)//2))
    a=SIZING["axle_loads"]; arm=SIZING["arm_beam"]; wedge=SIZING["wedge_actuator"]
    footer=1140
    d.rounded_rectangle((30,footer,1870,1420),radius=15,fill=(25,39,53))
    lines=[
      f"Dimensionnement provisoire : véhicule 1 600 kg, répartition 60/40, facteur dynamique 1,5.",
      f"Roue avant : {a['front_design_per_wheel_N']/1000:.2f} kN (charge de calcul) ; bras le plus chargé : {a['controlling_design_arm_load_N']/1000:.2f} kN.",
      f"Bras acier S355 70 × 45 mm : contrainte {arm['bending_stress_MPa']:.0f} MPa ; flèche {arm['tip_deflection_mm']:.2f} mm ; coefficient matière {arm['yield_factor_of_safety']:.2f}.",
      f"Cale 8° / course {wedge['stroke_mm']:.0f} mm / levée 40 mm ; vis TR24×5, couple total par cassette {wedge['two_wedge_screw_torque_Nm']:.1f} N·m.",
      "Toutes les valeurs sont des pré-dimensionnements ; fatigue, soudures, roulements, contact pneu et stabilité ne sont pas validés."
    ]
    yy=footer+22
    for line in lines:
        d.text((54,yy),line,font=ft(17,yy==footer+22),fill=(241,246,250)); yy+=48
    out=RENDERS/"wheel_lift_mechanism_design_board_v1.jpg"; board.save(out,quality=94)
    return str(out.relative_to(ROOT))

def main():
    module_outputs=make_module_outputs()
    system_outputs=make_vehicle_system()
    csv_path=make_sizing_csv()
    board=make_comparison_board(module_outputs,system_outputs)
    report={
      "schema_version":"1.0",
      "design":"tread-supported roller cassette with wedge lift carriage",
      "number_of_robots":2,
      "wheel_modules_per_robot":2,
      "support_arms_per_wheel":2,
      "support_arms_per_vehicle":8,
      "rollers_per_arm":ROLLERS_PER_ARM,
      "rollers_per_vehicle":8*ROLLERS_PER_ARM,
      "lift_stroke_mm":LIFT_STROKE_MM,
      "wheel_lift_mm":LIFT_STROKE_MM,
      "contact_surface":"tyre tread / lower tread shoulder via rollers; no intentional sidewall clamping",
      "actuation":{
        "deployment_reference":"opposed double-nut screw and arm links, inspired by WO2026089261A1",
        "vertical_lift":"two synchronized TR24x5 wedge screws per wheel module",
        "drive_motor":"one geared motor per wheel module for wedge lifting (4 per vehicle); one deployment motor per wheel module (4 per vehicle)",
        "secondary_safety":"mechanical lock pins at full lift, plus load sensing and end-position sensing",
        "motor_count_per_vehicle":8
      },
      "sizing":SIZING,
      "outputs":{
        "module_stowed":module_outputs["stowed"],
        "module_deployed":module_outputs["deployed"],
        "module_raised":module_outputs["raised"],
        "module_gltf_deployed":module_outputs["module_gltf_deployed"],
        "module_gltf_raised":module_outputs["module_gltf_raised"],
        "vehicle_system_png":system_outputs[0],
        "vehicle_system_gltf":system_outputs[1],
        "comparison_board":board,
        "load_cases_csv":csv_path,
        "technical_drawing_svg":"assets/technical-drawings/04-tire-lifting-mechanism-v1.svg"
      },
      "engineering_limits":[
        "1600 kg is a design scenario, not verified vehicle curb mass.",
        "Front/rear load split 60/40 and dynamic factor 1.5 are assumptions.",
        "S355 material and section dimensions are preliminary; no fatigue, weld, local buckling or detailed connection check.",
        "Wedge friction coefficient 0.12 and trapezoidal thread friction 0.12 are assumptions; actual lubrication changes backdrivability and torque.",
        "The 40 mm lift carriage is shown schematically; guide clearance and structural packaging are not yet fully dimensioned.",
        "The 8-degree wedge needs about 285 mm translation to create 40 mm lift; this long screw/wedge package must be checked against the 668 mm support-arm envelope and its moving clearances.",
        "The 70 x 45 mm beam stress model is an equivalent solid-section cantilever; the actual telescoping overlap, welds, pin joints, holes and local load introduction are not modelled, so the 2.96 yield ratio is not a final structural factor of safety.",
        "The 0.75 Nm motor is a provisional motor-shaft rating before the 20:1 reduction; speed, duty cycle, start-up torque, thermal rating and exact gearbox output must be selected."
        "Roller contact pressure, bearing life, pin bending, tyre tread pressure and uneven load sharing need detailed checks.",
        "The vehicle must be detected and its tyres correctly aligned; the two axle robots need synchronized load and height control.",
        "The actual wheel lift should be tested in simulation with suspension compliance, tyre deformation, chassis pitch/roll and robot floor unevenness."
      ],
      "sources":[
        {"name":"Hyundai WIA patent WO2026089261A1","url":"https://patents.google.com/patent/WO2026089261A1/en","use":"general lifting arms, linked deployment, roller and self-raising stopper concept"},
        {"name":"Hyundai Motor Group 2026 parking robot overview","url":"https://www.hyundaimotorgroup.com/en/infographics/parking-robot-smarter-space-utilization-safer-parking-experience","use":"wheel lifting and synchronized two-robot operation context"}
      ]
    }
    (OUT/"wheel_lift_mechanism_report_v1.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({
      "front_wheel_design_kN":round(SIZING["axle_loads"]["front_design_per_wheel_N"]/1000,3),
      "worst_arm_load_kN":round(SIZING["axle_loads"]["controlling_design_arm_load_N"]/1000,3),
      "arm_stress_MPa":round(SIZING["arm_beam"]["bending_stress_MPa"],2),
      "arm_fos":round(SIZING["arm_beam"]["yield_factor_of_safety"],2),
      "arm_deflection_mm":round(SIZING["arm_beam"]["tip_deflection_mm"],3),
      "wedge_stroke_mm":round(SIZING["wedge_actuator"]["stroke_mm"],2),
      "screw_torque_per_screw_Nm":round(SIZING["wedge_actuator"]["two_wedge_screw_torque_Nm"]/2,2),
      "module_pngs":module_outputs,
      "system":system_outputs,
      "board":board
    },indent=2))

if __name__=="__main__":
    main()
