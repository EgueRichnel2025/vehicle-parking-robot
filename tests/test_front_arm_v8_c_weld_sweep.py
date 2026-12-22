import importlib.util
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "simulation/experiments/mechanical-design"
sys.path.insert(0, str(SCRIPT_DIR))
SCRIPT = SCRIPT_DIR / "front_arm_v8_c_weld_sweep_v1.py"


def module():
    spec = importlib.util.spec_from_file_location("v8_c_weld_sweep", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def test_left_and_right_sweeps_are_closed_oriented_manifold_meshes():
    mod = module()
    for side in ("LEFT", "RIGHT"):
        bead = mod.build_swept_bead(side=side)
        topology = bead["topology"]
        assert topology["boundary_edge_count"] == 0
        assert topology["non_manifold_or_inconsistently_oriented_edge_count"] == 0
        assert topology["connected_component_count"] == 1
        assert topology["euler_characteristic"] == 2
        assert topology["all_edges_incident_to_two_faces"]
        assert topology["consistent_face_winding"]
        assert bead["signed_volume_mm3"] > 0
        assert bead["minimum_triangle_area_mm2"] > 0


def test_five_junction_radius_scenarios_have_valid_topology_and_positive_volume():
    mod = module()
    for radius in (1, 2, 3, 4, 5):
        for side in ("LEFT", "RIGHT"):
            bead = mod.build_swept_bead(side=side, junction_radius_mm=radius)
            assert bead["topology"]["all_edges_incident_to_two_faces"]
            assert bead["topology"]["connected_component_count"] == 1
            assert bead["signed_volume_mm3"] > 0


def test_left_and_right_sweeps_are_mirrored_in_lateral_coordinate():
    mod = module()
    left = mod.build_swept_bead(side="LEFT", junction_radius_mm=2)
    right = mod.build_swept_bead(side="RIGHT", junction_radius_mm=2)
    left_points = sorted((round(x, 8), round(-y, 8), round(z, 8)) for x, y, z in left["vertices_mm"])
    right_points = sorted((round(x, 8), round(y, 8), round(z, 8)) for x, y, z in right["vertices_mm"])
    assert left_points == right_points
    assert math.isclose(left["signed_volume_mm3"], right["signed_volume_mm3"], rel_tol=1e-12)


def test_sweep_respects_maximum_centerline_station_spacing():
    bead = module().build_swept_bead(side="RIGHT", max_station_spacing_mm=0.4)
    assert bead["path_station_count"] > 100
    assert bead["parameters"]["max_station_spacing_mm"] == 0.4


def test_invalid_side_dimensions_and_runout_are_rejected():
    build = module().build_swept_bead
    for kwargs in ({"side": "CENTER"}, {"side": "LEFT", "weld_leg_mm": 0},
                   {"side": "RIGHT", "runout_mm": 30}, {"side": "LEFT", "max_station_spacing_mm": 0}):
        try:
            build(**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid sweep input accepted: {kwargs}")


def test_sweep_is_not_authorized_as_weld_design_or_fea_input():
    bead = module().build_swept_bead(side="LEFT")
    assert all(value is False for value in bead["scope"].values())
