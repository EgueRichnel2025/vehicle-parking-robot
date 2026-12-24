import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RESULT=ROOT/"simulation/results/tr24x5_v3_mounting_foot_geometry_audit_v2/tr24x5_v3_mounting_foot_geometry_audit_v2.json"
def data():
    return json.loads(RESULT.read_text())

def test_glb_export_axis_mapping_is_verified_against_plate_metadata():
    d=data()
    c=d["plate_crosscheck"]
    assert c["passed"] is True
    assert c["maximum_absolute_coordinate_error_mm"] <= 0.01
    assert c["transformed_module_aabb_mm"] == c["module_metadata_expected_aabb_mm"]
    assert d["coordinate_frames"]["glb_export_to_module_rotation_matrix"] == [[1.0,0.0,0.0],[0.0,0.0,-1.0],[0.0,1.0,0.0]]

def test_nine_bearing_feet_have_correct_module_dimensions_and_plate_seating():
    d=data()
    assert d["foot_count"] == 9
    for item in d["feet"].values():
        bounds=item["module_aabb_mm"]
        assert item["module_aabb_dimensions_mm"][2] == 14.0
        assert abs(bounds[0][2] - (-32.0)) < 0.01
        assert abs(item["module_centre_mm"][2] - (-25.0)) < 0.01

def test_fastener_visual_centres_and_edge_margins_are_only_graphic_checks():
    d=data()
    assert d["separate_fastener_visual_object_count"] == 18
    for item in d["feet"].values():
        assert item["visual_fastener_count"] == 2
        assert len(item["visual_edge_margin_checks"]) == 2
        for check in item["visual_edge_margin_checks"]:
            assert len(check["visual_envelope_margin_to_module_xy_foot_edges_mm"]) == 2
            assert all(v >= 0 for v in check["visual_envelope_margin_to_module_xy_foot_edges_mm"])
    assert any("not a drilled-hole edge distance" in x for x in d["not_inferred"])

def test_hydraulic_absorber_mounting_foot_is_not_misclassified():
    d=data()
    assert d["unlisted_mounting_foot_nodes_in_glb"] == ["Hydraulic absorber | fixed mounting foot"]
