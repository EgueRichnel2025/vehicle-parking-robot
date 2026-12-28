# SPDX-License-Identifier: Apache-2.0
import json

import pytest

vtk = pytest.importorskip("vtk", reason="requires optional VTK visualization profile")

from cad.vehicle.audits.build_underbody_coordinate_aligned_v2 import (
    DEFAULT_COMPONENT_REPORT,
    DEFAULT_VEHICLE,
    DEFAULT_VEHICLE_AUDIT,
    component_bounds_mm,
    run_audit,
)


def test_underbody_components_are_reprojected_into_vehicle_project_axes_read_only(tmp_path):
    report_path = tmp_path / "underbody_alignment_audit.json"
    vtp_path = tmp_path / "underbody_components_aligned.vtp"
    render_dir = tmp_path / "renders"
    result = run_audit(
        DEFAULT_VEHICLE,
        DEFAULT_COMPONENT_REPORT,
        DEFAULT_VEHICLE_AUDIT,
        report_path,
        vtp_path,
        render_dir,
    )

    assert result["all_checks_passed"]
    assert len(result["checks"]) == 22
    assert all(result["checks"].values())
    assert result["vehicle"]["actor_count"] == 79
    assert result["vehicle"]["dimensions_project_axes_m"] == pytest.approx(
        [4.6761403, 2.05, 1.41478], abs=2e-6
    )
    assert result["component_count"] == 25
    assert result["axis_checks"]["front_axle_is_positive_x"]
    assert result["axis_checks"]["rear_axle_is_negative_x"]
    assert result["axis_checks"]["front_labelled_components_are_positive_x_on_average"]
    assert result["axis_checks"]["rear_labelled_components_are_negative_x_on_average"]

    envelope = result["component_aabb_envelope_summary_m"]
    assert envelope["x_min"] == pytest.approx(-2.13)
    assert envelope["x_max"] == pytest.approx(2.25)
    assert envelope["y_min"] == pytest.approx(-0.784)
    assert envelope["y_max"] == pytest.approx(0.784)
    assert envelope["z_min"] == pytest.approx(0.146)
    assert envelope["z_max"] == pytest.approx(0.355)

    clearance = result["nominal_clearance_reference"]
    assert clearance["published_vehicle_minimum_ground_clearance_m"] == pytest.approx(0.1397)
    assert clearance["assumed_component_envelope_minimum_z_m"] == pytest.approx(0.146)
    assert clearance["robot_retracted_height_m"] == pytest.approx(0.11)
    assert clearance["global_published_clearance_minus_robot_height_m"] == pytest.approx(0.0297)
    assert clearance["assumed_component_envelope_minimum_z_minus_robot_height_m"] == pytest.approx(0.036)

    assert vtp_path.is_file() and vtp_path.stat().st_size > 0
    assert report_path.is_file()
    assert len(list(render_dir.glob("*.png"))) == 3
    reader = vtk.vtkXMLPolyDataReader()
    reader.SetFileName(str(vtp_path))
    reader.Update()
    poly = reader.GetOutput()
    assert poly.GetNumberOfCells() > 30000
    assert poly.GetCellData().GetArray("rgba").GetNumberOfComponents() == 4
    assert poly.GetCellData().GetArray("object_id").GetNumberOfTuples() == poly.GetNumberOfCells()
    names = poly.GetCellData().GetAbstractArray("object_name")
    unique_names = {names.GetValue(index) for index in range(names.GetNumberOfValues())}
    assert len(unique_names) == 104
    assert sum(name.startswith("vehicle_visual_actor_") for name in unique_names) == 79
    assert sum(name in {item["id"] for item in json.loads(DEFAULT_COMPONENT_REPORT.read_text())["component_models"]}
               for name in unique_names) == 25
    stored = json.loads(report_path.read_text(encoding="utf-8"))
    assert stored["all_checks_passed"]
    assert stored["vehicle_glb_sha256_before"] == stored["vehicle_glb_sha256_after"]
    assert stored["component_report_sha256_before"] == stored["component_report_sha256_after"]
    assert stored["vehicle_geometry_audit_sha256_before"] == stored["vehicle_geometry_audit_sha256_after"]


def test_component_bounds_keep_declared_project_frame_and_positive_heights():
    components = json.loads(DEFAULT_COMPONENT_REPORT.read_text(encoding="utf-8"))["component_models"]
    assert len(components) == 25
    for component in components:
        bounds = component_bounds_mm(component)
        assert bounds[0] < bounds[1]
        assert bounds[2] < bounds[3]
        assert bounds[4] < bounds[5]
