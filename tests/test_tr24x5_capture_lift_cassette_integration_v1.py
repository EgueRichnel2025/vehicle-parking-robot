import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_capture_lift_cassette_v1"
OUT = ROOT / "cad/assemblies/vehicle-robot" / CASE
META = OUT / f"{CASE}.json"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
MP4 = OUT / f"{CASE}.mp4"
STATES = OUT / "states"
BUILDER = ROOT / "cad/robot/builders/build_tr24x5_lift_safety_integration_v1.py"
REPORT = ROOT / "docs/mechanical/tr24x5_capture_lift_cassette_integration_v1.md"

def data():
    return json.loads(META.read_text(encoding="utf-8"))

def test_blender_scene_and_exchange_exports_exist():
    assert BUILDER.is_file()
    assert BLEND.is_file() and BLEND.stat().st_size > 100_000
    assert GLB.is_file() and GLB.stat().st_size > 500_000
    assert MP4.is_file() and MP4.stat().st_size > 50_000
    d = data()
    assert d["status"] == "KINEMATIC_ASSEMBLY_CONCEPT_NOT_A_MANUFACTURING_OR_STRENGTH_DESIGN"
    assert d["glb_status"] == "exported"
    assert len(d["objects"]) >= 60

def test_five_phase_stills_are_rendered_and_nonempty():
    names = ["retracted","full_lift","pawl_capture","absorber_bottomed","static_hold"]
    for name in names:
        p = STATES / f"{name}.png"
        assert p.is_file() and p.stat().st_size > 200_000
    assert len(list(STATES.glob("frame_*.png"))) == 0

def test_mp4_is_a_five_second_h264_animation():
    result = subprocess.run([
        "ffprobe","-v","error","-select_streams","v:0",
        "-show_entries","stream=codec_name,width,height,nb_frames",
        "-show_entries","format=duration",
        "-of","json",str(MP4)
    ],check=True,capture_output=True,text=True)
    probe=json.loads(result.stdout)
    stream=probe["streams"][0]
    assert stream["codec_name"] == "h264"
    assert (stream["width"],stream["height"]) == (896,504)
    assert int(stream["nb_frames"]) == 120
    assert abs(float(probe["format"]["duration"])-5.0) < 0.01

def test_wedge_lift_and_screw_rotation_match_calculation():
    d = data()["existing_lift_inputs"]
    assert d["wedge_angle_deg"] == 8.0
    assert d["vertical_lift_mm"] == 40.0
    assert abs(d["wedge_horizontal_travel_mm"]-284.61478889536835) < 1e-8
    assert abs(d["screw_turns_ideal"]-56.92295777907367) < 1e-8
    assert d["screw_lead_mm"] == 5.0

def test_animation_separates_capture_absorption_and_static_hold():
    phases=data()["phases"]
    assert [p["name"] for p in phases] == [
        "retracted","full_lift","pawl_capture","absorber_bottomed","static_hold"
    ]
    assert phases[1]["carriage_lift_mm"] == 40.0
    assert phases[2]["carriage_lift_mm"] == 31.75
    assert phases[2]["absorber_compression_mm"] == 0.0
    assert phases[3]["absorber_compression_mm"] == 20.0
    assert phases[3]["catch_carrier_lift_mm"] == phases[4]["catch_carrier_lift_mm"]
    assert phases[3]["carriage_lift_mm"] == phases[4]["carriage_lift_mm"]

def test_single_arm_and_fault_scenario_limits_are_explicit():
    d=data()
    limitations=" ".join(d["limitations"]).lower()
    assert "one support-arm lift cassette" in limitations
    assert "simple electrical power loss" in limitations or "power loss alone" in limitations or "power interruption" in limitations
    assert "no real vehicle" in limitations or "no lifting of a real vehicle" in limitations
    assert d["safety_catch_inputs"]["rack_pitch_mm"] == 8.0
    assert d["safety_catch_inputs"]["flank_clearance_mm"] == 0.25
    assert d["safety_catch_inputs"]["absorber_stroke_mm"] == 20.0

def test_report_states_kinematic_and_safety_scope():
    text=REPORT.read_text(encoding="utf-8").lower()
    assert "cinématique prescrite" in text
    assert "non-rétro-entraînement" in text
    assert "aucun levage de véhicule" in text
