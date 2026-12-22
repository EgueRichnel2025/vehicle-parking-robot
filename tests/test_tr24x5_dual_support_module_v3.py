import json
import struct
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3"
META = OUT / "tr24x5_dual_support_module_v3.json"
BLEND = OUT / "tr24x5_dual_support_module_v3.blend"
GLB = OUT / "tr24x5_dual_support_module_v3.glb"
V2 = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2/tr24x5_dual_support_module_v2.blend"


def metadata():
    return json.loads(META.read_text(encoding="utf-8"))


def glb_document():
    raw = GLB.read_bytes()
    assert len(raw) >= 20
    magic, version, total_length = struct.unpack("<4sII", raw[:12])
    assert magic == b"glTF"
    assert version == 2
    assert total_length == len(raw)
    chunk_length, chunk_type = struct.unpack("<I4s", raw[12:20])
    assert chunk_type == b"JSON"
    return json.loads(raw[20:20 + chunk_length].decode("utf-8"))


def test_v3_files_exist_and_v2_is_preserved():
    assert META.is_file() and META.stat().st_size > 0
    assert BLEND.is_file() and BLEND.stat().st_size > 0
    assert GLB.is_file() and GLB.stat().st_size > 0
    assert V2.is_file()
    for name in ("retracted.png", "full_lift.png"):
        image = OUT / "renders" / name
        assert image.is_file()
        assert image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert not list(OUT.glob("*.blend1"))


def test_v3_uses_two_lateral_20_47_reductions_and_keeps_centre_20_20():
    data = metadata()
    gears = data["gear_architecture"]
    assert data["status"] == "V3_TWIN_20_47_SIDE_REDUCTIONS_WITH_TOOTHLESS_PITCH_CONE_ENVELOPES_NOT_GEAR_RATING"
    assert gears["reduction_location"] == "two lateral output bevel meshes, one per screw"
    assert gears["overall_motor_to_screw_ratio"] == pytest.approx(2.35)
    assert gears["target_ratio"] == pytest.approx(2.342359224210625)
    assert gears["ratio_error_percent"] == pytest.approx(0.3262, abs=1e-4)
    assert gears["lateral_output_pairs"]["pinion_teeth"] == 20
    assert gears["lateral_output_pairs"]["gear_teeth"] == 47
    assert gears["lateral_output_pairs"]["module_mm"] == 1.5
    assert gears["lateral_output_pairs"]["face_width_mm"] == 8.0
    assert gears["central_input_pair"]["pinion_teeth"] == 20
    assert gears["central_input_pair"]["gear_teeth"] == 20
    assert gears["central_input_pair"]["ratio"] == 1.0


def test_v3_cross_shaft_is_extended_on_x_and_retains_original_bearing_stations():
    data = metadata()
    ext = data["cross_shaft_extension"]
    audit = data["geometry_audit_v3"]
    assert ext["old_crossshaft_span_mm"] == 496.0
    assert ext["new_crossshaft_span_mm"] == 516.5
    assert ext["new_crossshaft_bounds_x_mm"] == [-478.25, 38.25]
    assert ext["extension_each_end_mm"] == 7.25
    assert audit["cross_shaft_dimensions_mm"] == [516.5, 18.0, 18.0]
    assert audit["cross_shaft_world_bounds_mm"] == {
        "x": [-478.25, 38.25],
        "y": [-272.0, -254.0],
        "z": [3.0, 21.0],
    }
    assert audit["cross_shaft_support_stations_x_mm"] == [-420.0, -250.0, -236.0, -20.0]


def test_cross_shaft_end_retainers_are_adjacent_to_the_new_shaft_ends():
    audit = metadata()["geometry_audit_v3"]
    assert audit["end_retainer_centres_x_mm"] == [-476.75, 36.75]
    assert audit["end_retainer_x_bounds_mm"] == [[-478.25, -475.25], [35.25, 38.25]]


def test_lateral_gear_meshes_share_the_two_screw_axis_intersections():
    data = metadata()
    gears = data["gear_integration"]
    pairs = gears["lateral_reduction_pairs"]
    assert len(pairs) == 2
    assert pairs[0]["axis_intersection_mm"] == [-440.0, -263.0, 12.0]
    assert pairs[1]["axis_intersection_mm"] == [0.0, -263.0, 12.0]
    assert all(pair["ratio"] == pytest.approx(2.35) for pair in pairs)
    assert all(pair["pinion_outward_sign"] in (-1, 1) for pair in pairs)
    assert all(pair["wheel_outward_sign"] == -1 for pair in pairs)


def test_v3_pitch_cone_geometry_is_explicitly_toothless_and_not_a_manufacturing_model():
    data = metadata()
    text = data["gear_integration"]["tooth_model"].lower()
    assert "toothless" in text
    assert "toothless annular pitch-cone envelopes" in text
    assert data["gear_architecture"]["gear_toothed_geometry"].startswith("not modelled")
    limitations = " ".join(data["limitations"]).lower()
    assert "do not contain involute/straight-bevel tooth profiles" in limitations
    assert "a manufacturable contact pattern" in limitations


def test_lateral_guard_envelopes_fit_the_existing_foundation_in_first_pass():
    data = metadata()
    cases = data["gear_guard_envelopes"]["side_cases"]
    assert len(cases) == 2
    assert all(case["wireframe_rod_count"] == 12 for case in cases)
    assert all(case["outer_dimensions_mm"] == pytest.approx([79.674718445, 58.0, 79.674718445]) for case in cases)
    assert data["geometry_audit_v3"]["lateral_gear_case_to_foundation_top_gap_mm"] == pytest.approx(4.1626672539)
    assert "wireframe" in data["gear_guard_envelopes"]["construction"]


def test_central_1_to_1_input_mesh_is_kept_at_the_existing_drive_intersection():
    data = metadata()
    central = data["gear_integration"]["central_input_pair"]
    assert central["axis_intersection_mm"] == [-220.0, -263.0, 12.0]
    assert central["ratio"] == 1.0
    assert central["module_mm"] == 2.5
    assert central["face_width_mm"] == 10.0


def test_v3_motor_speed_and_lift_time_are_reconciled_to_integer_tooth_ratio():
    motion = metadata()["gear_architecture"]
    assert motion["motor_peak_speed_rpm_at_8s_trajectory"] == pytest.approx(1504.893)
    assert motion["lift_time_at_1500rpm_limit_s"] == pytest.approx(8.026096)


def test_v3_preserves_the_existing_prescribed_screw_and_carriage_animations():
    doc = glb_document()
    names = {item.get("name") for item in doc.get("animations", [])}
    assert "ROOT | rotating TR24x5 screwAction" in names
    assert "ROOT | rotating TR24x5 screw | pairedAction" in names
    assert "ROOT | translating 8 degree wedgeAction" in names
    assert "ROOT | vertical lift carriageAction" in names
    assert len(names) == 10
    # The power-transmission shafts are intentionally not animated until a
    # complete gear phase, ratio and motion law are implemented.
    assert not any("Cross shaft" in name or "Motor input" in name for name in names)


def test_glb_contains_the_new_pitch_cone_gears_and_no_legacy_blanks():
    doc = glb_document()
    names = {node.get("name", "") for node in doc.get("nodes", [])}
    expected = {
        "V3 Screw 1 | output bevel wheel 47T m1.5 | toothless pitch cone",
        "V3 Screw 2 | output bevel wheel 47T m1.5 | toothless pitch cone",
        "V3 Cross shaft | left output pinion 20T m1.5 | toothless pitch cone",
        "V3 Cross shaft | right output pinion 20T m1.5 | toothless pitch cone",
        "V3 Cross shaft | central input bevel gear 20T m2.5 | 1to1 toothless pitch cone",
        "V3 Motor input | mating bevel pinion 20T m2.5 | 1to1 toothless pitch cone",
        "Cross shaft | main bar Ø18 x 516.5 V3 extended for bevel pinions",
    }
    assert expected <= names
    assert not any("bevel gear blank" in name for name in names)
    assert len(doc.get("nodes", [])) >= 420
    assert len(doc.get("meshes", [])) >= 400


def test_v3_does_not_claim_gear_rating_or_manufacturing_release():
    data = metadata()
    assert data["gear_architecture_screen"]["screen_status"] == "comparative Lewis/package screen only"
    limitations = " ".join(data["limitations"]).lower()
    assert "no physical gear train has been manufactured or tested" in limitations
    assert "iso 10300" in limitations and "agma" in limitations
    assert "motor, braking, thermal duty" in limitations
    assert "no physical gear train has been manufactured or tested" in limitations
