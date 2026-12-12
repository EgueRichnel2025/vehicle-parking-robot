#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Render orthographic top and longitudinal-side views of the assembled wheel-lift module."""
from pathlib import Path
import json
import vtk

ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / "cad/exports/robot/mechanisms/wheel-lift/wheel_lift_transmission_inspection_v1.gltf"
OUT = ROOT / "assets/renders"
REPORTS = OUT / "reports"
OUT.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)
if not MODEL.is_file():
    raise SystemExit(f"Missing model: {MODEL}")

window = vtk.vtkRenderWindow()
window.SetSize(1800, 1200)
window.SetOffScreenRendering(1)
window.SetMultiSamples(0)
importer = vtk.vtkGLTFImporter()
importer.SetFileName(str(MODEL))
importer.SetRenderWindow(window)
importer.Update()
renderer = importer.GetRenderer()
renderer.SetBackground(0.93, 0.95, 0.97)
renderer.SetBackground2(0.78, 0.84, 0.89)
renderer.GradientBackgroundOn()

bounds = renderer.ComputeVisiblePropBounds()
if not bounds or bounds[0] >= bounds[1]:
    raise RuntimeError(f"Invalid imported bounds: {bounds}")
xmin, xmax, ymin, ymax, zmin, zmax = bounds
cx, cy, cz = (xmin+xmax)/2, (ymin+ymax)/2, (zmin+zmax)/2
sx, sy, sz = xmax-xmin, ymax-ymin, zmax-zmin
camera = renderer.GetActiveCamera()
camera.ParallelProjectionOn()
camera.SetFocalPoint(cx, cy, cz)
camera.SetViewUp(0, 0, 1)

# Top view: look down Z, with Y as the vertical screen direction.
camera.SetPosition(cx, cy, cz + max(sx, sy, sz) * 4.0)
camera.SetViewUp(0, 1, 0)
camera.SetParallelScale(max(sy/2.0, sx/3.0) * 1.18)

# Add a readable label to the render (not exported into the assembly GLTF).
def add_label(text):
    actor = vtk.vtkTextActor()
    actor.SetInput(text)
    actor.SetDisplayPosition(28, 1148)
    prop = actor.GetTextProperty()
    prop.SetFontSize(25)
    prop.SetBold(True)
    prop.SetColor(0.06, 0.10, 0.14)
    renderer.AddViewProp(actor)
    return actor

label = add_label("VUE DE DESSUS — MODULE ASSEMBLÉ, PNEU MASQUÉ")

def save(path):
    window.Render()
    renderer.ResetCameraClippingRange()
    image = vtk.vtkWindowToImageFilter()
    image.SetInput(window)
    image.SetInputBufferTypeToRGBA()
    image.ReadFrontBufferOff()
    image.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(path))
    writer.SetInputConnection(image.GetOutputPort())
    writer.Write()
    if not path.is_file() or path.stat().st_size < 10000:
        raise RuntimeError(f"Render output missing or too small: {path}")

TOP = OUT / "wheel_lift_transmission_inspection_top_v1.png"
SIDE = OUT / "wheel_lift_transmission_inspection_longitudinal_side_v1.png"
save(TOP)

# Longitudinal side profile: view from +X, so Y (module length) spans the view.
label.SetInput("VUE DE PROFIL LONGITUDINAL — MODULE ASSEMBLÉ, PNEU MASQUÉ")
camera.SetFocalPoint(cx, cy, cz)
camera.SetPosition(cx + max(sx, sy, sz) * 4.0, cy, cz)
camera.SetViewUp(0, 0, 1)
camera.SetParallelScale(max(sy/2.0, sz/2.0) * 1.18)
save(SIDE)
window.Finalize()

report = {
    "model": str(MODEL.relative_to(ROOT)),
    "bounds_mm": {"x": [xmin, xmax], "y": [ymin, ymax], "z": [zmin, zmax]},
    "extents_mm": {"x": sx, "y": sy, "z": sz},
    "top_view": str(TOP.relative_to(ROOT)),
    "longitudinal_side_view": str(SIDE.relative_to(ROOT)),
    "render_size_px": [1800, 1200],
    "scope": "orthographic static renders from the assembled tyre-hidden GLTF; no physical or collision validation"
}
(REPORTS / "wheel_lift_transmission_orthographic_views_v1.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
print(json.dumps(report, indent=2))
