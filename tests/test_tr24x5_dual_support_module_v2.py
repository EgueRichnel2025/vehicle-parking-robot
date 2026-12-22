import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2"
META = OUT / "tr24x5_dual_support_module_v2.json"
BLEND = OUT / "tr24x5_dual_support_module_v2.blend"
GLB = OUT / "tr24x5_dual_support_module_v2.glb"
V1_BLEND = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v1/tr24x5_dual_support_module_v1.blend"


def metadata():
    return json.loads(META.read_text(encoding="utf-8"))


def read_glb_json(path: Path) -> dict:
    raw = path.read_bytes()
    assert len(raw) >= 20
    magic, version, total_length = struct.unpack("<4sII", raw[:12])
    assert magic == b"glTF"
    assert version == 2
    assert total_length == len(raw)
    chunk_length, chunk_type = struct.unpack("<I4s", raw[12:20])
    assert chunk_type == b"JSON"
    return json.loads(raw[20:20 + chunk_length].decode("utf-8"))


def test_v2_outputs_exist_and_legacy_v1_is_preserved():
    assert META.is_file() and META.stat().st_size > 0
    assert BLEND.is_file() and BLEND.stat().st_size > 0
    assert GLB.is_file() and GLB.stat().st_size > 0
    assert V1_BLEND.is_file()
    assert (OUT / "renders/retracted.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert (OUT / "renders/full_lift.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert not list(OUT.glob("*.blend1"))


def test_v2_reports_updated_shaft_bearing_geometry():
    data = metadata()
    drive = data["updated_drive_geometry"]
    assert data["status"] == "UPDATED_PAIRED_ASSEMBLY_PACKAGING_NOT_MANUFACTURING_OR_STRENGTH_RELEASE"
    assert drive["screw_axes_x_mm"] == [-440.0, 0.0]
    assert drive["screw_root_core_length_mm"] == 620.0
    assert drive["screw_root_diameter_assumed_mm"] == 18.5
    assert drive["threaded_section_y_mm"] == [-235.0, 225.0]
    assert drive["fixed_7204_pair_centres_y_mm"] == [-326.0, -312.0]
    assert drive["distal_NU204_centre_y_mm"] == 240.0
    assert drive["gear_plane_y_mm"] == -263.0
    assert drive["cross_shaft_length_mm"] == 496.0
    assert drive["input_shaft_envelope_y_bounds_mm"] == [-413.0, -263.0]
    assert drive["input_shaft_envelope_length_mm"] == 150.0


def test_v2_preserves_the_prescribed_screw_kinematics_without_inventing_gear_ratio():
    data = metadata()
    motion = data["kinematics"]
    assert motion["frames"] == 120
    assert motion["fps"] == 24
    assert motion["wedge_horizontal_travel_mm"] == 284.61478889536835
    assert motion["screw_turns"] == 56.92295777907367
    assert motion["screw_rotation_frame_1_rad"] == 0.0
    assert motion["screw_rotation_frame_36_rad"] > 350.0
    assert motion["paired_screw_rotation_is_opposite"] is True
    assert motion["cross_shaft_and_motor_gear_animation"] == "not animated: gear ratio and motion law have not been selected"


def test_rotating_screw_parts_are_attached_with_axis_pivots():
    data = metadata()
    actions = data["integration_actions"]
    assert actions["rotating_shaft_parts_attached_to_existing_v1_roots"] == {
        "primary_x0": 17,
        "paired_x_minus440": 17,
    }
    assert actions["legacy_520mm_screw_and_generic_bearing_blocks_removed"] is True
    assert actions["legacy_motor_and_centre_drive_envelopes_removed"] is True
    assert actions["screw_root_axis_pivots_mm"] == {
        "primary_x0": [0.0, 0.0, 12.0],
        "paired_x_minus440": [-440.0, 0.0, 12.0],
    }
    assert "moved onto its screw axis" in actions["rotating_component_origin_policy"]


def test_packaging_clearances_are_nonnegative_and_report_four_mm_minimum():
    audit = metadata()["geometry_audit"]
    clearances = audit["clearance_checks_y_mm"]
    assert len(clearances) == 7
    assert min(clearances.values()) == 4.0
    assert audit["minimum_reported_clearance_mm"] == 4.0
    assert all(value >= 0 for value in clearances.values())


def test_nine_bearing_feet_and_four_standoffs_seat_on_concept_foundation():
    audit = metadata()["geometry_audit"]
    assert audit["bearing_mounting_foot_count"] == 9
    assert audit["foundation_standoff_count"] == 4
    assert all(row["inside_plate_xy"] for row in audit["bearing_mounting_foot_checks"])
    assert all(abs(row["foot_to_plate_top_gap_mm"]) < 1e-9 for row in audit["bearing_mounting_foot_checks"])
    assert all(abs(row["standoff_to_plate_bottom_gap_mm"]) < 1e-9 for row in audit["foundation_standoff_checks"])
    assert audit["foundation_plate_bounds_mm"] == {
        "x": [-560.0, 120.0],
        "y": [-495.0, 295.0],
        "z": [-52.0, -32.0],
    }


def test_glb_is_valid_gltf2_and_exports_screw_and_carriage_animations():
    data = read_glb_json(GLB)
    animation_names = {item.get("name") for item in data.get("animations", [])}
    assert "ROOT | rotating TR24x5 screwAction" in animation_names
    assert "ROOT | rotating TR24x5 screw | pairedAction" in animation_names
    assert "ROOT | translating 8 degree wedgeAction" in animation_names
    assert "ROOT | vertical lift carriageAction" in animation_names
    assert len(data["nodes"]) >= 390
    assert len(data["meshes"]) >= 370


def test_v2_metadata_retains_nonmanufacturing_limitations():
    limitations = " ".join(metadata()["limitations"]).lower()
    assert "gear teeth" in limitations
    assert "plate strength" in limitations
    assert "no hardware" in limitations
    assert "manufacturing" in limitations
