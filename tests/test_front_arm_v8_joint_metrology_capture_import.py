import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v8_joint_metrology_capture_import_v1.py"
CSV_TEMPLATE = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_capture_template_v1.csv"
CONTEXT_TEMPLATE = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_context_template_v1.json"
METROLOGY_TEMPLATE = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json"


def _module():
    spec = importlib.util.spec_from_file_location("front_arm_v8_joint_metrology_capture_import", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _context():
    return {
        "rhs_seam_description": "Soudure longitudinale visible côté droit",
        "material_identification": "non identifiée — à confirmer",
        "measurement_condition": "Pièces non chargées, température ambiante",
        "part_provenance": "Fixture de test synthétique, non représentative d'une pièce réelle",
        "measured_by": "TEST-OPERATOR",
        "measurement_date": "2026-12-15",
    }


def _read_rows():
    with CSV_TEMPLATE.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _write_inputs(tmp_path, rows, context=None):
    csv_path = tmp_path / "capture.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    context_path = tmp_path / "context.json"
    context_path.write_text(json.dumps(context or _context()), encoding="utf-8")
    return csv_path, context_path


def _full_rows():
    rows = _read_rows()
    for row in rows:
        row["Station réellement utilisée"] = row["Station proposée"]
        key = row["Measurement key"]
        if key.endswith("seam_offset_from_lower_datum_mm") or key.endswith("face_convexity_mm"):
            row["Lecture (mm)"] = "-0.15"
        elif key.startswith("interface.gap.") or key.endswith("runout_length_mm"):
            row["Lecture (mm)"] = "0.00"
        else:
            row["Lecture (mm)"] = "2.50"
        row["Méthode"] = "Méthode de mesure de test"
        row["ID instrument"] = "TEST-INSTRUMENT-01"
        row["Résolution (mm)"] = "0.01"
        row["Incertitude élargie (mm)"] = "0.02"
        row["Condition / note de mesure"] = "Donnée synthétique de test uniquement"
    return rows


def test_blank_capture_imports_as_incomplete_without_fabricated_readings(tmp_path):
    module = _module()
    csv_path, context_path = _write_inputs(tmp_path, _read_rows())
    record, report = module.import_capture(csv_path, context_path, METROLOGY_TEMPLATE)
    assert report["status"] == "incomplete_measurements"
    assert report["measurement_definitions_complete"] == 0
    assert all(not item["observations"] for item in record["measurements"].values())
    assert record["measurements"]["rhs.outer_width_mm"]["status"] == "not_measured"


def test_full_capture_preserves_signed_values_and_passes_completeness_only(tmp_path):
    module = _module()
    csv_path, context_path = _write_inputs(tmp_path, _full_rows())
    record, report = module.import_capture(csv_path, context_path, METROLOGY_TEMPLATE)
    assert report["status"] == "measurements_complete_pending_engineering_review"
    assert report["measurement_definitions_complete"] == 27
    assert record["measurements"]["rhs.seam_offset_from_lower_datum_mm"]["observations"][0]["value_mm"] == -0.15
    assert record["measurements"]["weld.face_convexity_mm"]["observations"][1]["value_mm"] == -0.15
    assert report["fit_acceptance"] is None
    assert report["fea_restart_authorized"] is False
    assert report["manufacturing_release_authorized"] is False


def test_capture_rejects_negative_value_for_positive_dimension(tmp_path):
    module = _module()
    rows = _full_rows()
    rows[0]["Lecture (mm)"] = "-1.0"
    csv_path, context_path = _write_inputs(tmp_path, rows)
    try:
        module.import_capture(csv_path, context_path, METROLOGY_TEMPLATE)
    except ValueError as exc:
        assert "must be > 0 mm" in str(exc) or "must be nonnegative" in str(exc)
    else:
        raise AssertionError("negative positive-only dimension must be rejected")


def test_capture_rejects_duplicate_station_label(tmp_path):
    module = _module()
    rows = _full_rows()
    rows[1]["Station réellement utilisée"] = rows[0]["Station réellement utilisée"]
    csv_path, context_path = _write_inputs(tmp_path, rows)
    try:
        module.import_capture(csv_path, context_path, METROLOGY_TEMPLATE)
    except ValueError as exc:
        assert "duplicate station label" in str(exc)
    else:
        raise AssertionError("duplicate stations must be rejected")


def test_capture_rejects_inconsistent_instrument_metadata_within_feature(tmp_path):
    module = _module()
    rows = _full_rows()
    rows[1]["ID instrument"] = "OTHER-INSTRUMENT"
    csv_path, context_path = _write_inputs(tmp_path, rows)
    try:
        module.import_capture(csv_path, context_path, METROLOGY_TEMPLATE)
    except ValueError as exc:
        assert "must be consistent across its observations" in str(exc)
    else:
        raise AssertionError("inconsistent metadata must be rejected")


def test_capture_rejects_missing_context_traceability(tmp_path):
    module = _module()
    csv_path, context_path = _write_inputs(tmp_path, _full_rows(), {**_context(), "measured_by": ""})
    try:
        module.import_capture(csv_path, context_path, METROLOGY_TEMPLATE)
    except ValueError as exc:
        assert "context.measured_by is missing" in str(exc)
    else:
        raise AssertionError("missing operator must be rejected")


def test_capture_rejects_incomplete_three_row_layout(tmp_path):
    module = _module()
    rows = _full_rows()[:-1]
    csv_path, context_path = _write_inputs(tmp_path, rows)
    try:
        module.import_capture(csv_path, context_path, METROLOGY_TEMPLATE)
    except ValueError as exc:
        assert "expected exactly three capture rows" in str(exc)
    else:
        raise AssertionError("missing capture row must be rejected")


def test_context_csv_is_supported_with_semicolon_delimiter(tmp_path):
    module = _module()
    context = _context()
    context_path = tmp_path / "context.csv"
    with context_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Champ", "Valeur à renseigner", "Aide"])
        for key, value in context.items():
            writer.writerow([key, value, ""])
    loaded = module._load_context(context_path)
    assert loaded == context


def test_importer_defaults_point_to_repository_root():
    module = _module()
    assert module.ROOT == ROOT
    assert module.DEFAULT_CSV.exists()
    assert module.DEFAULT_CONTEXT.exists()


def test_measurement_csv_supports_semicolon_delimiter_and_decimal_comma(tmp_path):
    module = _module()
    rows = _full_rows()
    for row in rows:
        row["Lecture (mm)"] = row["Lecture (mm)"].replace(".", ",")
    csv_path = tmp_path / "capture_fr.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter=";")
        writer.writeheader()
        writer.writerows(rows)
    context_path = tmp_path / "context.json"
    context_path.write_text(json.dumps(_context()), encoding="utf-8")
    record, report = module.import_capture(csv_path, context_path, METROLOGY_TEMPLATE)
    assert report["measurement_definitions_complete"] == 27
    assert record["measurements"]["rhs.outer_width_mm"]["observations"][0]["value_mm"] == 2.5
