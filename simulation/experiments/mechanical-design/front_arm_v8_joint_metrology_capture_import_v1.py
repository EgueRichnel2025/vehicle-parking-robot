#!/usr/bin/env python3
"""Import the V8 metrology capture CSV and context JSON without touching source inputs."""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
from front_arm_v8_joint_metrology_v1 import MEASUREMENT_SPECS, validate_record  # noqa: E402

DEFAULT_CSV = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_capture_template_v1.csv"
DEFAULT_CONTEXT = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_context_template_v1.json"
DEFAULT_TEMPLATE = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_input_imported_v1.json"
DEFAULT_VALIDATION = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_import_validation_v1.json"
REQUIRED_COLUMNS = (
    "Measurement key", "Station réellement utilisée", "Lecture (mm)", "Méthode",
    "ID instrument", "Résolution (mm)", "Incertitude élargie (mm)",
    "Condition / note de mesure", "Photo / référence",
)
CONTEXT_KEYS = (
    "rhs_seam_description", "material_identification", "measurement_condition",
    "part_provenance", "measured_by", "measurement_date",
)


def _number(value: str, label: str, *, allow_negative: bool = False, allow_zero: bool = False) -> float:
    try:
        result = float(value.strip().replace(',', '.'))
    except (AttributeError, ValueError):
        raise ValueError(f"{label}: expected a numeric value")
    if not math.isfinite(result):
        raise ValueError(f"{label}: value must be finite")
    if not allow_negative and result < 0:
        raise ValueError(f"{label}: value must be nonnegative")
    if not allow_zero and result == 0:
        raise ValueError(f"{label}: value must be nonzero")
    return result


def _dict_rows(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8-sig")
    try:
        dialect = csv.Sniffer().sniff(text[:8192], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    return list(csv.DictReader(io.StringIO(text), dialect=dialect))


def _load_context(path: Path) -> dict[str, Any]:
    if path.suffix.lower() == ".csv":
        context: dict[str, str] = {}
        for row in _dict_rows(path):
                key = (row.get("Champ") or row.get("Field") or "").strip()
                value = (row.get("Valeur à renseigner") or row.get("Value") or "").strip()
                if key in CONTEXT_KEYS:
                    context[key] = value
        return context
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise ValueError("context JSON root must be an object")
    return loaded


def import_capture(csv_path: Path, context_path: Path, template_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    errors: list[str] = []
    try:
        context = _load_context(context_path)
        record = json.loads(template_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read context/template JSON: {exc}") from exc
    if not isinstance(context, dict):
        raise ValueError("context must resolve to a key/value object")
    for key in CONTEXT_KEYS:
        if not isinstance(context.get(key), str) or not context[key].strip():
            errors.append(f"context.{key} is missing; write 'non identifié/non documenté' when genuinely unknown")
    if isinstance(context.get("measurement_date"), str) and context["measurement_date"].strip():
        try:
            date.fromisoformat(context["measurement_date"])
        except ValueError:
            errors.append("context.measurement_date must use ISO format YYYY-MM-DD")

    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    try:
        rows = _dict_rows(csv_path)
        fieldnames = list(rows[0].keys()) if rows else []
        missing = [name for name in REQUIRED_COLUMNS if name not in fieldnames]
        if missing:
            errors.append("CSV missing columns: " + ", ".join(missing))
        for line_number, row in enumerate(rows, start=2):
            key = (row.get("Measurement key") or "").strip()
            if key not in MEASUREMENT_SPECS:
                errors.append(f"CSV line {line_number}: unknown measurement key {key!r}")
                continue
            grouped[key].append(row)
    except OSError as exc:
        raise ValueError(f"cannot read capture CSV: {exc}") from exc

    unknown = sorted(set(grouped) - set(MEASUREMENT_SPECS))
    if unknown:
        errors.append("unknown fields: " + ", ".join(unknown))
    for key in MEASUREMENT_SPECS:
        if len(grouped.get(key, [])) != 3:
            errors.append(f"{key}: expected exactly three capture rows, found {len(grouped.get(key, []))}")

    new_measurements: dict[str, Any] = {}
    for key, kind in MEASUREMENT_SPECS.items():
        observations: list[dict[str, Any]] = []
        metadata_rows: list[tuple[str, str, float, float]] = []
        seen_stations: set[str] = set()
        for row_index, row in enumerate(grouped.get(key, []), start=1):
            raw_value = (row.get("Lecture (mm)") or "").strip()
            if not raw_value:
                continue
            station = (row.get("Station réellement utilisée") or "").strip()
            if not station:
                errors.append(f"{key} row {row_index}: station réelle is required when a value is entered")
                continue
            station_key = station.casefold()
            if station_key in seen_stations:
                errors.append(f"{key}: duplicate station label {station!r}")
            seen_stations.add(station_key)
            try:
                value = _number(
                    raw_value,
                    f"{key} row {row_index}",
                    allow_negative=(kind == "signed"),
                    allow_zero=(kind in ("signed", "nonnegative")),
                )
            except ValueError as exc:
                errors.append(str(exc))
                continue
            if kind == "positive" and value <= 0:
                errors.append(f"{key}: values must be > 0 mm")
            if kind == "nonnegative" and value < 0:
                errors.append(f"{key}: values must be >= 0 mm")
            method = (row.get("Méthode") or "").strip()
            instrument = (row.get("ID instrument") or "").strip()
            if not method or not instrument:
                errors.append(f"{key} row {row_index}: method and instrument ID are required")
                continue
            try:
                resolution = _number(row.get("Résolution (mm)") or "", f"{key} resolution")
                uncertainty = _number(row.get("Incertitude élargie (mm)") or "", f"{key} expanded uncertainty", allow_zero=True)
            except ValueError as exc:
                errors.append(str(exc))
                continue
            metadata_rows.append((method, instrument, resolution, uncertainty))
            observation = {"station": station, "value_mm": value}
            note = (row.get("Condition / note de mesure") or "").strip()
            photo = (row.get("Photo / référence") or "").strip()
            if note:
                observation["condition_note"] = note
            if photo:
                observation["photo_reference"] = photo
            observations.append(observation)

        if metadata_rows and any(item != metadata_rows[0] for item in metadata_rows[1:]):
            errors.append(f"{key}: method, instrument, resolution and uncertainty must be consistent across its observations")
        if metadata_rows:
            method, instrument, resolution, uncertainty = metadata_rows[0]
        else:
            method = instrument = None
            resolution = uncertainty = None
        new_measurements[key] = {
            "status": "measured" if observations else "not_measured",
            "observations": observations,
            "method": method,
            "instrument": instrument,
            "resolution_mm": resolution,
            "expanded_uncertainty_mm": uncertainty,
        }

    if errors:
        raise ValueError("capture import rejected:\n- " + "\n- ".join(errors))

    record["context"] = context
    record["measurements"] = new_measurements
    record["status"] = "capture_imported_pending_validation"
    validation = validate_record(record)
    report = {
        "schema_version": "1.0",
        "study": "front_arm_v8_joint_metrology_capture_import_v1",
        "status": validation["status"],
        "measurement_definitions_expected": validation["measurement_definitions_expected"],
        "measurement_definitions_complete": validation["measurement_definitions_complete"],
        "measurement_definitions_incomplete": validation["measurement_definitions_incomplete"],
        "incomplete_measurements": validation["incomplete_measurements"],
        "warnings": validation["warnings"],
        "errors": validation["errors"],
        "design_acceptance": None,
        "fit_acceptance": None,
        "fea_restart_authorized": False,
        "manufacturing_release_authorized": False,
        "note": "Import only. Completeness does not constitute engineering acceptance or authorization.",
    }
    return record, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--context", type=Path, default=DEFAULT_CONTEXT)
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--validation-output", type=Path, default=DEFAULT_VALIDATION)
    args = parser.parse_args()
    try:
        record, report = import_capture(args.csv, args.context, args.template)
    except ValueError as exc:
        print("IMPORT_REJECTED", exc)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.validation_output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    args.validation_output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("IMPORT_WRITTEN", args.output)
    print("STATUS", report["status"])
    print("COMPLETE", f"{report['measurement_definitions_complete']}/{report['measurement_definitions_expected']}")
    print("VALIDATION", args.validation_output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
