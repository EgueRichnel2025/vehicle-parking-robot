#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate the retracted parking-robot configuration and its vehicle assembly.

This model is a design study. It tests the robot's own stowed envelope only;
it does not validate passage under the real vehicle underbody.
"""
from pathlib import Path
import json
import math
import vtk

ROOT = Path(__file__).resolve().parents[3]
ROBOT_DIR = ROOT / "cad" / "robot"
EXPORT_DIR = ROOT / "cad" / "exports" / "robot"
REPORT_DIR = ROOT / "cad" / "reports" / "robot"
SPEC_DIR = ROOT / "cad" / "robot" / "specifications"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
SPEC_DIR.mkdir(parents=True, exist_ok=True)
VEHICLE = ROOT / "cad" / "exports" / "vehicle" / "elantra_se_2025_reference_envelope.gltf"
RENDERS = ROOT / "assets" / "renders"
ROBOT_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
RENDERS.mkdir(parents=True, exist_ok=True)

P = {
    "configuration": "retracted_v1",
    "units": "mm",
    "base_length_x": 900.0,
    "base_width_y": 460.0,
    "target_total_height": 110.0,
    "main_chassis": [900.0, 460.0, 60.0],
    "wheel_diameter": 110.0,
    "wheel_width": 70.0,
    "wheelbase_reference": 2720.0,
    "front_track_reference": 1593.0,
    "rear_track_reference": 1603.0,
    "vehicle_tire_width_reference": 195.0,
    "axle_positions_x": {"front": 1360.0, "rear": -1360.0},
    "arm_count": 4,
    "arm_deployed_reach": 485.0,
    "arm_stowed_length": 180.0,
    "arm_stowed_width": 54.0,
    "arm_stowed_thickness": 10.0,
    "arm_pivot_x": [-280.0, 280.0],
    "arm_storage_y": [-195.0, 195.0],
    "contact_pad_size": [120.0, 70.0, 12.0],
    "contact_pad_stowed_center_x": [-100.0, 100.0],
    "contact_pad_stowed_center_y": [-195.0, 195.0],
    "vehicle_min_ground_clearance_reference": 140.0,
    "nominal_vertical_difference": 30.0,
    "design_assumptions": [
        "Each of the four arms rotates approximately 90 degrees into the longitudinal direction.",
        "Each arm telescopes from 485 mm working reach to 220 mm in its stored position.",
        "The four tire-contact pads stow over the side rails inside the base outline.",
        "Lift screws collapse flush within the stowed arm tips.",
        "110 mm is a target total envelope, not a verified vehicle-compatible height."
    ],
    "not_validated": [
        "actual vehicle underbody clearance over the full travel path and width",
        "collision with exhaust, shields, floor pan, suspension, or battery/fuel components",
        "structural strength, buckling, fatigue, stability, load sharing, braking and safety"
    ]
}
(SPEC_DIR / "robot_retracted_parameters_v1.json").write_text(json.dumps(P, indent=2) + "\n", encoding="utf-8")

COLORS = {
    "body": (0.22, 0.31, 0.39),
    "cover": (0.35, 0.45, 0.53),
    "dark": (0.055, 0.07, 0.085),
    "orange": (0.91, 0.36, 0.08),
    "metal": (0.68, 0.72, 0.75),
    "yellow": (0.95, 0.68, 0.12),
    "sensor": (0.12, 0.35, 0.42)
}

def matrix_for(center, axis="y"):
    m = vtk.vtkMatrix4x4()
    m.Identity()
    if axis == "z":  # local +Y -> global +Z
        rot = ((1,0,0),(0,0,-1),(0,1,0))
    elif axis == "x":  # local +Y -> global +X
        rot = ((0,1,0),(-1,0,0),(0,0,1))
    else:
        rot = ((1,0,0),(0,1,0),(0,0,1))
    for r in range(3):
        for c in range(3):
            m.SetElement(r,c,rot[r][c])
        m.SetElement(r,3,center[r])
    return m

def actor_from_source(renderer, source, name, color, center=(0,0,0),
                      axis="y", polydata_list=None, opacity=1.0, metallic=0.0):
    source.Update()
    t = vtk.vtkTransform()
    t.SetMatrix(matrix_for(center, axis))
    transformed = vtk.vtkTransformPolyDataFilter()
    transformed.SetTransform(t)
    transformed.SetInputConnection(source.GetOutputPort())
    transformed.Update()
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(transformed.GetOutputPort())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetObjectName(name)
    prop = actor.GetProperty()
    prop.SetColor(*color)
    prop.SetOpacity(opacity)
    prop.SetMetallic(metallic)
    prop.SetRoughness(0.4)
    prop.SetAmbient(0.35)
    prop.SetDiffuse(0.82)
    prop.SetSpecular(0.18)
    renderer.AddActor(actor)
    if polydata_list is not None:
        pd = vtk.vtkPolyData()
        pd.DeepCopy(transformed.GetOutput())
        polydata_list.append(pd)
    return actor

def box(renderer, name, center, size, color, meshes, opacity=1.0, metallic=0.0):
    s = vtk.vtkCubeSource()
    s.SetXLength(size[0]); s.SetYLength(size[1]); s.SetZLength(size[2])
    return actor_from_source(renderer, s, name, color, center, "y", meshes, opacity, metallic)

def cylinder(renderer, name, center, radius, length, axis, color, meshes, metallic=0.0):
    s = vtk.vtkCylinderSource()
    s.SetRadius(radius); s.SetHeight(length); s.SetResolution(48); s.CappingOn()
    return actor_from_source(renderer, s, name, color, center, axis, meshes, 1.0, metallic)

def add_robot(renderer, prefix, axle_x, meshes):
    # The outer base body defines the design envelope.
    box(renderer, prefix+"_base_shell", (axle_x,0,60), (900,460,60), COLORS["body"], meshes, metallic=0.18)

    # Two translucent central deck panels leave the arm/pad storage lanes open.
    # This avoids a solid cover intersecting the four stored tire-contact pads.
    box(renderer, prefix+"_transparent_deck_left", (axle_x,-68,107), (830,120,6),
        COLORS["cover"], meshes, opacity=0.23, metallic=0.25)
    box(renderer, prefix+"_transparent_deck_right", (axle_x,68,107), (830,120,6),
        COLORS["cover"], meshes, opacity=0.23, metallic=0.25)

    # Front/rear bumpers stay within the 900 mm longitudinal limit.
    box(renderer, prefix+"_front_bumper", (axle_x+438,0,58), (24,430,34), COLORS["dark"], meshes)
    box(renderer, prefix+"_rear_bumper", (axle_x-438,0,58), (24,430,34), COLORS["dark"], meshes)

    # Four wheel modules, gearboxes and flush wheel hubs.
    for sx in (-1,1):
        for sy in (-1,1):
            x = axle_x + sx*330
            y = sy*178
            cylinder(renderer, f"{prefix}_drive_wheel_{sx}_{sy}", (x,y,55), 55,70,"y",COLORS["dark"],meshes)
            cylinder(renderer, f"{prefix}_wheel_hub_{sx}_{sy}", (x,sy*216,55),29,10,"y",COLORS["metal"],meshes,0.72)
            box(renderer, f"{prefix}_motor_gearbox_{sx}_{sy}", (x,sy*105,67), (142,96,44), (0.17,0.20,0.23), meshes, metallic=0.25)

    # Central deployment drive and paired nut/guide blocks.
    cylinder(renderer, prefix+"_deployment_drive_shaft", (axle_x,0,76), 13,360,"y",COLORS["metal"],meshes,0.8)
    for sy in (-1,1):
        box(renderer, f"{prefix}_arm_sync_drive_{sy}", (axle_x,sy*105,77), (82,58,38), COLORS["orange"],meshes,metallic=0.2)

    # Four arms folded into the chassis footprint. The slider/boom is stored
    # longitudinally, with the support pad at its inner endpoint.
    for sx in (-1,1):
        for sy in (-1,1):
            pivot_x = axle_x + sx*280
            pivot_y = sy*195
            tip_x = axle_x + sx*100
            beam_center_x = (pivot_x + tip_x)/2.0

            cylinder(renderer, f"{prefix}_arm_pivot_{sx}_{sy}", (pivot_x,pivot_y,94), 29,12,"z",COLORS["metal"],meshes,0.72)

            # Outer fixed boom and inner telescopic slide, shown as two nested rails.
            box(renderer, f"{prefix}_stowed_arm_outer_{sx}_{sy}",
                (beam_center_x,pivot_y,94), (180,54,10), COLORS["orange"],meshes,metallic=0.18)
            box(renderer, f"{prefix}_stowed_arm_slider_{sx}_{sy}",
                (beam_center_x,pivot_y,100), (142,28,4), COLORS["metal"],meshes,metallic=0.7)

            # Low-profile, collapsed lift module and contact pad.
            cylinder(renderer, f"{prefix}_retracted_lift_screw_{sx}_{sy}",
                     (tip_x,pivot_y,96), 16,8,"z",COLORS["dark"],meshes,0.2)
            box(renderer, f"{prefix}_stowed_tire_pad_{sx}_{sy}",
                (tip_x,pivot_y,104), (120,70,12), COLORS["yellow"],meshes,metallic=0.25)
            # Small spherical joint centre under the pad, kept below its upper face.
            ball = vtk.vtkSphereSource()
            ball.SetCenter(0,0,0); ball.SetRadius(10)
            ball.SetThetaResolution(20); ball.SetPhiResolution(12)
            actor_from_source(renderer, ball, f"{prefix}_pad_joint_{sx}_{sy}",
                              COLORS["metal"], (tip_x,pivot_y,96), "y", meshes, metallic=0.65)

    # Flush proximity-sensor windows on the two ends of the base.
    for sx in (-1,1):
        for sy in (-1,1):
            cylinder(renderer, f"{prefix}_proximity_sensor_{sx}_{sy}",
                     (axle_x+sx*426,sy*145,58), 13,5,"x",COLORS["sensor"],meshes,0.15)

def setup_renderer():
    r = vtk.vtkRenderer()
    r.SetBackground(0.93,0.95,0.97)
    r.SetBackground2(0.78,0.84,0.89)
    r.GradientBackgroundOn()
    light = vtk.vtkLight()
    light.SetLightTypeToSceneLight()
    light.SetPosition(4200,-4700,6200)
    light.SetFocalPoint(0,0,60)
    light.SetIntensity(0.95)
    r.AddLight(light)
    return r

def save_png(window, path):
    cap = vtk.vtkWindowToImageFilter()
    cap.SetInput(window); cap.SetInputBufferTypeToRGBA(); cap.ReadFrontBufferOff(); cap.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(path)); writer.SetInputConnection(cap.GetOutputPort()); writer.Write()

# Single robot in retracted configuration.
unit_renderer = setup_renderer()
unit_meshes = []
add_robot(unit_renderer, "Retracted_robot", 0.0, unit_meshes)
unit_window = vtk.vtkRenderWindow()
unit_window.SetOffScreenRendering(1); unit_window.SetMultiSamples(0); unit_window.SetSize(1280,900)
unit_window.AddRenderer(unit_renderer)
cam = unit_renderer.GetActiveCamera()
cam.SetFocalPoint(0,0,55); cam.SetPosition(1500,-1900,2200); cam.SetViewUp(0,0,1)
cam.ParallelProjectionOn(); cam.SetParallelScale(900)
unit_renderer.ResetCameraClippingRange(); unit_window.Render()

exp = vtk.vtkGLTFExporter()
exp.SetRenderWindow(unit_window)
exp.SetFileName(str(EXPORT_DIR/"parking_robot_retracted_v1.gltf"))
exp.SetInlineData(True); exp.Write()
save_png(unit_window, RENDERS/"parking_robot_retracted_v1.png")

# Top view of the compact envelope.
cam.SetFocalPoint(0,0,50); cam.SetPosition(0,0,12000); cam.SetViewUp(0,1,0)
cam.SetParallelScale(650); unit_renderer.ResetCameraClippingRange(); unit_window.Render()
save_png(unit_window, RENDERS/"parking_robot_retracted_top_v1.png")

# STL export and independently measured mesh bounds.
append = vtk.vtkAppendPolyData()
for m in unit_meshes: append.AddInputData(m)
append.Update()
clean = vtk.vtkCleanPolyData(); clean.SetInputConnection(append.GetOutputPort()); clean.Update()
stl = vtk.vtkSTLWriter()
stl.SetFileName(str(EXPORT_DIR/"parking_robot_retracted_v1.stl"))
stl.SetInputConnection(clean.GetOutputPort()); stl.SetFileTypeToBinary(); stl.Write()
bounds = clean.GetOutput().GetBounds()
measured = {
    "x_length": round(bounds[1]-bounds[0],3),
    "y_width": round(bounds[3]-bounds[2],3),
    "z_height": round(bounds[5]-bounds[4],3),
    "bounds": [round(v,3) for v in bounds]
}

# Full vehicle + two retracted robots.
system_window = vtk.vtkRenderWindow()
system_window.SetOffScreenRendering(1); system_window.SetMultiSamples(0); system_window.SetSize(1440,1000)
imp = vtk.vtkGLTFImporter()
imp.SetFileName(str(VEHICLE)); imp.SetRenderWindow(system_window); imp.Update()
system_renderer = imp.GetRenderer()
system_renderer.SetBackground(0.93,0.95,0.97); system_renderer.SetBackground2(0.78,0.84,0.89)
system_renderer.GradientBackgroundOn()
car_actors = imp.GetImportedActors()
car_actors.InitTraversal()
for _ in range(car_actors.GetNumberOfItems()):
    a = car_actors.GetNextActor()
    a.GetProperty().SetOpacity(0.27)
    a.GetProperty().SetAmbient(0.45)
add_light = vtk.vtkLight()
add_light.SetLightTypeToSceneLight(); add_light.SetPosition(4200,-4700,6200)
add_light.SetFocalPoint(0,0,60); add_light.SetIntensity(0.95)
system_renderer.AddLight(add_light)
system_meshes = []
add_robot(system_renderer, "Front_robot_retracted", 1360.0, system_meshes)
add_robot(system_renderer, "Rear_robot_retracted", -1360.0, system_meshes)
sys_cam = system_renderer.GetActiveCamera()
sys_cam.SetFocalPoint(0,0,650); sys_cam.SetPosition(5600,-7200,8800)
sys_cam.SetViewUp(0,0,1); sys_cam.ParallelProjectionOn(); sys_cam.SetParallelScale(3500)
system_renderer.ResetCameraClippingRange(); system_window.Render()
sys_exp = vtk.vtkGLTFExporter()
sys_exp.SetRenderWindow(system_window)
sys_exp.SetFileName(str(EXPORT_DIR/"vehicle_parking_robot_retracted_system_v1.gltf"))
sys_exp.SetInlineData(True); sys_exp.Write()
save_png(system_window, RENDERS/"vehicle_parking_robot_retracted_system_v1.png")

vertical_gap = P["vehicle_min_ground_clearance_reference"] - measured["z_height"]
robot_half_width = measured["y_width"] / 2.0
front_inner_tire_face = P["front_track_reference"] / 2.0 - P["vehicle_tire_width_reference"] / 2.0
rear_inner_tire_face = P["rear_track_reference"] / 2.0 - P["vehicle_tire_width_reference"] / 2.0
front_plan_margin = front_inner_tire_face - robot_half_width
rear_plan_margin = rear_inner_tire_face - robot_half_width
report = {
    "status": "generated",
    "unit_gltf": str(EXPORT_DIR/"parking_robot_retracted_v1.gltf"),
    "unit_stl": str(EXPORT_DIR/"parking_robot_retracted_v1.stl"),
    "system_gltf": str(EXPORT_DIR/"vehicle_parking_robot_retracted_system_v1.gltf"),
    "unit_preview": str(RENDERS/"parking_robot_retracted_v1.png"),
    "top_preview": str(RENDERS/"parking_robot_retracted_top_v1.png"),
    "system_preview": str(RENDERS/"vehicle_parking_robot_retracted_system_v1.png"),
    "measured_stowed_mesh_envelope_mm": measured,
    "target_envelope_mm": [900.0,460.0,110.0],
    "envelope_checks": {
        "length_within_target": measured["x_length"] <= 900.0 + 1e-6,
        "width_within_target": measured["y_width"] <= 460.0 + 1e-6,
        "height_within_target": measured["z_height"] <= 110.0 + 1e-6
    },
    "reference_min_ground_clearance_mm": 140.0,
    "nominal_vertical_difference_mm": round(vertical_gap,3),
    "vertical_necessary_condition_only": measured["z_height"] < 140.0,
    "plan_view_tire_clearance": {
        "front_inner_tire_face_y_mm": round(front_inner_tire_face,3),
        "rear_inner_tire_face_y_mm": round(rear_inner_tire_face,3),
        "robot_half_width_mm": round(robot_half_width,3),
        "front_gap_per_side_mm": round(front_plan_margin,3),
        "rear_gap_per_side_mm": round(rear_plan_margin,3),
        "robot_base_fits_between_tire_inner_faces": front_plan_margin >= 0 and rear_plan_margin >= 0,
        "caveat": "Plan-view tire-sidewall comparison only; does not model suspension, exhaust, floorpan or other underbody components."
    },
    "vehicle_passage_validated": False,
    "vehicle_passage_blockers": [
        "The 140 mm value is a minimum ground-clearance reference, not a uniform free corridor.",
        "The actual underbody contour and its width/length distribution are not modeled.",
        "No collision test against exhaust, heat shields, floorpan or suspension has been run.",
        "Approach, steering and dynamic floor/vehicle tolerances remain untested."
    ],
    "arm_motion_concept": {
        "rotation": "approximately 90 degrees from transverse deployed orientation to longitudinal storage",
        "telescopic_reduction_mm": [485.0,180.0],
        "telescopic_retraction_ratio_percent": round((1-180/485)*100,2)
    },
    "mesh_count_unit": len(unit_meshes),
    "mesh_points_unit": clean.GetOutput().GetNumberOfPoints(),
    "mesh_cells_unit": clean.GetOutput().GetNumberOfCells(),
    "caveat": "Geometry study only. Does not establish load capacity, mechanical safety or vehicle compatibility."
}
(REPORT_DIR/"robot_retracted_validation_v1.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report,indent=2))
unit_window.Finalize(); system_window.Finalize()
