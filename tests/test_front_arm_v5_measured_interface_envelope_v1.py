import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METROLOGY_SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v5_chassis_interface_metrology_v1.py"
ENVELOPE_SCRIPT = ROOT / "simulation/experiments/mechanical-design/derive_front_arm_v5_measured_interface_envelope_v1.py"
INPUT = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


metrology = load_module("v5_metrology_for_envelope_test", METROLOGY_SCRIPT)
envelope_module = load_module("v5_measured_envelope", ENVELOPE_SCRIPT)


def complete_item(value, uncertainty=0.05):
    return {
        "observations": [
            {"station": "near_pivot_end", "value_mm": value},
            {"station": "mount_zone_centre", "value_mm": value + 0.1},
            {"station": "far_end", "value_mm": value + 0.2},
        ],
        "method": "calibrated_physical_measurement",
        "instrument": "TEST-INSTRUMENT-001",
        "resolution_mm": 0.01,
        "expanded_uncertainty_mm": uncertainty,
        "notes": "synthetic test record; not physical vehicle data",
    }


def complete_record(structure_type="solid_bar"):
    record = metrology.create_template()
    record["context"].update({
        "sample_id": "SYNTHETIC-TEST-ONLY",
        "physical_measurement_available": True,
        "structure_type": structure_type,
        "material_identification": {"status": "identified", "grade": "TEST-GRADE", "evidence": "synthetic certificate reference"},
        "attachment_permissions": {"drilling": "prohibited", "welding": "prohibited"},
        "photo_references": ["synthetic-photo-a", "synthetic-photo-b"],
    })
    for name, kind in metrology.MEASUREMENT_SPECS.items():
        base = -0.1 if kind == "signed" else (0.2 if kind == "nonnegative" else 80.0)
        record["measurements"][name] = complete_item(base)
    if structure_type in {"closed_hollow_section", "open_channel"}:
        faces = ["top", "bottom", "inboard", "outboard"] if structure_type == "closed_hollow_section" else ["web", "upper_flange", "lower_flange"]
        record["context"]["required_wall_faces"] = faces
        for face in faces:
            record["wall_thickness_by_face"][face] = complete_item(4.0)
    return record


def test_blank_physical_record_does_not_produce_envelope():
    record = json.loads(INPUT.read_text(encoding="utf-8"))
    result = envelope_module.derive_envelope(record)
    assert result["status"] == "BLOCKED_INCOMPLETE_PHYSICAL_METROLOGY"
    assert result["derived_envelope"] is None
    assert result["geometry_generation_allowed"] is False
    assert result["support_geometry_generation_allowed"] is False


def test_complete_physical_record_derives_uncertainty_expanded_bounding_envelope():
    record = complete_record()
    record["measurements"]["host.outer_width_y_mm"] = complete_item(76.0, uncertainty=0.2)
    record["measurements"]["mount_zone.usable_length_x_mm"] = complete_item(120.0, uncertainty=0.3)
    result = envelope_module.derive_envelope(record)
    assert result["status"] == "MEASURED_ENVELOPE_READY_FOR_ENGINEERING_REVIEW"
    assert result["derived_envelope"]["outer_section"]["width_y"]["upper_bound_mm"] == 76.4
    assert result["derived_envelope"]["mount_zone"]["usable_length_x_lower_bound_mm"] == 119.7
    assert result["derived_envelope"]["full_section_topology_reconstructed"] is False
    assert result["support_geometry_generation_allowed"] is False
    assert result["manufacturing_release_authorized"] is False


def test_uncertainty_is_not_discarded_or_confused_with_resolution():
    record = complete_record()
    record["measurements"]["host.outer_height_z_mm"] = complete_item(88.0, uncertainty=0.4)
    result = envelope_module.derive_envelope(record)
    bounds = result["derived_envelope"]["outer_section"]["height_z"]
    assert bounds["expanded_uncertainty_mm"] == 0.4
    assert abs(bounds["upper_bound_mm"] - 88.6) < 1e-9
    assert abs(bounds["lower_bound_mm"] - 87.6) < 1e-9


def test_open_channel_keeps_topology_unresolved_even_with_wall_faces_measured():
    record = complete_record("open_channel")
    result = envelope_module.derive_envelope(record)
    assert result["status"] == "MEASURED_ENVELOPE_READY_FOR_ENGINEERING_REVIEW"
    assert result["derived_envelope"]["full_section_topology_reconstructed"] is False
    assert any("profile outline/drawing" in warning for warning in result["warnings"])
    assert result["support_geometry_generation_allowed"] is False


def test_invalid_measurement_never_creates_derived_parameters():
    record = complete_record()
    record["measurements"]["host.outer_width_y_mm"]["observations"][0]["value_mm"] = 0
    result = envelope_module.derive_envelope(record)
    assert result["status"] == "BLOCKED_INCOMPLETE_PHYSICAL_METROLOGY"
    assert result["derived_envelope"] is None
    assert result["errors"]
