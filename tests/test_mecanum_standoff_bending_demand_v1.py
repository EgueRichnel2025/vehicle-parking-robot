import json
from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_compact_v2_mecanum_standoff_bending_demand_v1.py"
spec = importlib.util.spec_from_file_location("standoff_audit", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def reports():
    import csv
    with (ROOT / "simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return (
        json.loads((ROOT / "simulation/results/compact_v2_mecanum_physical_load_path_v1.json").read_text()),
        json.loads((ROOT / "simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.json").read_text()),
        rows,
    )


def test_annular_inertia_rejects_invalid_geometry():
    try:
        mod.section_inertia(8.0, 8.0)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid annular section accepted")


def test_cantilever_stress_scales_linearly_with_load():
    a = mod.beam_screen(500.0, 6.491, 10.0, 12.0, 8.0885)
    b = mod.beam_screen(1000.0, 6.491, 10.0, 12.0, 8.0885)
    assert abs(b["maximum_nominal_bending_stress_mpa"] / a["maximum_nominal_bending_stress_mpa"] - 2.0) < 1e-9
    assert abs(b["tip_deflection_mm"] / a["tip_deflection_mm"] - 2.0) < 1e-9


def test_report_joins_matching_scene_and_all_phase_load_rows():
    load_path, pin_load, pin_rows = reports()
    report, details = mod.build_report(load_path, pin_load, pin_rows)
    assert report["source_scene_sha256"] == pin_load["source_revisions"]["source_scene_sha256"]
    assert len(details) == len(pin_rows)
    assert report["geometry"]["standoff_count"] == 144
    assert set(report["dynamic_factor_sensitivity"]) == {"1.0", "1.5", "2.0"}


def test_phase_load_sensitivity_is_monotonic():
    load_path, pin_load, pin_rows = reports()
    report, _ = mod.build_report(load_path, pin_load, pin_rows)
    s = report["dynamic_factor_sensitivity"]
    assert s["1.0"]["maximum_nominal_bending_stress_mpa"] < s["1.5"]["maximum_nominal_bending_stress_mpa"] < s["2.0"]["maximum_nominal_bending_stress_mpa"]
    assert s["1.0"]["maximum_cartridge_reaction_n"] < s["2.0"]["maximum_cartridge_reaction_n"]


def test_release_flags_remain_closed():
    load_path, pin_load, pin_rows = reports()
    report, _ = mod.build_report(load_path, pin_load, pin_rows)
    assert report["authorizations"]["carrier_load_path_validated"] is False
    assert report["authorizations"]["structural_release"] is False
    assert report["authorizations"]["manufacturing_release"] is False
