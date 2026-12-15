import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v5_chassis_interface_metrology_v1.py"
INPUT = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json"
VALIDATION = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_metrology_validation_v1.json"
GEOMETRY = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_geometry_audit_v1.json"

spec = importlib.util.spec_from_file_location("v5_metrology", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


def complete_item(kind="positive", base=10.0):
    value = base if kind == "positive" else (0.2 if kind == "signed" else 0.0)
    return {
        "observations": [
            {"station": "near_pivot_end", "value_mm": value},
            {"station": "mount_zone_centre", "value_mm": value + (0.1 if kind == "positive" else 0.0)},
            {"station": "far_end", "value_mm": value + (0.2 if kind == "positive" else 0.0)},
        ],
        "method": "caliper_or_indicator_measurement",
        "instrument": "calibrated_instrument_id_001",
        "resolution_mm": 0.01,
        "expanded_uncertainty_mm": 0.05,
        "notes": "synthetic test data only",
    }


def complete_record(structure_type="solid_bar"):
    record = module.create_template()
    context = record["context"]
    context.update({
        "sample_id": "TEST-ONLY-001",
        "physical_measurement_available": True,
        "structure_type": structure_type,
        "material_identification": {"status": "identified", "grade": "TEST-GRADE", "evidence": "test certificate"},
        "attachment_permissions": {"drilling": "prohibited", "welding": "prohibited"},
        "photo_references": ["photo-a.jpg", "photo-b.jpg"],
    })
    for name, kind in module.MEASUREMENT_SPECS.items():
        record["measurements"][name] = complete_item(kind)
    if structure_type == "closed_hollow_section":
        context["required_wall_faces"] = ["top", "bottom", "inboard", "outboard"]
        for face in context["required_wall_faces"]:
            record["wall_thickness_by_face"][face] = complete_item("positive", 4.0)
    return record


def test_blank_template_has_no_invented_section_or_material_measurements():
    d = json.loads(INPUT.read_text(encoding="utf-8"))
    assert d["context"]["physical_measurement_available"] is False
    assert d["context"]["structure_type"] == "unknown"
    assert d["context"]["material_identification"]["status"] == "unverified"
    assert d["context"]["attachment_permissions"] == {"drilling": "unknown", "welding": "unknown"}
    assert all(not item["observations"] for item in d["measurements"].values())
    assert d["wall_thickness_by_face"] == {}


def test_blank_validation_is_incomplete_but_not_malformed():
    d = json.loads(VALIDATION.read_text(encoding="utf-8"))
    assert d["status"] == "incomplete_physical_interface_inputs"
    assert d["measurement_definitions_complete"] == 0
    assert d["measurement_definitions_expected"] == 17
    assert d["errors"] == []
    assert d["fastener_or_weld_sizing_authorized"] is False
    assert d["manufacturing_release_authorized"] is False


def test_geometry_audit_reproduces_anchor_overlap_and_surrounding_gaps():
    d = json.loads(GEOMETRY.read_text(encoding="utf-8"))
    a = d["anchor_interface"]
    assert a["projected_overlap_area_mm2"] == 902.0044
    assert a["plate_x_overhang_beyond_rail_end_mm"] == 2.9998
    assert a["nominal_z_plane_difference_mm"] == 0.0
    assert a["fastener_pattern_present"] is False
    assert d["end_crossmember"]["vertical_gap_to_anchor_plate_bottom_mm"] == 6.0
    assert d["end_crossmember"]["can_be_counted_as_support"] is False
    assert d["source_builder_line_check"]["uses_vtk_cube_source"] is True
    assert d["source_builder_line_check"]["rail_size_560_40_42_mm"] is True
    assert d["source_builder_line_check"]["no_hollow_section_or_wall_thickness_parameter"] is True


def test_solid_bar_can_be_complete_without_fake_wall_thickness():
    result = module.validate_record(complete_record("solid_bar"))
    assert result["status"] == "measurements_complete_pending_engineering_review"
    assert result["physical_interface_input_complete"] is True
    assert result["wall_faces_incomplete"] == []
    assert result["manufacturing_release_authorized"] is False


def test_closed_hollow_section_requires_each_declared_wall_face():
    record = complete_record("closed_hollow_section")
    record["wall_thickness_by_face"].pop("outboard")
    result = module.validate_record(record)
    assert result["physical_interface_input_complete"] is False
    assert "outboard" in result["wall_faces_incomplete"]
    record["wall_thickness_by_face"]["outboard"] = complete_item("positive", 4.0)
    result = module.validate_record(record)
    assert result["physical_interface_input_complete"] is True


def test_duplicate_stations_and_nonpositive_dimensions_are_rejected():
    record = complete_record("solid_bar")
    record["measurements"]["host.outer_width_y_mm"]["observations"][0]["value_mm"] = 0
    record["measurements"]["host.outer_width_y_mm"]["observations"][1]["station"] = "near_pivot_end"
    result = module.validate_record(record)
    assert result["status"] == "invalid_measurement_record"
    assert any("must be > 0" in e for e in result["errors"])
    assert any("station labels must be unique" in e for e in result["errors"])


def test_required_wall_faces_cannot_be_omitted_for_hollow_section():
    record = complete_record("closed_hollow_section")
    record["context"]["required_wall_faces"] = []
    result = module.validate_record(record)
    assert result["physical_interface_input_complete"] is False
    assert "required_wall_faces" in result["wall_faces_incomplete"]
