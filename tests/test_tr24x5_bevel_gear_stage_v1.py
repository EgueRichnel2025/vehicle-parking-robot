import importlib.util
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"simulation/experiments/mechanical-design/screen_tr24x5_bevel_gear_stage_v1.py"
spec=importlib.util.spec_from_file_location("bevel_screen",SCRIPT)
mod=importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)
def test_equal_pair_is_one_to_one_and_45_degree_cones():
    r=mod.bevel_pair(2.5,20,3.423)
    assert r["ratio"]==1.0 and r["pitch_cone_angle_each_deg"]==45.0
    assert r["pitch_diameter_pinion_mm"]==r["pitch_diameter_gear_mm"]==50.0
def test_face_width_respects_cone_distance_limit():
    r=mod.bevel_pair(2.5,20,3.423)
    assert r["face_width_mm"]<=r["cone_distance_mm"]/3
def test_forces_and_lewis_stress_scale_with_torque():
    a=mod.bevel_pair(2.5,20,3.423);b=mod.bevel_pair(2.5,20,6.846)
    for k in ("tangential_tooth_force_N","radial_force_N","axial_force_N","lewis_nominal_root_bending_stress_MPa"):
        assert b[k]==pytest.approx(2*a[k])
def test_invalid_geometry_rejected():
    with pytest.raises(ValueError): mod.bevel_pair(0,20,3)
    with pytest.raises(ValueError): mod.bevel_pair(2.5,20,3,100)
def test_report_declares_screening_limitations():
    d=mod.build()
    assert "NOT_ISO_AGMA_RATING" in d["status"]
    assert any("bearing" in x.lower() for x in d["limitations"])
    assert len(d["candidate_sweep"])==len(mod.CANDIDATES)
