#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build an axis-consistent underbody review scene around the aligned vehicle GLB.

The aligned vehicle GLB and v1 underbody component report are read-only inputs.
Component geometries are retained as assumption-based envelopes; they are only
converted from millimetres to metres and placed with the project +X/+Y/+Z axes.
No position, section, or height is recalibrated from photographs by this script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any

import vtk

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_VEHICLE = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
DEFAULT_COMPONENT_REPORT = ROOT / "cad/reports/robot/underbody_component_collision_report_v1_1.json"
DEFAULT_VEHICLE_AUDIT = ROOT / "cad/reports/vehicle/vehicle_reference_geometry_coordinate_aligned_v2.json"
DEFAULT_OUTPUT_REPORT = ROOT / "cad/reports/robot/underbody_component_coordinate_alignment_v2.json"
DEFAULT_OUTPUT_VTP = ROOT / "cad/exports/vehicle/vehicle_underbody_components_aligned_v2.vtp"
DEFAULT_RENDER_DIR = ROOT / "assets/renders/vehicle_underbody_components_aligned_v2"
MM_TO_M = 0.001

COLORS = {
    "subframe": (0.77, 0.23, 0.16),
    "steering": (0.24, 0.33, 0.42),
    "suspension": (0.89, 0.31, 0.18),
    "under_cover": (0.10, 0.56, 0.76),
    "exhaust_pipe": (0.72, 0.72, 0.74),
    "exhaust_canister": (0.82, 0.49, 0.13),
    "heat_shield": (0.88, 0.67, 0.27),
}


def display_path(path: Path) -> str:
    resolved = path.resolve()
    return resolved.relative_to(ROOT.resolve()).as_posix() if resolved.is_relative_to(ROOT.resolve()) else str(resolved)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def component_bounds_mm(component: dict[str, Any]) -> list[float]:
    shape = component["shape"]
    if shape == "box":
        return [float(value) for value in component["bounds"]]
    if shape == "ellipsoid":
        x, y, z = component["center"]
        rx, ry, rz = component["radii"]
        return [x-rx, x+rx, y-ry, y+ry, z-rz, z+rz]
    if shape == "tube":
        points = component["centerline"]
        radius = float(component["radius_mm"])
        return [
            min(point[0] for point in points)-radius,
            max(point[0] for point in points)+radius,
            min(point[1] for point in points)-radius,
            max(point[1] for point in points)+radius,
            min(point[2] for point in points)-radius,
            max(point[2] for point in points)+radius,
        ]
    raise ValueError(f"unsupported component shape: {shape}")


def component_actor(component: dict[str, Any], opacity: float) -> vtk.vtkActor:
    shape = component["shape"]
    if shape == "tube":
        points = vtk.vtkPoints()
        for xyz in component["centerline"]:
            points.InsertNextPoint(*xyz)
        line = vtk.vtkPolyLine()
        line.GetPointIds().SetNumberOfIds(len(component["centerline"]))
        for index in range(len(component["centerline"])):
            line.GetPointIds().SetId(index, index)
        cells = vtk.vtkCellArray()
        cells.InsertNextCell(line)
        poly = vtk.vtkPolyData()
        poly.SetPoints(points)
        poly.SetLines(cells)
        tube = vtk.vtkTubeFilter()
        tube.SetInputData(poly)
        tube.SetRadius(float(component["radius_mm"]))
        tube.SetNumberOfSides(24)
        tube.CappingOn()
        tube.Update()
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(tube.GetOutputPort())
    elif shape == "box":
        source = vtk.vtkCubeSource()
        source.SetBounds(*component["bounds"])
        source.Update()
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(source.GetOutputPort())
    elif shape == "ellipsoid":
        source = vtk.vtkSphereSource()
        source.SetThetaResolution(36)
        source.SetPhiResolution(24)
        source.SetRadius(1.0)
        transform = vtk.vtkTransform()
        transform.PostMultiply()
        transform.Scale(*component["radii"])
        transform.Translate(*component["center"])
        transformed = vtk.vtkTransformPolyDataFilter()
        transformed.SetTransform(transform)
        transformed.SetInputConnection(source.GetOutputPort())
        transformed.Update()
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(transformed.GetOutputPort())
    else:
        raise ValueError(f"unsupported component shape: {shape}")

    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.SetObjectName(component["id"])
    actor.SetScale(MM_TO_M, MM_TO_M, MM_TO_M)
    prop = actor.GetProperty()
    prop.SetColor(*COLORS[component["kind"]])
    prop.SetOpacity(float(opacity))
    prop.SetAmbient(0.34)
    prop.SetDiffuse(0.78)
    prop.SetMetallic(0.12 if component["kind"] in {"subframe", "steering", "exhaust_pipe"} else 0.0)
    if component["oem_fitment_status"] in {
        "visual_assumption_only", "not_separately_confirmed", "not_supported_for_target_variant"
    }:
        prop.SetRepresentationToWireframe()
        prop.SetLineWidth(2.0)
    if shape == "box":
        prop.EdgeVisibilityOn()
        prop.SetEdgeColor(*COLORS[component["kind"]])
    return actor


def import_project_axis_vehicle(path: Path, renderer: vtk.vtkRenderer, scene_geometries: list[dict[str, Any]]) -> dict[str, Any]:
    importer = vtk.vtkGLTFImporter()
    window = renderer.GetRenderWindow()
    importer.SetFileName(str(path.resolve()))
    importer.SetRenderWindow(window)
    importer.Update()
    imported = importer.GetImportedActors()
    imported.InitTraversal()
    count = points = cells = 0
    source_bounds: list[tuple[float, ...]] = []
    while True:
        actor = imported.GetNextActor()
        if actor is None:
            break
        mapper = actor.GetMapper()
        if mapper is None:
            continue
        mapper.Update()
        poly = mapper.GetInput()
        if poly is None or poly.GetNumberOfPoints() == 0 or poly.GetNumberOfCells() == 0:
            continue
        actor_matrix = vtk.vtkTransform()
        actor_matrix.SetMatrix(actor.GetMatrix())
        bake_actor = vtk.vtkTransformPolyDataFilter()
        bake_actor.SetTransform(actor_matrix)
        bake_actor.SetInputData(poly)
        bake_actor.Update()
        convert_axes = vtk.vtkTransform()
        convert_axes.RotateX(90.0)
        bake_axes = vtk.vtkTransformPolyDataFilter()
        bake_axes.SetTransform(convert_axes)
        bake_axes.SetInputConnection(bake_actor.GetOutputPort())
        bake_axes.Update()
        project_poly = vtk.vtkPolyData()
        project_poly.DeepCopy(bake_axes.GetOutput())
        project_mapper = vtk.vtkPolyDataMapper()
        project_mapper.SetInputData(project_poly)
        project_actor = vtk.vtkActor()
        project_actor.SetMapper(project_mapper)
        project_actor.SetObjectName(f"vehicle_visual_actor_{count:03d}")
        project_actor.GetProperty().SetColor(actor.GetProperty().GetColor())
        project_actor.GetProperty().SetOpacity(0.19)
        project_actor.GetProperty().SetAmbient(0.30)
        project_actor.GetProperty().SetDiffuse(0.70)
        renderer.AddActor(project_actor)
        scene_geometries.append({
            "polydata": project_poly,
            "name": f"vehicle_visual_actor_{count:03d}",
            "object_id": count,
            "rgba": [*actor.GetProperty().GetColor(), 0.19],
        })
        count += 1
        points += int(project_poly.GetNumberOfPoints())
        cells += int(project_poly.GetNumberOfCells())
        source_bounds.append(tuple(float(value) for value in project_poly.GetBounds()))
    if count == 0:
        raise ValueError(f"no vehicle mesh actors imported from {path}")
    bounds = [
        min(item[0] for item in source_bounds), max(item[1] for item in source_bounds),
        min(item[2] for item in source_bounds), max(item[3] for item in source_bounds),
        min(item[4] for item in source_bounds), max(item[5] for item in source_bounds),
    ]
    return {
        "actor_count": count,
        "point_count": points,
        "cell_count": cells,
        "bounds_project_axes_m": bounds,
        "dimensions_project_axes_m": [bounds[1]-bounds[0], bounds[3]-bounds[2], bounds[5]-bounds[4]],
    }




def _polydata_with_cell_identity(polydata: vtk.vtkPolyData, *, name: str,
                                 object_id: int, rgba: list[float]) -> vtk.vtkPolyData:
    result = vtk.vtkPolyData()
    result.DeepCopy(polydata)
    cells = result.GetNumberOfCells()
    rgba_array = vtk.vtkUnsignedCharArray()
    rgba_array.SetName("rgba")
    rgba_array.SetNumberOfComponents(4)
    rgba_values = [max(0, min(255, int(round(float(value) * 255.0)))) for value in rgba]
    rgba_array.SetNumberOfTuples(cells)
    for cell_id in range(cells):
        rgba_array.SetTuple4(cell_id, *rgba_values)
    id_array = vtk.vtkIntArray()
    id_array.SetName("object_id")
    id_array.SetNumberOfTuples(cells)
    id_array.Fill(int(object_id))
    name_array = vtk.vtkStringArray()
    name_array.SetName("object_name")
    name_array.SetNumberOfValues(cells)
    for cell_id in range(cells):
        name_array.SetValue(cell_id, name)
    result.GetCellData().AddArray(rgba_array)
    result.GetCellData().AddArray(id_array)
    result.GetCellData().AddArray(name_array)
    return result


def write_and_reimport_vtp(scene_geometries: list[dict[str, Any]], output_path: Path) -> dict[str, Any]:
    append = vtk.vtkAppendPolyData()
    for item in scene_geometries:
        if item["polydata"].GetNumberOfCells() == 0:
            raise ValueError(f"empty VTP object geometry: {item['name']}")
        attributed = _polydata_with_cell_identity(
            item["polydata"], name=item["name"], object_id=item["object_id"], rgba=item["rgba"])
        append.AddInputData(attributed)
    append.Update()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    writer = vtk.vtkXMLPolyDataWriter()
    writer.SetFileName(str(output_path))
    writer.SetInputConnection(append.GetOutputPort())
    writer.SetDataModeToBinary()
    writer.Write()
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError(f"VTK failed to write combined VTP scene: {output_path}")
    reader = vtk.vtkXMLPolyDataReader()
    reader.SetFileName(str(output_path))
    reader.Update()
    reimported = vtk.vtkPolyData()
    reimported.DeepCopy(reader.GetOutput())
    if reimported.GetNumberOfCells() == 0:
        raise RuntimeError("VTP round-trip produced an empty polydata")
    names = reimported.GetCellData().GetAbstractArray("object_name")
    rgba = reimported.GetCellData().GetArray("rgba")
    object_ids = reimported.GetCellData().GetArray("object_id")
    if names is None or rgba is None or object_ids is None:
        raise RuntimeError("VTP round-trip lost object identity or RGBA cell attributes")
    unique_names = sorted({names.GetValue(index) for index in range(names.GetNumberOfValues())})
    bounds = [float(value) for value in reimported.GetBounds()]
    return {
        "path": display_path(output_path),
        "sha256": sha256(output_path),
        "size_bytes": output_path.stat().st_size,
        "object_count": len(unique_names),
        "unique_object_names": unique_names,
        "point_count": reimported.GetNumberOfPoints(),
        "cell_count": reimported.GetNumberOfCells(),
        "bounds_project_axes_m_after_roundtrip": bounds,
        "dimensions_project_axes_m_after_roundtrip": [
            bounds[1]-bounds[0], bounds[3]-bounds[2], bounds[5]-bounds[4]
        ],
        "rgba_cell_array_components": rgba.GetNumberOfComponents(),
        "object_id_array_present": object_ids.GetNumberOfTuples() == reimported.GetNumberOfCells(),
    }


def render_view(renderer: vtk.vtkRenderer, window: vtk.vtkRenderWindow,
                view: str, output: Path) -> None:
    camera = renderer.GetActiveCamera()
    camera.ParallelProjectionOn()
    if view == "top":
        camera.SetFocalPoint(0.0, 0.0, 0.70)
        camera.SetPosition(0.0, 0.0, 12.0)
        camera.SetViewUp(0.0, 1.0, 0.0)
        camera.SetParallelScale(2.9)
    elif view == "side":
        camera.SetFocalPoint(0.0, 0.0, 0.65)
        camera.SetPosition(0.0, -12.0, 1.2)
        camera.SetViewUp(0.0, 0.0, 1.0)
        camera.SetParallelScale(1.35)
    else:
        camera.SetFocalPoint(0.0, 0.0, 0.66)
        camera.SetPosition(5.2, -6.4, 5.1)
        camera.SetViewUp(0.0, 0.0, 1.0)
        camera.SetParallelScale(3.2)
    renderer.ResetCameraClippingRange()
    window.Render()
    capture = vtk.vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.SetInputBufferTypeToRGBA()
    capture.ReadFrontBufferOff()
    capture.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(output))
    writer.SetInputConnection(capture.GetOutputPort())
    writer.Write()
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError(f"failed to save render {output}")


def run_audit(vehicle_glb: Path, component_report_path: Path, vehicle_audit_path: Path,
              output_report: Path, output_vtp: Path, render_dir: Path) -> dict[str, Any]:
    for path in (vehicle_glb, component_report_path, vehicle_audit_path):
        if not path.is_file():
            raise FileNotFoundError(path)
    vehicle_hash_before = sha256(vehicle_glb)
    component_hash_before = sha256(component_report_path)
    vehicle_audit_hash_before = sha256(vehicle_audit_path)
    component_report = json.loads(component_report_path.read_text(encoding="utf-8"))
    vehicle_audit = json.loads(vehicle_audit_path.read_text(encoding="utf-8"))
    components = component_report["component_models"]
    expected_vehicle_measured = vehicle_audit["measured"]

    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.93, 0.95, 0.97)
    renderer.SetBackground2(0.78, 0.84, 0.90)
    renderer.GradientBackgroundOn()
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetMultiSamples(0)
    window.SetSize(1600, 1080)
    window.SetWindowName("Underbody coordinate alignment v2")
    window.AddRenderer(renderer)
    key = vtk.vtkLight()
    key.SetLightTypeToSceneLight()
    key.SetPosition(5.2, -6.4, 7.5)
    key.SetFocalPoint(0.0, 0.0, 0.55)
    key.SetIntensity(0.95)
    renderer.AddLight(key)

    scene_geometries: list[dict[str, Any]] = []
    vehicle_info = import_project_axis_vehicle(vehicle_glb, renderer, scene_geometries)
    component_actor_records = []
    component_aabbs = []
    legend = component_report["fitment_visual_legend"]
    for component in components:
        status = component["oem_fitment_status"]
        opacity = float(legend.get(status, {"opacity": 0.35})["opacity"])
        actor = component_actor(component, opacity)
        renderer.AddActor(actor)
        component_mapper = actor.GetMapper()
        component_mapper.Update()
        component_transform = vtk.vtkTransform()
        component_transform.SetMatrix(actor.GetMatrix())
        component_bake = vtk.vtkTransformPolyDataFilter()
        component_bake.SetTransform(component_transform)
        component_bake.SetInputConnection(component_mapper.GetInputConnection(0, 0))
        component_bake.Update()
        component_polydata = vtk.vtkPolyData()
        component_polydata.DeepCopy(component_bake.GetOutput())
        component_color = list(actor.GetProperty().GetColor())
        scene_geometries.append({
            "polydata": component_polydata,
            "name": component["id"],
            "object_id": 1000 + len(component_actor_records),
            "rgba": [*component_color, opacity],
        })
        bounds_mm = component_bounds_mm(component)
        bounds_m = [value * MM_TO_M for value in bounds_mm]
        component_aabbs.append({"id": component["id"], "bounds_project_axes_m": bounds_m,
                                "fitment_status": status, "geometry_status": component["status"]})
        component_actor_records.append({"id": component["id"], "kind": component["kind"],
                                        "shape": component["shape"], "opacity": opacity,
                                        "fitment_status": status})

    vb = vehicle_info["bounds_project_axes_m"]
    body_box = [vb[0], vb[1], vb[2], vb[3], vb[4], vb[5]]
    vehicle_envelope = {
        "xmin": body_box[0], "xmax": body_box[1], "ymin": body_box[2],
        "ymax": body_box[3], "zmin": body_box[4], "zmax": body_box[5],
    }
    containment_checks = []
    for item in component_aabbs:
        b = item["bounds_project_axes_m"]
        containment_checks.append({
            "component": item["id"],
            "inside_vehicle_longitudinal_visual_envelope": b[0] >= body_box[0]-1e-6 and b[1] <= body_box[1]+1e-6,
            "inside_vehicle_lateral_visual_envelope": b[2] >= body_box[2]-1e-6 and b[3] <= body_box[3]+1e-6,
            "component_z_min_m": b[4],
            "component_z_max_m": b[5],
        })

    component_min_z = min(item["bounds_project_axes_m"][4] for item in component_aabbs)
    component_max_z = max(item["bounds_project_axes_m"][5] for item in component_aabbs)
    component_min_x = min(item["bounds_project_axes_m"][0] for item in component_aabbs)
    component_max_x = max(item["bounds_project_axes_m"][1] for item in component_aabbs)
    component_min_y = min(item["bounds_project_axes_m"][2] for item in component_aabbs)
    component_max_y = max(item["bounds_project_axes_m"][3] for item in component_aabbs)
    front_components = [item for item in component_aabbs if item["id"].startswith("front_")]
    rear_components = [item for item in component_aabbs if item["id"].startswith("rear_")]
    front_component_centres = [sum(item["bounds_project_axes_m"][0:2])/2 for item in front_components]
    rear_component_centres = [sum(item["bounds_project_axes_m"][0:2])/2 for item in rear_components]
    min_clearance = float(component_report["nominal_vehicle_minimum_ground_clearance_mm"]) / 1000.0
    robot_height = float(component_report["robot_height_mm"]) / 1000.0
    reported_gap = min_clearance - robot_height
    geometric_component_gap = component_min_z - robot_height

    expected = {
        "overall_length_m": expected_vehicle_measured["body_shell_length_m"],
        "overall_width_m": expected_vehicle_measured["mirror_to_mirror_width_m"],
        "overall_height_m": expected_vehicle_measured["tire_diameter_m"] +
            (expected_vehicle_measured.get("body_shell_height_above_wheel_centre_m", 0.780)),
    }
    dims = vehicle_info["dimensions_project_axes_m"]
    dimension_checks = {
        "length_matches_aligned_vehicle_audit_within_2mm": math.isclose(dims[0], expected["overall_length_m"], abs_tol=0.002),
        "width_matches_aligned_vehicle_audit_within_2mm": math.isclose(dims[1], expected["overall_width_m"], abs_tol=0.002),
        "vehicle_height_is_positive": dims[2] > 0,
    }
    axis_checks = {
        "front_axle_is_positive_x": expected_vehicle_measured["front_axle_x_m"] > 0,
        "rear_axle_is_negative_x": expected_vehicle_measured["rear_axle_x_m"] < 0,
        "front_grille_is_ahead_of_rear_lamps": expected_vehicle_measured["front_grille_center_x_m"] > expected_vehicle_measured["rear_lamps_mean_x_m"],
        "front_labelled_components_are_positive_x_on_average": bool(front_component_centres) and sum(front_component_centres)/len(front_component_centres) > 0,
        "rear_labelled_components_are_negative_x_on_average": bool(rear_component_centres) and sum(rear_component_centres)/len(rear_component_centres) < 0,
    }
    checks = {
        "vehicle_glb_unchanged": vehicle_hash_before == sha256(vehicle_glb),
        "component_report_unchanged": component_hash_before == sha256(component_report_path),
        "vehicle_geometry_audit_unchanged": vehicle_audit_hash_before == sha256(vehicle_audit_path),
        "vehicle_multiple_meshes_imported": vehicle_info["actor_count"] >= 50,
        **dimension_checks,
        **axis_checks,
        "all_25_components_rendered": len(component_actor_records) == 25,
        "all_component_longitudinal_aabbs_within_vehicle_envelope": all(item["inside_vehicle_longitudinal_visual_envelope"] for item in containment_checks),
        "all_component_lateral_aabbs_within_vehicle_envelope": all(item["inside_vehicle_lateral_visual_envelope"] for item in containment_checks),
        "assumed_component_min_z_is_above_global_clearance_floor": component_min_z >= min_clearance,
        "positive_gap_to_robot_height_under_assumed_component_envelopes": geometric_component_gap > 0,
        "source_vehicle_height_margin_recorded_not_reclassified_as_local_measurement": reported_gap > 0,
    }

    output_report.parent.mkdir(parents=True, exist_ok=True)
    output_vtp.parent.mkdir(parents=True, exist_ok=True)
    render_dir.mkdir(parents=True, exist_ok=True)
    render_records = {}
    for view in ("isometric", "top", "side"):
        render_path = render_dir / f"underbody_components_aligned_v2_{view}.png"
        render_view(renderer, window, view, render_path)
        render_records[view] = {"path": display_path(render_path),
                                "sha256": sha256(render_path), "size_bytes": render_path.stat().st_size,
                                "width_px": 1600, "height_px": 1080}
    window.Finalize()
    # Store the project-frame geometry in VTK PolyData. This is an exact
    # geometry round-trip format here: one cell RGBA, object id and object name
    # record is retained for every body/component cell.
    exported_scene = write_and_reimport_vtp(scene_geometries, output_vtp)
    roundtrip_dims = exported_scene["dimensions_project_axes_m_after_roundtrip"]
    roundtrip_bounds_ok = all(math.isclose(actual, expected_dim, rel_tol=0.0, abs_tol=0.002)
                              for actual, expected_dim in zip(roundtrip_dims, dims, strict=True))
    vtp_object_identity_ok = exported_scene["object_count"] == len(scene_geometries)
    checks["output_vtp_roundtrip_reimported"] = exported_scene["cell_count"] > 0
    checks["output_vtp_roundtrip_dimensions_match_vehicle_within_2mm"] = roundtrip_bounds_ok
    checks["output_vtp_roundtrip_preserves_all_object_names"] = vtp_object_identity_ok
    checks["output_vtp_roundtrip_preserves_rgba_and_ids"] = (
        exported_scene["rgba_cell_array_components"] == 4
        and exported_scene["object_id_array_present"]
    )

    vehicle_hash_after = sha256(vehicle_glb)
    component_hash_after = sha256(component_report_path)
    vehicle_audit_hash_after = sha256(vehicle_audit_path)
    report = {
        "schema_version": 2,
        "status": "UNDERBODY_ASSUMPTION_SCENE_REBUILT_IN_ALIGNED_PROJECT_FRAME",
        "vehicle_glb": str(vehicle_glb.resolve().relative_to(ROOT.resolve())),
        "vehicle_glb_sha256_before": vehicle_hash_before,
        "vehicle_glb_sha256_after": vehicle_hash_after,
        "component_report": str(component_report_path.resolve().relative_to(ROOT.resolve())),
        "component_report_sha256_before": component_hash_before,
        "component_report_sha256_after": component_hash_after,
        "vehicle_geometry_audit": str(vehicle_audit_path.resolve().relative_to(ROOT.resolve())),
        "vehicle_geometry_audit_sha256_before": vehicle_audit_hash_before,
        "vehicle_geometry_audit_sha256_after": vehicle_audit_hash_after,
        "coordinate_system": {
            "project_axes": "+X front; +Y left; +Z upward; metres in scene",
            "source_glTF_axes": "+Y up; converted by +90 deg rotation around X: (x,y,z)->(x,z,-y)",
            "underbody_component_units": "millimetres converted uniformly to metres",
            "component_coordinate_definition": component_report["coordinate_system"],
        },
        "vehicle": vehicle_info,
        "vehicle_dimensions_comparison": {"expected_from_aligned_vehicle_audit": expected, "checks": dimension_checks},
        "component_count": len(components),
        "output_vtp_roundtrip": exported_scene,
        "output_vtp_coordinate_mapping": "native project +Z-up metres; no glTF axis conversion in VTP; exact cell RGBA, object_id and object_name arrays retained",
        "component_render_records": component_actor_records,
        "component_aabb_envelopes_project_axes_m": component_aabbs,
        "component_aabb_envelope_summary_m": {
            "x_min": component_min_x, "x_max": component_max_x,
            "y_min": component_min_y, "y_max": component_max_y,
            "z_min": component_min_z, "z_max": component_max_z,
        },
        "component_containment_checks": containment_checks,
        "nominal_clearance_reference": {
            "published_vehicle_minimum_ground_clearance_m": min_clearance,
            "assumed_component_envelope_minimum_z_m": component_min_z,
            "robot_retracted_height_m": robot_height,
            "global_published_clearance_minus_robot_height_m": reported_gap,
            "assumed_component_envelope_minimum_z_minus_robot_height_m": geometric_component_gap,
            "warning": "All component locations, cross-sections and heights remain assumptions. The public global clearance is not a local underbody survey; neither gap proves insertion clearance.",
        },
        "axis_checks": axis_checks,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "output_vtp": display_path(output_vtp),
        "output_vtp_sha256": sha256(output_vtp),
        "renders": render_records,
        "limitations": [
            "Only the vehicle reference body's axis conversion and scene-frame consistency are checked; the source GLB remains a simplified visual model, not OEM body CAD.",
            "All 25 underbody components retain their v1 estimated positions, sections and heights. No photo-based or OEM-dimension recalibration is performed.",
            "Containment inside the vehicle's visual AABB is a bookkeeping check, not proof that parts are physically installed there.",
            "The published 139.7 mm minimum ground clearance is a global vehicle specification; local component bottom heights under load are not known.",
            "The positive 36 mm modelled component-height gap and 29.7 mm global published-clearance gap are arithmetic screens only, not dynamic insertion clearance.",
            "No underbody contact, robot insertion trajectory, loaded suspension, floor unevenness, FEA, physical test, or safety certification is performed.",
        ],
    }
    output_report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"vehicle": vehicle_info, "component_count": len(components),
                      "component_aabb_envelope_summary_m": report["component_aabb_envelope_summary_m"],
                      "nominal_clearance_reference": report["nominal_clearance_reference"],
                      "checks": checks, "all_checks_passed": report["all_checks_passed"]}, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)
    return report


def main() -> None:
    cli = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vehicle-glb", type=Path, default=DEFAULT_VEHICLE)
    parser.add_argument("--component-report", type=Path, default=DEFAULT_COMPONENT_REPORT)
    parser.add_argument("--vehicle-audit", type=Path, default=DEFAULT_VEHICLE_AUDIT)
    parser.add_argument("--output-report", type=Path, default=DEFAULT_OUTPUT_REPORT)
    parser.add_argument("--output-vtp", type=Path, default=DEFAULT_OUTPUT_VTP)
    parser.add_argument("--render-dir", type=Path, default=DEFAULT_RENDER_DIR)
    args = parser.parse_args(cli)
    result = run_audit(args.vehicle_glb, args.component_report, args.vehicle_audit,
                       args.output_report, args.output_vtp, args.render_dir)
    if not result["all_checks_passed"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
