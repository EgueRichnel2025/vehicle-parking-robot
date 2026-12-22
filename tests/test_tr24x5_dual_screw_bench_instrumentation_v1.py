import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_dual_screw_bench_instrumentation_v1.py"
OUTPUT = ROOT / "simulation/results/tr24x5_dual_screw_bench_instrumentation_v1/tr24x5_dual_screw_bench_instrumentation_v1.json"
CSV = ROOT / "simulation/results/tr24x5_dual_screw_bench_instrumentation_v1/bench_sensor_range_envelope_v1.csv"
SCHEDULE_CSV = ROOT / "simulation/results/tr24x5_dual_screw_bench_instrumentation_v1/bench_instrumentation_schedule_v1.csv"


def _module():
    spec = importlib.util.spec_from_file_location("tr24x5_bench_instrumentation_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _data():
    return json.loads(OUTPUT.read_text(encoding="utf-8"))


def test_full_static_envelope_has_5474_points_and_expected_load_bounds():
    data = _data()
    envelope = data["model_envelope"]
    assert envelope["evaluated_points"] == 5474
    assert envelope["payload_cases_kg"] == [420.0, 720.0]
    assert envelope["support_span_mm"] == 280.0
    assert envelope["tire_half_width_mm"] == 97.5
    assert math.isclose(envelope["minimum_single_support_reaction_N"], 709.263, abs_tol=1e-3)
    assert math.isclose(envelope["maximum_left_support_reaction_N"], 6074.982642857143, abs_tol=1e-9)
    assert math.isclose(envelope["maximum_right_support_reaction_N"], 6074.982642857143, abs_tol=1e-9)
    assert math.isclose(envelope["maximum_total_support_reaction_N"], 7230.951, abs_tol=1e-6)


def test_screw_torque_envelope_matches_full_model_grid():
    data = _data()
    envelope = data["model_envelope"]
    assert math.isclose(envelope["minimum_single_screw_torque_Nm"], 0.16705703484007361, abs_tol=1e-12)
    assert math.isclose(envelope["maximum_single_screw_torque_Nm"], 2.1918899426331686, abs_tol=1e-12)
    assert envelope["maximum_single_screw_torque_side"] == "left"
    assert math.isclose(envelope["maximum_total_pair_screw_torque_Nm"], 2.6089702151180236, abs_tol=1e-12)


def test_eccentric_loading_frame_reference_moment_is_preserved():
    data = _data()
    envelope = data["model_envelope"]
    assert math.isclose(envelope["maximum_external_payload_force_N"], 7063.2, abs_tol=1e-9)
    assert math.isclose(envelope["maximum_payload_eccentricity_moment_Nm"], 688.662, abs_tol=1e-9)
    assert envelope["maximum_payload_moment_case"]["payload_mass_kg"] == 720.0
    assert abs(envelope["maximum_payload_moment_case"]["eccentricity_mm"]) == 97.5


def test_candidate_load_cells_cover_each_support_and_actuator_reference():
    data = _data()
    schedule = {row["id"]: row for row in data["candidate_sensor_schedule"]}
    assert schedule["LC-L"]["range"] == "0 to 10 kN"
    assert schedule["LC-R"]["range"] == "0 to 10 kN"
    assert schedule["LC-ACT"]["range"] == "0 to 10 kN"
    assert schedule["LC-L"]["full_scale_utilization_percent"] < 70
    assert schedule["LC-ACT"]["full_scale_utilization_percent"] < 75
    assert "spherical" in schedule["LC-L"]["mounting"]


def test_bidirectional_torque_transducers_cover_static_envelope():
    data = _data()
    schedule = {row["id"]: row for row in data["candidate_sensor_schedule"]}
    for key in ("TC-L", "TC-R"):
        assert schedule[key]["range"] == "−5 to +5 N·m"
        assert schedule[key]["full_scale_utilization_percent"] < 50
        assert "0.001 N·m" in schedule[key]["metrology_target"]
        assert "after the lateral reduction" in schedule[key]["mounting"]


def test_encoders_position_and_temperature_channels_are_present():
    data = _data()
    schedule = {row["id"]: row for row in data["candidate_sensor_schedule"]}
    assert schedule["ENC-L/R"]["candidate_full_scale_rpm"] == 1000.0
    assert schedule["ENC-L/R"]["full_scale_utilization_percent"] < 65
    assert schedule["POS-E"]["range"] == "at least −120 to +120 mm"
    assert schedule["POS-Z"]["range"].startswith("0 to 50 mm")
    assert schedule["TEMP"]["channels"] == 4


def test_daq_has_six_synchronous_analog_channels_and_encoder_counters():
    data = _data()
    daq = data["acquisition_requirements"]
    assert daq["simultaneous_analog_channels_minimum"] == 6
    assert daq["sampling_rate_per_analog_channel_Hz"] == 1000.0
    assert daq["encoder_counter_channels"] == 2
    assert daq["digital_linear_position_channels_minimum"] == 1
    assert daq["encoder_counter_capture_minimum_Hz"] == 100000
    assert daq["temperature_channels_minimum"] == 4
    assert "simultaneously" in daq["time_alignment"]


def test_sensor_schedule_and_envelope_csv_have_complete_records():
    data = _data()
    assert len(data["candidate_sensor_schedule"]) == 9
    assert SCHEDULE_CSV.is_file()
    assert CSV.is_file() and CSV.stat().st_size > 100_000
    with CSV.open(encoding="utf-8", newline="") as handle:
        import csv
        rows = list(csv.DictReader(handle))
    assert len(rows) == 5474
    assert {float(row["payload_mass_kg"]) for row in rows} == {420.0, 720.0}
    assert min(float(row["eccentricity_mm"]) for row in rows) == -97.5
    assert max(float(row["eccentricity_mm"]) for row in rows) == 97.5


def test_inputs_are_fingerprinted_and_no_test_or_lift_release_is_authorized():
    data = _data()
    module = _module()
    assert data["status"].endswith("NO_TEST_FRAME_OR_LIFT_RELEASE")
    for entry in data["inputs"].values():
        path = ROOT / entry["path"]
        assert path.is_file()
        assert module.sha256(path) == entry["sha256"]
    limitations = " ".join(data["limitations"]).lower()
    assert "do not specify the structural capacity" in limitations
    assert "no manufacturer or model is selected" in limitations


def test_concept_keeps_independent_safety_layers_and_excludes_vehicle():
    data = _data()
    concept = data["test_rig_concept"]
    assert "portal" in concept["layout"]
    assert "independent review" in " ".join(concept["safety_layers"])
    assert any("no vehicle" in item for item in concept["safety_layers"])
    assert any("mechanical travel stops" in item for item in concept["safety_layers"])
