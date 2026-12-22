import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_dual_support_module_v1"
OUT = ROOT / "cad/assemblies/vehicle-robot" / CASE
META = OUT / f"{CASE}.json"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
MP4 = OUT / f"{CASE}.mp4"
STATES = OUT / "states"
BUILDER = ROOT / "cad/robot/builders/build_tr24x5_dual_support_module_v1.py"
BASE_BUILDER = ROOT / "cad/robot/builders/build_tr24x5_lift_safety_integration_v1.py"
REPORT = ROOT / "docs/mechanical/tr24x5_dual_support_module_v1.md"

def data():
    return json.loads(META.read_text(encoding="utf-8"))

def test_builder_and_exports_exist():
    assert BUILDER.is_file()
    assert BASE_BUILDER.is_file()
    assert BLEND.is_file() and BLEND.stat().st_size > 150_000
    assert GLB.is_file() and GLB.stat().st_size > 1_000_000
    assert MP4.is_file() and MP4.stat().st_size > 50_000
    d = data()
    assert d["status"] == "PAIRED_KINEMATIC_PACKAGING_STUDY_NOT_A_MANUFACTURING_OR_SAFETY_VALIDATION"
    assert d["mesh_object_count"] >= 120

def test_two_support_cassettes_and_synchronisation_architecture():
    a = data()["architecture"]
    assert a["support_arms_per_tyre"] == 2
    assert a["independent_lift_cassettes"] == 2
    assert a["rollers_per_arm"] == 3
    assert a["total_segmented_tread_rollers"] == 6
    assert a["safety_rack_pawl_sets"] == 2
    assert a["shared_synchronising_shaft_axis"] == "X"
    assert a["right_angle_gearbox_envelopes"] == 2
    assert a["single_reference_tyre"] is True

def test_wheel_contact_geometry_and_mirror_symmetry():
    d = data()["wheel_interface"]
    assert d["geometry_check"] == "PASS"
    assert abs(d["ideal_radial_clearance_mm"]) < 1e-8
    assert d["tyre_centre_x_mm"] == -220.0
    assert abs(d["primary_roller_centre_x_mm"] + d["paired_roller_centre_x_mm"] - 2*d["tyre_centre_x_mm"]) < 1e-8
    assert abs(d["roller_diameter_mm"] - 30.0) < 1e-8
    assert abs(d["tyre_width_mm"] - 195.0) < 1e-8

def test_wedge_screw_kinematics_are_preserved():
    k = data()["lift_kinematics"]
    assert k["wedge_angle_deg"] == 8.0
    assert k["vertical_lift_mm"] == 40.0
    assert abs(k["horizontal_travel_mm"] - 284.61478889536835) < 1e-8
    assert k["TR24x5_lead_mm"] == 5.0
    assert abs(k["ideal_screw_turns"] - 56.92295777907367) < 1e-8

def test_animation_and_named_phase_stills():
    d = data()["animation"]
    assert d["frames"] == 120
    assert d["fps"] == 24
    assert d["duration_s"] == 5.0
    assert d["both_cassettes_follow_same_prescribed_vertical_motion"] is True
    names = ["retracted", "full_lift", "pawl_capture", "absorber_bottomed", "static_hold"]
    for name in names:
        p = STATES / f"{name}.png"
        assert p.is_file() and p.stat().st_size > 200_000
    assert not list(STATES.glob("frame_*.png"))

def test_mp4_profile():
    result = subprocess.run([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height,nb_frames",
        "-show_entries", "format=duration", "-of", "json", str(MP4)
    ], check=True, capture_output=True, text=True)
    p = json.loads(result.stdout)
    s = p["streams"][0]
    assert s["codec_name"] == "h264"
    assert (s["width"], s["height"]) == (896, 504)
    assert int(s["nb_frames"]) == 120
    assert abs(float(p["format"]["duration"]) - 5.0) < 0.01

def test_limits_are_explicit():
    d = data()
    limits = " ".join(d["limitations"]).lower()
    assert "not modelled" in limits
    assert "not validated" in limits
    assert "no lifting of a real vehicle" in limits
    assert d["drive_sync"]["gear_ratio"] is None
    assert d["drive_sync"]["status"].startswith("schematic layout only")

def test_report_documents_correction_and_safety_scope():
    text = REPORT.read_text(encoding="utf-8").lower()
    assert "erreur de repère" in text
    assert "jeu géométrique idéal" in text
    assert "n'est ni une conception de fabrication" in text
    assert "aucun levage réel" in text
