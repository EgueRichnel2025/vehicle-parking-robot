#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a first conceptual axle-handling robot and a two-robot vehicle scene.

All robot dimensions are design assumptions for CAD exploration, not Hyundai specifications.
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
VEHICLE_FILE = ROOT / "cad" / "exports" / "vehicle" / "elantra_se_2025_reference_envelope.gltf"
RENDER_DIR = ROOT / "assets" / "renders"
ROBOT_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
RENDER_DIR.mkdir(parents=True, exist_ok=True)

P = {
    "concept": "Axle-handling robot, conceptual version 0",
    "units": "mm",
    "quantity_per_vehicle": 2,
    "vehicle_axle_positions_x": {"front": 1360.0, "rear": -1360.0},
    "front_track": 1593.0,
    "rear_track": 1603.0,
    "base_length_x": 900.0,
    "base_width_y": 460.0,
    "base_height_retracted": 110.0,
    "drive_wheel_diameter": 110.0,
    "drive_wheel_width": 70.0,
    "arm_count": 4,
    "arm_pivot_x_offsets": [-280.0, 280.0],
    "arm_pivot_y": 195.0,
    "arm_tip_y": 680.0,
    "arm_length": 485.0,
    "arm_beam_width": 70.0,
    "arm_beam_thickness": 24.0,
    "lift_pad_x_length": 120.0,
    "lift_pad_y_width": 70.0,
    "tire_contact_x_offset": 280.0,
    "tire_width": 195.0,
    "tire_reference_radius": 317.25,
    "tire_axis": "Y",
    "tire_radial_plane": "X-Z",
    "chassis_height_is_target_only": True,
    "status": "conceptual geometry; actuator sizing, strength, stability and clearance not validated"
}
(SPEC_DIR / "robot_parameters_v0.json").write_text(json.dumps(P, indent=2) + "\n", encoding="utf-8")

BLUE = (0.25, 0.34, 0.42)
DARK = (0.075, 0.09, 0.105)
ORANGE = (0.92, 0.40, 0.09)
METAL = (0.65, 0.69, 0.72)
YELLOW = (0.93, 0.68, 0.12)

def add_light(renderer):
    light = vtk.vtkLight()
    light.SetLightTypeToSceneLight()
    light.SetPosition(3800, -4600, 5600)
    light.SetFocalPoint(0, 0, 80)
    light.SetIntensity(0.92)
    renderer.AddLight(light)

def add_poly_actor(renderer, source, name, color, poly_list=None, opacity=1.0, metallic=0.0, roughness=0.5):
    source.Update()
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(source.GetOutputPort())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetObjectName(name)
    prop = actor.GetProperty()
    prop.SetColor(*color)
    prop.SetOpacity(opacity)
    prop.SetMetallic(metallic)
    prop.SetRoughness(roughness)
    prop.SetAmbient(0.32)
    prop.SetDiffuse(0.82)
    prop.SetSpecular(0.18)
    renderer.AddActor(actor)
    if poly_list is not None:
        pd = vtk.vtkPolyData()
        pd.DeepCopy(source.GetOutput())
        poly_list.append(pd)
    return actor

def add_box(renderer, name, center, size, color, poly_list=None, opacity=1.0, metallic=0.0):
    src = vtk.vtkCubeSource()
    src.SetCenter(*center)
    src.SetXLength(size[0])
    src.SetYLength(size[1])
    src.SetZLength(size[2])
    return add_poly_actor(renderer, src, name, color, poly_list, opacity, metallic)

def add_cylinder(renderer, name, center, radius, height, axis, color, poly_list=None, metallic=0.0):
    src = vtk.vtkCylinderSource()
    # vtkCylinderSource is aligned with Y. Rotate around the origin, then
    # translate explicitly so cylinders keep their requested world position.
    src.SetCenter(0.0, 0.0, 0.0)
    src.SetRadius(radius)
    src.SetHeight(height)
    src.SetResolution(48)
    src.CappingOn()
    if axis in ("x", "z"):
        matrix = vtk.vtkMatrix4x4()
        matrix.Identity()
        if axis == "z":
            # +Y -> +Z (rotation +90 deg around X)
            rotation = ((1, 0, 0), (0, 0, -1), (0, 1, 0))
        else:
            # +Y -> +X (rotation -90 deg around Z)
            rotation = ((0, 1, 0), (-1, 0, 0), (0, 0, 1))
        for row in range(3):
            for col in range(3):
                matrix.SetElement(row, col, rotation[row][col])
            matrix.SetElement(row, 3, center[row])
        transform = vtk.vtkTransform()
        transform.SetMatrix(matrix)
        filt = vtk.vtkTransformPolyDataFilter()
        filt.SetTransform(transform)
        filt.SetInputConnection(src.GetOutputPort())
        source = filt
    else:
        src.SetCenter(*center)
        source = src
    return add_poly_actor(renderer, source, name, color, poly_list, 1.0, metallic, 0.35)


def add_oriented_box(renderer, name, center, size, normal, color, poly_list=None, metallic=0.0):
    """Create a box whose local Z axis follows the requested surface normal."""
    n = [float(v) for v in normal]
    norm = math.sqrt(sum(v*v for v in n))
    n = [v / norm for v in n]
    reference = [0.0, 0.0, 1.0]
    u = [reference[1]*n[2] - reference[2]*n[1],
         reference[2]*n[0] - reference[0]*n[2],
         reference[0]*n[1] - reference[1]*n[0]]
    u_norm = math.sqrt(sum(v*v for v in u))
    u = [v/u_norm for v in u]
    v = [n[1]*u[2] - n[2]*u[1],
         n[2]*u[0] - n[0]*u[2],
         n[0]*u[1] - n[1]*u[0]]
    src = vtk.vtkCubeSource()
    src.SetCenter(0.0, 0.0, 0.0)
    src.SetXLength(size[0])
    src.SetYLength(size[1])
    src.SetZLength(size[2])
    matrix = vtk.vtkMatrix4x4()
    matrix.Identity()
    for row in range(3):
        matrix.SetElement(row, 0, u[row])
        matrix.SetElement(row, 1, v[row])
        matrix.SetElement(row, 2, n[row])
        matrix.SetElement(row, 3, center[row])
    transform = vtk.vtkTransform()
    transform.SetMatrix(matrix)
    filt = vtk.vtkTransformPolyDataFilter()
    filt.SetTransform(transform)
    filt.SetInputConnection(src.GetOutputPort())
    return add_poly_actor(renderer, filt, name, color, poly_list, 1.0, metallic, 0.35)

def add_axle_robot(renderer, prefix, axle_x, poly_list=None, track=1593.0):
    # Low-profile mobile chassis: target height 110 mm with wheels included.
    add_box(renderer, prefix + "_main_chassis", (axle_x, 0, 62), (900, 460, 56), BLUE, poly_list, metallic=0.22)
    add_box(renderer, prefix + "_top_cover", (axle_x, 0, 101), (830, 405, 18), (0.36, 0.44, 0.51), poly_list, metallic=0.28)
    add_box(renderer, prefix + "_front_bumper", (axle_x + 448, 0, 63), (24, 430, 34), DARK, poly_list)
    add_box(renderer, prefix + "_rear_bumper", (axle_x - 448, 0, 63), (24, 430, 34), DARK, poly_list)

    # Four drive-wheel / motor modules (omnidirectional-wheel concept).
    for sx in (-1, 1):
        for sy in (-1, 1):
            x = axle_x + sx * 330
            y = sy * 178
            add_cylinder(renderer, f"{prefix}_drive_wheel_{sx}_{sy}", (x, y, 55), 55, 70, "y", DARK, poly_list)
            add_cylinder(renderer, f"{prefix}_wheel_hub_{sx}_{sy}", (x, sy * 216, 55), 29, 10, "y", METAL, poly_list, metallic=0.75)
            add_box(renderer, f"{prefix}_motor_gearbox_{sx}_{sy}", (x, sy * 105, 72), (142, 96, 54), (0.19, 0.22, 0.25), poly_list, metallic=0.25)

    # Central transverse drive/deployment shaft and synchronization blocks.
    add_cylinder(renderer, prefix + "_deployment_shaft", (axle_x, 0, 78), 13, 360, "y", METAL, poly_list, metallic=0.8)
    for sy in (-1, 1):
        add_box(renderer, prefix + f"_synchronizing_nut_{sy}", (axle_x, sy * 105, 78), (82, 58, 42), ORANGE, poly_list, metallic=0.15)

    # Four deployable arms: two contact points per tire (front/rear).
    # The tire is modeled as a cylinder whose axle is Y, so its radial circle
    # lies in the X-Z plane. Lateral offset Y locates the tire sidewall but
    # must NOT be included in the tire radius calculation.
    post_bottom = 96.0
    pad_thickness = 20.0
    tire_radius = P["tire_reference_radius"]
    tire_center_z = tire_radius
    contact_checks = []

    for sx in (-1, 1):
        for sy in (-1, 1):
            px = axle_x + sx * P["tire_contact_x_offset"]
            pivot_y = sy * P["arm_pivot_y"]
            tip_y = sy * P["arm_tip_y"]
            beam_center_y = (pivot_y + tip_y) / 2.0
            dx = P["tire_contact_x_offset"]
            if dx >= tire_radius:
                raise ValueError("Longitudinal contact offset must be smaller than tire radius")
            vertical_radius = math.sqrt(tire_radius**2 - dx**2)
            surface_z = tire_center_z - vertical_radius
            # Inner sidewall plane. The pad is centered on this face and spans
            # 60 mm into the nominal tire width (120 mm pad width total).
            inner_sidewall_y = sy * (track / 2.0 - P["tire_width"] / 2.0)
            normal = [sx * dx / tire_radius, 0.0, -vertical_radius / tire_radius]
            surface_point = [px, inner_sidewall_y, surface_z]
            pad_center = [surface_point[i] + normal[i] * pad_thickness / 2.0 for i in range(3)]
            post_top = pad_center[2] - 2.0
            post_height = post_top - post_bottom
            post_center = post_bottom + post_height / 2.0
            radial_distance = math.hypot(dx, vertical_radius)
            contact_checks.append({
                "side": "left" if sy > 0 else "right",
                "longitudinal_pair": "front" if sx > 0 else "rear",
                "surface_point_mm": [round(v, 3) for v in surface_point],
                "pad_center_mm": [round(v, 3) for v in pad_center],
                "surface_normal_xz": [round(normal[0], 6), round(normal[2], 6)],
                "radial_plane": "X-Z (tire axle is Y)",
                "radial_distance_xz_mm": round(radial_distance, 4),
                "pad_width_across_tire_mm": P["lift_pad_x_length"],
                "nominal_tire_width_overlap_mm": P["lift_pad_x_length"] / 2.0
            })
            add_cylinder(renderer, f"{prefix}_arm_pivot_{sx}_{sy}", (px, pivot_y, 88), 33, 26, "z", METAL, poly_list, metallic=0.7)
            add_box(renderer, f"{prefix}_swing_arm_{sx}_{sy}", (px, beam_center_y, 88), (P["arm_beam_width"], P["arm_length"], P["arm_beam_thickness"]), ORANGE, poly_list, metallic=0.18)
            add_box(renderer, f"{prefix}_arm_tip_{sx}_{sy}", (px, tip_y, 103), (110, 86, 22), (0.72, 0.30, 0.08), poly_list)
            add_cylinder(renderer, f"{prefix}_lift_screw_{sx}_{sy}", (px, inner_sidewall_y, post_center), 19, post_height, "z", METAL, poly_list, metallic=0.82)
            add_cylinder(renderer, f"{prefix}_lift_sleeve_{sx}_{sy}", (px, inner_sidewall_y, 114), 27, 36, "z", DARK, poly_list, metallic=0.25)
            add_oriented_box(renderer, f"{prefix}_tire_contact_pad_{sx}_{sy}", pad_center,
                             (P["lift_pad_x_length"], P["lift_pad_y_width"], pad_thickness),
                             normal, YELLOW, poly_list, metallic=0.25)
            # A spherical seat lets the support pad self-align to the tire contact normal.
            ball = vtk.vtkSphereSource()
            ball.SetCenter(*pad_center)
            ball.SetRadius(17)
            ball.SetThetaResolution(24)
            ball.SetPhiResolution(16)
            add_poly_actor(renderer, ball, f"{prefix}_pad_spherical_seat_{sx}_{sy}", METAL, poly_list, metallic=0.72)

    renderer.GetRenderWindow() if False else None
    return contact_checks

# Standalone robot unit, positioned at its own local axle origin.
unit_renderer = vtk.vtkRenderer()
unit_renderer.SetBackground(0.94, 0.96, 0.98)
unit_renderer.SetBackground2(0.78, 0.84, 0.89)
unit_renderer.GradientBackgroundOn()
add_light(unit_renderer)
unit_meshes = []
unit_contacts = add_axle_robot(unit_renderer, "Front_unit", 0.0, unit_meshes, P["front_track"])

unit_window = vtk.vtkRenderWindow()
unit_window.SetOffScreenRendering(1)
unit_window.SetMultiSamples(0)
unit_window.SetSize(1280, 900)
unit_window.AddRenderer(unit_renderer)
unit_camera = unit_renderer.GetActiveCamera()
unit_camera.SetFocalPoint(0, 0, 100)
unit_camera.SetPosition(1450, -1900, 2100)
unit_camera.SetViewUp(0, 0, 1)
unit_camera.ParallelProjectionOn()
unit_camera.SetParallelScale(950)
unit_renderer.ResetCameraClippingRange()
unit_window.Render()

unit_export = vtk.vtkGLTFExporter()
unit_export.SetRenderWindow(unit_window)
unit_export.SetFileName(str(EXPORT_DIR / "parking_robot_axle_unit_v0.gltf"))
unit_export.SetInlineData(True)
unit_export.Write()

append = vtk.vtkAppendPolyData()
for pd in unit_meshes:
    append.AddInputData(pd)
append.Update()
clean = vtk.vtkCleanPolyData()
clean.SetInputConnection(append.GetOutputPort())
clean.Update()
stl = vtk.vtkSTLWriter()
stl.SetFileName(str(EXPORT_DIR / "parking_robot_axle_unit_v0.stl"))
stl.SetInputConnection(clean.GetOutputPort())
stl.SetFileTypeToBinary()
stl.Write()

def save_png(window, path):
    capture = vtk.vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.SetInputBufferTypeToRGBA()
    capture.ReadFrontBufferOff()
    capture.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(path))
    writer.SetInputConnection(capture.GetOutputPort())
    writer.Write()

save_png(unit_window, RENDER_DIR / "parking_robot_axle_unit_v0.png")

# Full vehicle system with two synchronized axle robots.
system_window = vtk.vtkRenderWindow()
system_window.SetOffScreenRendering(1)
system_window.SetMultiSamples(0)
system_window.SetSize(1440, 1000)
vehicle_importer = vtk.vtkGLTFImporter()
vehicle_importer.SetFileName(str(VEHICLE_FILE))
vehicle_importer.SetRenderWindow(system_window)
vehicle_importer.Update()
system_renderer = vehicle_importer.GetRenderer()
system_renderer.SetBackground(0.92, 0.95, 0.97)
system_renderer.SetBackground2(0.78, 0.84, 0.89)
system_renderer.GradientBackgroundOn()
# Make the reference vehicle semi-transparent so the robot layout can be inspected.
vehicle_actors = vehicle_importer.GetImportedActors()
vehicle_actors.InitTraversal()
for _ in range(vehicle_actors.GetNumberOfItems()):
    a = vehicle_actors.GetNextActor()
    a.GetProperty().SetOpacity(0.30)
    a.GetProperty().SetAmbient(0.45)
    a.GetProperty().SetDiffuse(0.65)

add_light(system_renderer)
system_meshes = []
front_contacts = add_axle_robot(system_renderer, "Front_robot", 1360.0, system_meshes, P["front_track"])
rear_contacts = add_axle_robot(system_renderer, "Rear_robot", -1360.0, system_meshes, P["rear_track"])

sys_camera = system_renderer.GetActiveCamera()
sys_camera.SetFocalPoint(0, 0, 720)
sys_camera.SetPosition(5600, -7200, 8800)
sys_camera.SetViewUp(0, 0, 1)
sys_camera.ParallelProjectionOn()
sys_camera.SetParallelScale(3450)
system_renderer.ResetCameraClippingRange()
system_window.Render()

system_export = vtk.vtkGLTFExporter()
system_export.SetRenderWindow(system_window)
system_export.SetFileName(str(EXPORT_DIR / "vehicle_parking_robot_system_v0.gltf"))
system_export.SetInlineData(True)
system_export.Write()
save_png(system_window, RENDER_DIR / "vehicle_parking_robot_system_v0.png")

report = {
    "status": "generated",
    "single_robot_gltf": str(EXPORT_DIR / "parking_robot_axle_unit_v0.gltf"),
    "single_robot_stl": str(EXPORT_DIR / "parking_robot_axle_unit_v0.stl"),
    "system_gltf": str(EXPORT_DIR / "vehicle_parking_robot_system_v0.gltf"),
    "single_robot_preview": str(RENDER_DIR / "parking_robot_axle_unit_v0.png"),
    "system_preview": str(RENDER_DIR / "vehicle_parking_robot_system_v0.png"),
    "unit_actor_count": len(unit_meshes),
    "unit_mesh_points": clean.GetOutput().GetNumberOfPoints(),
    "robots_in_system": 2,
    "conceptual_base_envelope_mm": [P["base_length_x"], P["base_width_y"], P["base_height_retracted"]],
    "arm_reach_mm": P["arm_length"],
    "front_robot_contact_points": front_contacts,
    "rear_robot_contact_points": rear_contacts,
    "front_contact_radial_distance_xz_mm": [p["radial_distance_xz_mm"] for p in front_contacts],
    "rear_contact_radial_distance_xz_mm": [p["radial_distance_xz_mm"] for p in rear_contacts],
    "tire_axis": "Y",
    "tire_radial_plane": "X-Z",
    "caveat": "Concept only. No proof of vehicle clearance, lifting capacity, stability, strength, motor sizing or safety."
}
(REPORT_DIR / "robot_generation_report_v0.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, indent=2))
unit_window.Finalize()
system_window.Finalize()
