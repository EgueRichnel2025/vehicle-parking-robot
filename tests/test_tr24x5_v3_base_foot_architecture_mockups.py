import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOCKUP_DIR = ROOT / "cad/assemblies/test-benches/tr24x5_v3_base_foot_architecture_mockups_v1"
MANIFEST_PATH = MOCKUP_DIR / "tr24x5_v3_base_foot_architecture_mockups_v1.json"
CAD_MANIFEST_PATH = ROOT / "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json"
ARCHITECTURE_STUDY_PATH = ROOT / "simulation/results/tr24x5_v3_base_foot_connection_architecture_study_v1/tr24x5_v3_base_foot_connection_architecture_study_v1.json"


def manifest():
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def test_manifest_declares_schematic_unselected_non_fabrication_status():
    data = manifest()
    assert data["case"] == "tr24x5_v3_base_foot_architecture_mockups_v1"
    assert data["status"] == "SCHEMATIC_MOCKUP_ZERO_THICKNESS_CONNECTOR_MARKERS_NOT_FOR_FABRICATION"
    assert data["selection"] == "ALL_OPTIONS_REMAIN_UNSELECTED"
    assert data["connector_representation"] == "ZERO_THICKNESS_SURFACES_AND_GRAPHICAL_EDGES_ONLY"
    assert data["display_explode_offset_z_mm"] == -35.0
    assert "not a physical gap" in data["display_offset_note"].lower()
    assert data["decision"] == "USE_ONLY_FOR_VISUAL_COMPARISON_AND_REVIEW_NOT_FOR_DIMENSIONING_OR_FABRICATION"


def test_three_architectures_have_distinct_native_blender_gltf_and_render_assets():
    data = manifest()
    expected = {
        "A": "CONTINUOUS_UNDERFRAME_SHOE",
        "B": "THREE_LOCAL_SEATS_AND_NODE_CASSETTE",
        "C": "DEMOUNTABLE_CLAMPING_SHOE",
    }
    architectures = data["architectures"]
    assert {x["code"]: x["id"] for x in architectures} == expected
    assert len(architectures) == 3
    for item in architectures:
        assert item["selection"] == "NOT_SELECTED"
        assert item["status"] == "SCHEMATIC_ZERO_THICKNESS_NOT_FOR_FABRICATION"
        assert item["physical_connector_parts"] == 0
        assert item["dimensioned_for_fabrication"] is False
        assert item["zero_thickness_topology_marker_count"] > 0
        for key in ("blend", "glb", "render"):
            asset = ROOT / item["files"][key]
            assert asset.is_file(), f"Missing {key} asset for {item['id']}"
            assert asset.stat().st_size > 1000, f"Empty {key} asset for {item['id']}"
        assert item["files"]["blend"].endswith(".blend")
        assert item["files"]["glb"].endswith(".glb")
        assert item["files"]["render"].endswith(".png")


def test_all_mockups_use_existing_v3_cad_and_architecture_study_sources():
    data = manifest()
    expected = {
        "cad/assemblies/test-benches/tr24x5_dual_screw_bench_portal_concept_v3/tr24x5_dual_screw_bench_portal_concept_v3.json",
        "simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json",
        "simulation/results/tr24x5_v3_base_foot_connection_architecture_study_v1/tr24x5_v3_base_foot_connection_architecture_study_v1.json",
    }
    assert set(data["source_files"]) == expected
    study = json.loads(ARCHITECTURE_STUDY_PATH.read_text(encoding="utf-8"))
    assert [x["id"] for x in data["architectures"]] == [x["id"] for x in study["alternatives"]]
    assert all(x["selection"] == "NOT_SELECTED" for x in study["alternatives"])


def test_mockups_exclude_unresolved_fabrication_and_foundation_details():
    excluded = " ".join(manifest()["not_included"]).lower()
    for term in ("thickness", "weld", "bolts", "holes", "anchor", "concrete", "fea", "fabrication"):
        assert term in excluded
    assert "no section is inferred" in manifest()["reference_geometry"].lower()


def test_source_portal_cad_manifest_was_not_modified_by_mockup_generation():
    data = manifest()
    assert CAD_MANIFEST_PATH.is_file()
    cad = json.loads(CAD_MANIFEST_PATH.read_text(encoding="utf-8"))
    geometry = cad["geometry"]
    assert len(geometry["base_frame_proxy_members"]) == 7
    assert len(geometry["base_foot_envelope_proxies"]) == 2
    assert "visually cropped" in data["reference_geometry"].lower()
    assert "source member geometry is not changed" in data["reference_geometry"].lower()
