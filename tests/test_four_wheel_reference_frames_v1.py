# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
BLENDER = Path("/snap/bin/blender")
SCRIPT = ROOT / "cad/vehicle/tools/audit_wheel_reference_frames_v1.py"
SOURCE_BLEND = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend"
REFERENCE_SPEC = ROOT / "cad/vehicle/specifications/vehicle_reference_parameters.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_four_wheel_reference_frames_are_consistent_with_project_proxy(tmp_path):
    if not BLENDER.is_file():
        pytest.skip("Blender 5.2+ is required for wheel frame geometry audit")
    source_hash = sha256(SOURCE_BLEND)
    spec_hash = sha256(REFERENCE_SPEC)
    report_path = tmp_path / "four_wheel_reference_frames.json"
    result = subprocess.run(
        [
            str(BLENDER), "--background", str(SOURCE_BLEND),
            "--python", str(SCRIPT), "--",
            "--root", str(ROOT), "--source-blend", str(SOURCE_BLEND),
            "--spec", str(REFERENCE_SPEC), "--output", str(report_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + "\n" + result.stderr
    report = json.loads(report_path.read_text(encoding="utf-8"))

    assert report["all_checks_passed"]
    assert report["source_blend_unchanged"]
    assert report["reference_spec_unchanged"]
    assert report["source_blend_sha256_before"] == source_hash == sha256(SOURCE_BLEND)
    assert report["reference_spec_sha256_before"] == spec_hash == sha256(REFERENCE_SPEC)
    assert len(report["wheel_frames"]) == 4
    assert all(report["checks"].values())

    expected_centres = {
        "front_left": (1.3601701, 0.7962898, 0.31725),
        "front_right": (1.3601699, -0.7962902, 0.31725),
        "rear_left": (-1.3601699, 0.8013702, 0.31725),
        "rear_right": (-1.3601701, -0.8013698, 0.31725),
    }
    for wheel_id, expected in expected_centres.items():
        wheel = report["wheel_frames"][wheel_id]
        frame = wheel["reference_frame_vehicle_to_wheel"]
        assert frame["origin_xyz_m"] == pytest.approx(expected, abs=1e-6)
        assert frame["rotation_matrix_vehicle_from_wheel"] == [
            [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]
        ]
        assert wheel["measurement_checks"]["rim_mesh_centre_matches_tyre_mesh_centre_within_1mm"]
        assert wheel["measurement_checks"]["hub_mesh_centre_matches_tyre_mesh_centre_within_1mm"]
        assert wheel["measurement_checks"]["axle_thickness_axis_is_vehicle_y"]
        assert wheel["measurement_checks"]["nominal_tyre_bottom_matches_z0_within_1mm"]
        assert wheel["measurement_checks"]["all_passed"]
        assert wheel["tyre"]["object_origin_xyz_m"] == pytest.approx((0.0, 0.0, 0.0), abs=1e-9)
        assert wheel["tyre"]["mesh_centre_xyz_m"] == pytest.approx(expected, abs=1e-6)

    geometry = report["aggregate_measured_geometry"]
    assert geometry["wheelbase_m"] == pytest.approx(2.7203400, abs=1e-6)
    assert geometry["front_track_m"] == pytest.approx(1.5925800, abs=1e-6)
    assert geometry["rear_track_m"] == pytest.approx(1.6027400, abs=1e-6)
    assert geometry["mean_tire_radius_m"] == pytest.approx(0.31725, abs=1e-6)
    assert geometry["nominal_tire_ground_contact_z_m"] == pytest.approx(0.0, abs=1e-9)


def test_wheel_frames_do_not_claim_steering_or_mechanical_fitment():
    report = json.loads((ROOT / "cad/reports/vehicle/four_wheel_reference_frames_v1.json").read_text())
    limits = " ".join(report["limitations"]).lower()
    assert "not oem" in limits or "not oem" in " ".join(report["limitations"]).lower()
    assert "steering" in limits
    assert "physical test" in limits
    assert report["wheel_frame_convention"]["steering_axis"].startswith("+Z is a frame convention only")
