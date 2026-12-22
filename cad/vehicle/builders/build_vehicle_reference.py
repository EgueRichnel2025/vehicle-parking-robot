#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate a simplified, dimensioned 3D reference model of a 2025 Hyundai Elantra SE.

Coordinate system: X longitudinal (front +X), Y transverse, Z vertical.
This is an envelope/reference model, NOT OEM body CAD or an underbody clearance proof.
"""
from pathlib import Path
import json
import math
import vtk

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "cad" / "vehicle" / "specifications"
REPORT_DIR = ROOT / "cad" / "reports" / "vehicle"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR = ROOT / "cad" / "exports" / "vehicle"
RENDER = ROOT / "assets" / "renders"
OUT.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)
RENDER.mkdir(parents=True, exist_ok=True)

P = {
    "vehicle": "Hyundai Elantra SE 2025 (US specification, provisional reference)",
    "units": "mm",
    "overall_length": 4676.0,
    "overall_width": 1826.0,
    "overall_height": 1415.0,
    "wheelbase": 2720.0,
    "front_track": 1593.0,
    "rear_track": 1603.0,
    "tire": "195/65 R15",
    "tire_width": 195.0,
    "rim_diameter": 381.0,
    "tire_theoretical_diameter": 634.5,
    "tire_theoretical_radius": 317.25,
    "front_axle_x": 1360.0,
    "rear_axle_x": -1360.0,
    "front_wheel_y": 796.5,
    "rear_wheel_y": 801.5,
    "wheel_center_z": 317.25,
    "geometry_status": "simplified envelope; body silhouette and underbody geometry are illustrative"
}
(OUT / "vehicle_reference_parameters.json").write_text(json.dumps(P, indent=2) + "\n", encoding="utf-8")

renderer = vtk.vtkRenderer()
renderer.SetBackground(0.93, 0.95, 0.97)
renderer.SetBackground2(0.78, 0.83, 0.88)
renderer.GradientBackgroundOn()

actors = []
all_polydata = []

def add_actor(source, color, name, opacity=1.0, metallic=0.0, roughness=0.65):
    source.Update()
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(source.GetOutputPort())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*color)
    prop.SetOpacity(opacity)
    prop.SetMetallic(metallic)
    prop.SetRoughness(roughness)
    prop.SetAmbient(0.38)
    prop.SetDiffuse(0.82)
    prop.SetSpecular(0.18)
    prop.SetSpecularPower(24)
    actor.SetObjectName(name)
    renderer.AddActor(actor)
    actors.append(actor)

    poly = vtk.vtkPolyData()
    poly.DeepCopy(source.GetOutput())
    all_polydata.append(poly)
    return actor

def cube(name, center, size, color, **kwargs):
    src = vtk.vtkCubeSource()
    src.SetCenter(*center)
    src.SetXLength(size[0])
    src.SetYLength(size[1])
    src.SetZLength(size[2])
    src.SetBounds if False else None
    return add_actor(src, color, name, **kwargs)

def cylinder_y(name, center, radius, width, color, resolution=64, **kwargs):
    src = vtk.vtkCylinderSource()
    src.SetCenter(*center)
    src.SetRadius(radius)
    src.SetHeight(width)  # vtkCylinderSource axis is Y
    src.SetResolution(resolution)
    src.CappingOn()
    return add_actor(src, color, name, **kwargs)

# Lower body: deliberately simplified, kept narrow enough for the wheels to remain visible.
# Dimensions/silhouette are illustrative; only the outer vehicle envelope is dimensioned.
cube("Body_lower_envelope", (0, 0, 815), (4676, 1650, 330), (0.42, 0.56, 0.66),
     metallic=0.25, roughness=0.38)

# Cabin wedge: trapezoidal side profile extruded across the vehicle.
pts = vtk.vtkPoints()
vertices = [
    (-1450, -735, 980), (1350, -735, 980), (650, -620, 1415), (-700, -620, 1415),
    (-1450, 735, 980),  (1350, 735, 980),  (650, 620, 1415),  (-700, 620, 1415),
]
for q in vertices:
    pts.InsertNextPoint(*q)
faces = vtk.vtkCellArray()
for face in [(0,1,2,3), (4,7,6,5), (0,4,5,1), (0,3,7,4), (1,5,6,2), (3,2,6,7)]:
    ids = vtk.vtkIdList()
    for i in face:
        ids.InsertNextId(i)
    faces.InsertNextCell(ids)
cabin_pd = vtk.vtkPolyData()
cabin_pd.SetPoints(pts)
cabin_pd.SetPolys(faces)
normals = vtk.vtkPolyDataNormals()
normals.SetInputData(cabin_pd)
normals.ConsistencyOn()
normals.AutoOrientNormalsOn()
normals.SplittingOff()
normals.Update()
cabin_mapper_src = vtk.vtkPolyData()
cabin_mapper_src.DeepCopy(normals.GetOutput())
cabin_mapper = vtk.vtkPolyDataMapper()
cabin_mapper.SetInputData(cabin_mapper_src)
cabin_actor = vtk.vtkActor()
cabin_actor.SetMapper(cabin_mapper)
cabin_actor.GetProperty().SetColor(0.42, 0.56, 0.66)
cabin_actor.GetProperty().SetMetallic(0.25)
cabin_actor.GetProperty().SetRoughness(0.38)
cabin_actor.GetProperty().SetAmbient(0.38)
cabin_actor.GetProperty().SetDiffuse(0.82)
cabin_actor.GetProperty().SetSpecular(0.18)
cabin_actor.SetObjectName("Cabin_roof_envelope")
renderer.AddActor(cabin_actor)
actors.append(cabin_actor)
all_polydata.append(cabin_mapper_src)

# Dark glazed side panels, front/rear glass represented as simplified inserts.
def polygon_actor(name, points, color, opacity=1.0):
    v = vtk.vtkPoints()
    for p in points:
        v.InsertNextPoint(*p)
    poly = vtk.vtkPolygon()
    poly.GetPointIds().SetNumberOfIds(len(points))
    for i in range(len(points)):
        poly.GetPointIds().SetId(i, i)
    cells = vtk.vtkCellArray()
    cells.InsertNextCell(poly)
    data = vtk.vtkPolyData()
    data.SetPoints(v)
    data.SetPolys(cells)
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(data)
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(*color)
    actor.GetProperty().SetOpacity(opacity)
    actor.GetProperty().SetMetallic(0.1)
    actor.GetProperty().SetRoughness(0.22)
    actor.GetProperty().SetAmbient(0.26)
    actor.GetProperty().SetDiffuse(0.82)
    actor.SetObjectName(name)
    renderer.AddActor(actor)
    actors.append(actor)
    all_polydata.append(data)

for sign in (-1, 1):
    y0, y1 = sign * 742, sign * 628
    polygon_actor(
        "Side_glazing_left" if sign < 0 else "Side_glazing_right",
        [(-1280, y0, 1015), (-650, y1, 1365), (560, y1, 1365), (1165, y0, 1015)],
        (0.055, 0.105, 0.15), 0.94
    )

# Front and rear windshield planes.
polygon_actor("Front_windshield",
              [(1240,-700,1000),(1240,700,1000),(680,600,1378),(680,-600,1378)],
              (0.055,0.105,0.15), 0.90)
polygon_actor("Rear_glass",
              [(-1330,-700,1000),(-650,-600,1378),(-650,600,1378),(-1330,700,1000)],
              (0.055,0.105,0.15), 0.90)

# A discreet front grille and rear lamp markers; visual landmarks, not OEM details.
cube("Front_grille", (2332, 0, 790), (10, 520, 105), (0.08, 0.11, 0.14), roughness=0.35)
for side in (-1, 1):
    cube("Rear_lamp", (-2330, side * 540, 850), (10, 230, 95), (0.72, 0.08, 0.07), roughness=0.3)
    # Side mirrors bring the overall transverse envelope close to the 1826 mm reference.
    cube("Side_mirror", (930, side * 860, 1090), (185, 105, 72), (0.18, 0.25, 0.32), metallic=0.25)

# Wheels: nominal geometry derived from 195/65 R15 marking, not measured loaded radius.
for axle, x, track in [
    ("Front", P["front_axle_x"], P["front_track"]),
    ("Rear", P["rear_axle_x"], P["rear_track"]),
]:
    yoff = track / 2.0
    for side, y in [("Left", yoff), ("Right", -yoff)]:
        cylinder_y(f"{axle}_{side}_tire", (x, y, P["wheel_center_z"]),
                   P["tire_theoretical_radius"], P["tire_width"],
                   (0.035, 0.04, 0.047), resolution=72, roughness=0.96)
        for sign in (-1, 1):
            face_y = y + sign * 91
            cylinder_y(f"{axle}_{side}_{'outer' if sign == 1 else 'inner'}_rim",
                       (x, face_y, P["wheel_center_z"]), 184, 9,
                       (0.62, 0.66, 0.70), resolution=64, metallic=0.82, roughness=0.28)
            cylinder_y(f"{axle}_{side}_hub",
                       (x, face_y + sign * 5, P["wheel_center_z"]), 62, 12,
                       (0.22, 0.25, 0.28), resolution=48, metallic=0.8, roughness=0.24)

# Mirrors + tires must remain within published overall width (1826 mm).
# The model's outer envelope is 4676 x 1826 x 1415 mm by reference definition.

# Combine every mesh for a neutral STL exchange copy (STL has no material/color information).
append = vtk.vtkAppendPolyData()
for pd in all_polydata:
    append.AddInputData(pd)
append.Update()
clean = vtk.vtkCleanPolyData()
clean.SetInputConnection(append.GetOutputPort())
clean.Update()
stl = vtk.vtkSTLWriter()
stl.SetFileName(str(EXPORT_DIR / "elantra_se_2025_reference_envelope.stl"))
stl.SetInputConnection(clean.GetOutputPort())
stl.SetFileTypeToBinary()
stl.Write()

# Export a material-preserving glTF scene with named VTK actors.
window = vtk.vtkRenderWindow()
window.SetSize(1440, 1000)
window.SetWindowName("Vehicle reference envelope")
window.SetMultiSamples(0)
window.AddRenderer(renderer)
window.SetOffScreenRendering(1)

camera = renderer.GetActiveCamera()
camera.SetFocalPoint(0, 0, 720)
camera.SetPosition(5200, -6500, 11500)
camera.SetViewUp(0, 0, 1)
camera.ParallelProjectionOn()
camera.SetParallelScale(3300)
renderer.ResetCameraClippingRange()

window.Render()
exporter = vtk.vtkGLTFExporter()
exporter.SetFileName(str(EXPORT_DIR / "elantra_se_2025_reference_envelope.gltf"))
exporter.SetRenderWindow(window)
exporter.SetInlineData(True)
exporter.Write()

# A clean preview render; this is a visual review image, not a drawing.
capture = vtk.vtkWindowToImageFilter()
capture.SetInput(window)
capture.SetInputBufferTypeToRGBA()
capture.ReadFrontBufferOff()
capture.Update()
png = vtk.vtkPNGWriter()
png.SetFileName(str(RENDER / "vehicle_reference_envelope.png"))
png.SetInputConnection(capture.GetOutputPort())
png.Write()

# Additional top view makes the four wheel locations directly inspectable.
camera.SetFocalPoint(0, 0, 700)
camera.SetPosition(0, 0, 12500)
camera.SetViewUp(0, 1, 0)
camera.ParallelProjectionOn()
camera.SetParallelScale(2750)
renderer.ResetCameraClippingRange()
window.Render()
capture2 = vtk.vtkWindowToImageFilter()
capture2.SetInput(window)
capture2.SetInputBufferTypeToRGBA()
capture2.ReadFrontBufferOff()
capture2.Update()
png2 = vtk.vtkPNGWriter()
png2.SetFileName(str(RENDER / "vehicle_reference_top.png"))
png2.SetInputConnection(capture2.GetOutputPort())
png2.Write()

# Persist a compact validation report alongside the model.
report = {
    "status": "generated",
    "gltf": str(EXPORT_DIR / "elantra_se_2025_reference_envelope.gltf"),
    "stl": str(EXPORT_DIR / "elantra_se_2025_reference_envelope.stl"),
    "preview": str(RENDER / "vehicle_reference_envelope.png"),
    "top_view": str(RENDER / "vehicle_reference_top.png"),
    "actors": len(actors),
    "mesh_points": clean.GetOutput().GetNumberOfPoints(),
    "mesh_cells": clean.GetOutput().GetNumberOfCells(),
    "nominal_dimensions_mm": [P["overall_length"], P["overall_width"], P["overall_height"]],
    "wheelbase_mm": P["wheelbase"],
    "tracks_mm": [P["front_track"], P["rear_track"]],
    "tire_diameter_mm": P["tire_theoretical_diameter"],
    "caveat": "Simplified visual reference model; body shape, chassis and underbody are not OEM CAD."
}
(REPORT_DIR / "model_generation_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report, indent=2))
window.Finalize()
