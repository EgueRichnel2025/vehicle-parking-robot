#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Interactive local viewer for the Vehicle Parking Robot glTF deliverables.

Usage from the repository root:
    python3 cad/tools/view_model.py system
    python3 cad/tools/view_model.py robot
    python3 cad/tools/view_model.py vehicle
"""
from pathlib import Path
import argparse
import vtk

ROOT = Path(__file__).resolve().parents[2]
MODELS = {
    "vehicle": ROOT / "cad/exports/vehicle/elantra_se_2025_reference_envelope.gltf",
    "robot": ROOT / "cad/exports/robot/parking_robot_axle_unit_v0.gltf",
    "system": ROOT / "cad/assemblies/vehicle-robot/vehicle_parking_robot_system_v0.gltf",
    "retracted": ROOT / "cad/exports/robot/parking_robot_retracted_v1.gltf",
    "retracted-system": ROOT / "cad/assemblies/vehicle-robot/vehicle_parking_robot_retracted_system_v1.gltf",
    "underbody": ROOT / "cad/exports/vehicle/vehicle_underbody_clearance_scene_v0.gltf",
    "underbody-components": ROOT / "cad/exports/vehicle/vehicle_underbody_components_v1.gltf",
    "underbody-components-oem": ROOT / "cad/exports/vehicle/vehicle_underbody_components_v1_1.gltf",
    "exhaust-with-rear-cat": ROOT / "cad/exports/vehicle/vehicle_exhaust_with_rear_cat_v1.gltf",
    "exhaust-without-rear-cat": ROOT / "cad/exports/vehicle/vehicle_exhaust_without_rear_cat_v1.gltf",
    "exhaust-conservative-union": ROOT / "cad/exports/vehicle/vehicle_exhaust_conservative_union_v1.gltf",
    "robot-compact-v2": ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted.gltf",
    "robot-compact-v2-deployed": ROOT / "cad/exports/robot/parking_robot_compact_v2_deployed.gltf",
    "system-compact-v2": ROOT / "cad/assemblies/vehicle-robot/vehicle_parking_robot_compact_v2_system.gltf",
    "clearance-compact-v2": ROOT / "cad/assemblies/vehicle-robot/vehicle_parking_robot_compact_v2_clearance.gltf",
    "wheel-lift-module-deployed": ROOT / "cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_deployed_v1.gltf",
    "wheel-lift-module-raised": ROOT / "cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_raised_v1.gltf",
    "wheel-lift-transmission-inspection": ROOT / "cad/exports/robot/mechanisms/wheel-lift/wheel_lift_transmission_inspection_v1.gltf",
    "wheel-lift-module-exploded": ROOT / "cad/exports/robot/mechanisms/wheel-lift/wheel_lift_module_exploded_v1.gltf",
    "wheel-lift-system": ROOT / "cad/assemblies/vehicle-robot/vehicle_two_robot_tread_lift_system_v1.gltf",
}

parser = argparse.ArgumentParser(description="Open a Vehicle Parking Robot 3D model.")
parser.add_argument("model", nargs="?", choices=MODELS, default="system")
args = parser.parse_args()
model_path = MODELS[args.model]
if not model_path.exists():
    raise SystemExit(f"Model not found: {model_path}. Run its build script first.")

window = vtk.vtkRenderWindow()
window.SetWindowName(f"Vehicle Parking Robot — {args.model}")
window.SetSize(1440, 960)
window.SetMultiSamples(4)

importer = vtk.vtkGLTFImporter()
importer.SetFileName(str(model_path))
importer.SetRenderWindow(window)
importer.Update()
renderer = importer.GetRenderer()
renderer.SetBackground(0.93, 0.95, 0.97)
renderer.SetBackground2(0.78, 0.84, 0.89)
renderer.GradientBackgroundOn()

camera = renderer.GetActiveCamera()
camera.ParallelProjectionOn()

def set_view(which):
    if which == "iso":
        if args.model in ("robot", "retracted"):
            camera.SetFocalPoint(0, 0, 110)
            camera.SetPosition(1550, -1900, 2100)
            camera.SetParallelScale(1000)
        elif args.model == "robot-compact-v2":
            camera.SetFocalPoint(0, 0, 45)
            camera.SetPosition(1050, -1300, 1500)
            camera.SetParallelScale(620)
        elif args.model == "robot-compact-v2-deployed":
            camera.SetFocalPoint(0, 0, 250)
            camera.SetPosition(1500, -1800, 2200)
            camera.SetParallelScale(1120)
        elif args.model == "wheel-lift-module-exploded":
            camera.SetFocalPoint(0, 500, 210)
            camera.SetPosition(1650, -1450, 2100)
            camera.SetParallelScale(950)
        elif args.model in ("wheel-lift-module-deployed", "wheel-lift-module-raised", "wheel-lift-transmission-inspection"):
            camera.SetFocalPoint(0, 410, 150)
            camera.SetPosition(1450, -1250, 1700)
            camera.SetParallelScale(1080)
        elif args.model == "wheel-lift-system":
            camera.SetFocalPoint(0, 0, 600)
            camera.SetPosition(5600, -7600, 9300)
            camera.SetParallelScale(3650)
        elif args.model == "vehicle":
            camera.SetFocalPoint(0, 0, 720)
            camera.SetPosition(5600, -7200, 5200)
            camera.SetParallelScale(3000)
        else:
            camera.SetFocalPoint(0, 0, 720)
            camera.SetPosition(5600, -7200, 8800)
            camera.SetParallelScale(3500)
        camera.SetViewUp(0, 0, 1)
    elif which == "top":
        camera.SetFocalPoint(0, 0, 700)
        camera.SetPosition(0, 0, 15000)
        camera.SetViewUp(0, 1, 0)
        if args.model == "wheel-lift-module-exploded":
            camera.SetFocalPoint(0, 500, 210)
            camera.SetParallelScale(950)
        elif args.model in ("wheel-lift-module-deployed", "wheel-lift-module-raised", "wheel-lift-transmission-inspection"):
            camera.SetParallelScale(1080)
        elif args.model in ("robot", "retracted", "robot-compact-v2", "robot-compact-v2-deployed"):
            camera.SetParallelScale(1120 if args.model == "robot-compact-v2-deployed" else 430)
        else:
            camera.SetParallelScale(2800)
    elif which == "side":
        camera.SetFocalPoint(0, 0, 700)
        camera.SetPosition(0, -15000, 1100)
        camera.SetViewUp(0, 0, 1)
        if args.model == "wheel-lift-module-exploded":
            camera.SetFocalPoint(0, 500, 210)
            camera.SetParallelScale(950)
        elif args.model in ("wheel-lift-module-deployed", "wheel-lift-module-raised", "wheel-lift-transmission-inspection"):
            camera.SetParallelScale(1080)
        elif args.model in ("robot", "retracted", "robot-compact-v2", "robot-compact-v2-deployed"):
            camera.SetParallelScale(1120 if args.model == "robot-compact-v2-deployed" else 430)
        else:
            camera.SetParallelScale(3000)
    renderer.ResetCameraClippingRange()
    window.Render()

set_view("iso")

# Orientation marker to make global X/Y/Z directions easy to understand.
axes = vtk.vtkAxesActor()
axes.SetTotalLength(250, 250, 250)
marker = vtk.vtkOrientationMarkerWidget()
marker.SetOrientationMarker(axes)

interactor = vtk.vtkRenderWindowInteractor()
interactor.SetRenderWindow(window)
style = vtk.vtkInteractorStyleTrackballCamera()
interactor.SetInteractorStyle(style)
marker.SetInteractor(interactor)
marker.SetViewport(0.0, 0.0, 0.18, 0.18)
marker.SetEnabled(1)
marker.InteractiveOff()

help_text = vtk.vtkTextActor()
help_text.SetInput(
    f"Vehicle Parking Robot — {args.model.upper()}\n"
    "Drag: rotate | wheel: zoom | right-drag: pan | 1: isometric | 2: top | 3: side | R: reset | Q: quit"
)
help_text.SetDisplayPosition(18, 18)
help_text.GetTextProperty().SetFontSize(16)
help_text.GetTextProperty().SetColor(0.08, 0.12, 0.17)
help_text.GetTextProperty().SetBold(True)
renderer.AddActor2D(help_text)

def on_keypress(obj, event):
    key = obj.GetKeySym().lower()
    if key == "1":
        set_view("iso")
    elif key == "2":
        set_view("top")
    elif key == "3":
        set_view("side")
    elif key == "r":
        renderer.ResetCamera()
        window.Render()
    elif key in ("q", "escape"):
        interactor.TerminateApp()

interactor.AddObserver("KeyPressEvent", on_keypress)
interactor.Initialize()
window.Render()
interactor.Start()
