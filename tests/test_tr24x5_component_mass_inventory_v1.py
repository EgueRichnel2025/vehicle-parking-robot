"""Tests for the traceable partial mass inventory of the TR24x5 test portal."""
from __future__ import annotations
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/build_tr24x5_component_mass_inventory_v1.py"
SPEC = importlib.util.spec_from_file_location("tr24x5_component_mass_inventory", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def report():
    return MODULE.build_report()


def row(r, item_id):
    return next(x for x in r["inventory_rows"] if x["item_id"] == item_id)


def test_carriage_17_1kg_is_explicitly_broken_down_and_not_whole_machine_mass():
    r = report()
    assert row(r, "CARRIAGE_BODY")["total_mass_min_kg"] == 15.0
    assert row(r, "CARRIAGE_BODY")["subsystem"] == "Mécanisme de levage testé"
    assert row(r, "BENCH_ECCENTRIC_CARRIAGE_GUIDES")["total_mass_min_kg"] is None
    assert row(r, "CARRIAGE_ROLLERS")["total_mass_min_kg"] == 1.2
    assert row(r, "CARRIAGE_FOLLOWERS")["total_mass_min_kg"] == 0.9
    assert sum(row(r, key)["total_mass_min_kg"] for key in ("CARRIAGE_BODY", "CARRIAGE_ROLLERS", "CARRIAGE_FOLLOWERS")) == 17.1


def test_frame_and_rotating_shafts_match_previously_recorded_mass_screens():
    r = report()
    assert row(r, "FRAME_MEMBERS")["total_mass_min_kg"] == 42.548255999999995
    assert row(r, "FRAME_MEMBERS")["total_mass_max_kg"] == 90.455236
    assert abs(row(r, "SCREW_PAIR")["total_mass_min_kg"] - 3.9423877625824852) < 1e-9
    import math
    expected_cross = 7850.0 * math.pi * (0.018 ** 2) / 4.0 * 0.5165
    assert abs(row(r, "CROSS_SHAFT")["total_mass_min_kg"] - expected_cross) < 1e-9


def test_motor_and_reducer_options_are_separate_and_never_summed():
    r = report()
    motor_rows = [x for x in r["inventory_rows"] if x["item_id"] in {"MOTOR_M400", "MOTOR_M750"}]
    reducer_rows = [x for x in r["inventory_rows"] if x["item_id"].startswith("REDUCER_")]
    assert len(motor_rows) == 2
    assert sorted(x["unit_mass_min_kg"] for x in motor_rows) == [2.0, 3.4]
    assert len(reducer_rows) == 4
    assert sorted(x["unit_mass_min_kg"] for x in reducer_rows) == [0.4, 0.9, 2.2, 6.4]
    assert all(not x["included_in_partial_subtotal"] for x in motor_rows + reducer_rows)


def test_known_bearings_and_instrumentation_have_quantities_but_no_invented_masses():
    r = report()
    assert sum(row(r, key)["quantity"] for key in ("BEARINGS_7204", "BEARINGS_NU204", "BEARINGS_6204")) == 12
    assert r["completeness"]["instrumentation_channel_count"] == 13
    for key in ("BEARINGS_7204", "BEARINGS_NU204", "BEARINGS_6204", "INSTRUMENTATION"):
        assert row(r, key)["total_mass_min_kg"] is None


def test_motor_input_shaft_is_excluded_until_overlap_is_resolved():
    r = report()
    shaft = row(r, "MOTOR_INPUT_SHAFT")
    assert shaft["total_mass_min_kg"] > 0.0
    assert shaft["included_in_partial_subtotal"] is False
    assert "overlap" in shaft["evidence_status"].lower()


def test_partial_subtotal_is_not_declared_as_complete_rig_mass():
    r = report()
    expected = (row(r, "FRAME_MEMBERS")["total_mass_min_kg"] + 17.1 + row(r, "SCREW_PAIR")["total_mass_min_kg"] + row(r, "CROSS_SHAFT")["total_mass_min_kg"])
    assert abs(r["partial_subtotal"]["minimum_kg"] - expected) < 1e-9
    expected_max = row(r, "FRAME_MEMBERS")["total_mass_max_kg"] + 17.1 + row(r, "SCREW_PAIR")["total_mass_max_kg"] + row(r, "CROSS_SHAFT")["total_mass_max_kg"]
    assert abs(r["partial_subtotal"]["maximum_kg"] - expected_max) < 1e-9
    assert r["decision"]["complete_assembly_mass_available"] is False
    assert r["decision"]["mass_properties_or_centres_of_gravity_released"] is False
    assert r["decision"]["fabrication_or_loading_authorized"] is False


def test_inventory_keeps_unknown_components_visible():
    r = report()
    ids = {x["item_id"] for x in r["inventory_rows"]}
    assert {"BEVEL_GEARS_AND_COUPLINGS", "ACTUATOR_STACK", "BEARING_HOUSINGS", "FOOT_JOINTS_AND_ANCHORS", "LOAD_FIXTURE", "DRIVE_ELECTRONICS"} <= ids
    assert r["completeness"]["lines_without_mass"] == 13
    assert "BENCH_ECCENTRIC_CARRIAGE_GUIDES" in ids
