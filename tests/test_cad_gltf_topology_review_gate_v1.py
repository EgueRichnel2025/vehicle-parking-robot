# SPDX-License-Identifier: Apache-2.0
import pytest

from simulation.experiments.scenes.cad_gltf_topology_review_gate_v1 import (
    classify_topology_review,
)


def _surface(**overrides):
    record = {
        "source_primitive_modes": [4],
        "surface_topology_screen_performed": True,
        "topology_classification": "CLOSED_CONNECTED_MANIFOLD_TOPOLOGY_SCREEN",
        "closed_two_manifold_topology_screen": True,
        "consistently_oriented_screen": True,
        "connected_component_count": 1,
        "welded_mesh_metrics": {
            "triangle_count": 12,
            "boundary_edge_count": 0,
            "non_manifold_edge_count": 0,
            "zero_area_triangle_count_exact": 0,
            "same_direction_two_face_edge_count": 0,
            "duplicate_triangle_count": 0,
        },
    }
    record.update(overrides)
    return record


def test_closed_consistent_single_component_surface_advances_only_to_semantic_review():
    result = classify_topology_review(_surface())
    assert result["review_disposition"] == "ADVANCE_TO_SEMANTIC_REVIEW_ONLY"
    assert result["topology_gate_pass"]
    assert result["next_review_stage"] == "SOURCE_AND_SEMANTIC_AUTHORITY_REVIEW_REQUIRED"
    assert result["collision_qualified"] is False
    assert result["mujoco_collision_enabled"] is False


@pytest.mark.parametrize(
    ("override", "expected_blocker"),
    [
        ({"closed_two_manifold_topology_screen": False}, "NOT_CLOSED_TWO_MANIFOLD"),
        ({"consistently_oriented_screen": False}, "INCONSISTENT_FACE_WINDING"),
        ({"connected_component_count": 2}, "CONNECTED_COMPONENT_COUNT_2"),
        ({"topology_classification": "OPEN_BOUNDARY_EDGES_PRESENT"}, "CLASSIFICATION_"),
    ],
)
def test_failed_topology_flags_hold_surface_for_review(override, expected_blocker):
    result = classify_topology_review(_surface(**override))
    assert result["review_disposition"] == "HOLD_FOR_TOPOLOGY_REVIEW"
    assert not result["topology_gate_pass"]
    assert any(item.startswith(expected_blocker) for item in result["topology_gate_blockers"])


@pytest.mark.parametrize(
    ("metric", "value", "expected_blocker"),
    [
        ("boundary_edge_count", 4, "BOUNDARY_EDGES_PRESENT_4"),
        ("non_manifold_edge_count", 1, "NON_MANIFOLD_EDGES_PRESENT_1"),
        ("zero_area_triangle_count_exact", 1, "ZERO_AREA_TRIANGLES_PRESENT_1"),
        ("same_direction_two_face_edge_count", 3, "WINDING_CONFLICTS_PRESENT_3"),
        ("duplicate_triangle_count", 2, "DUPLICATE_TRIANGLES_PRESENT_2"),
        ("triangle_count", 0, "NO_TRIANGLES"),
    ],
)
def test_nonzero_or_missing_surface_quality_metrics_hold_surface(metric, value, expected_blocker):
    record = _surface()
    record["welded_mesh_metrics"][metric] = value
    result = classify_topology_review(record)
    assert result["review_disposition"] == "HOLD_FOR_TOPOLOGY_REVIEW"
    assert expected_blocker in result["topology_gate_blockers"]


def test_non_triangle_line_primitive_remains_catalog_only():
    result = classify_topology_review({
        "source_primitive_modes": [1],
        "surface_topology_screen_performed": False,
        "topology_classification": "CATALOG_ONLY_NON_TRIANGLE_OR_MIXED_PRIMITIVE",
        "closed_two_manifold_topology_screen": False,
        "consistently_oriented_screen": False,
        "connected_component_count": 0,
        "welded_mesh_metrics": {},
    })
    assert result["review_disposition"] == "CATALOG_ONLY_NON_SURFACE"
    assert result["next_review_stage"] == "SOURCE_ROLE_REVIEW_ONLY"
    assert result["collision_qualified"] is False
    assert result["mujoco_collision_enabled"] is False


def test_mixed_primitive_record_fails_closed_if_surface_screen_claimed():
    with pytest.raises(ValueError, match="cannot have a surface topology screen"):
        classify_topology_review(_surface(source_primitive_modes=[4, 1]))


def test_incomplete_topology_metrics_fail_closed():
    record = _surface()
    record["welded_mesh_metrics"] = {"triangle_count": 10}
    with pytest.raises(ValueError, match="Topology metrics are incomplete"):
        classify_topology_review(record)


def test_missing_required_topology_fields_fail_closed():
    with pytest.raises(ValueError, match="missing required fields"):
        classify_topology_review({"source_primitive_modes": [4]})


def test_repository_topology_report_builds_complete_semantic_review_queue(tmp_path):
    import csv
    import json
    from pathlib import Path

    from simulation.experiments.scenes.audit_cad_gltf_topology_review_gate_v1 import (
        build_topology_review_gate,
    )

    root = Path(__file__).resolve().parents[1]
    source_report = (
        root
        / "simulation/results/cad_gltf_surface_topology_screen_v1/"
        / "cad_gltf_surface_topology_screen_v1.json"
    )
    result = build_topology_review_gate(source_report, tmp_path)
    assert result["source_asset_count"] == 24
    assert result["source_actor_count"] == 2354
    assert result["semantic_review_queue_count"] == 2270
    assert result["topology_hold_count"] == 81
    assert result["catalog_only_count"] == 3
    assert result["all_actor_identities_unique"]
    assert result["all_actors_accounted_for"]
    assert result["all_source_hashes_unchanged"]
    assert result["collision_qualified_actor_count"] == 0
    assert result["mujoco_collision_enabled_actor_count"] == 0

    matrix_path = Path(result["review_matrix_csv_path"])
    queue_path = Path(result["semantic_review_queue_csv_path"])
    summary_path = Path(result["summary_json_path"])
    assert matrix_path.is_file() and queue_path.is_file() and summary_path.is_file()
    with matrix_path.open(newline="", encoding="utf-8") as handle:
        matrix_rows = list(csv.DictReader(handle))
    with queue_path.open(newline="", encoding="utf-8") as handle:
        queue_rows = list(csv.DictReader(handle))
    assert len(matrix_rows) == 2354
    assert len(queue_rows) == 2270
    assert all(row["collision_qualified"] == "False" for row in matrix_rows)
    assert all(row["mujoco_collision_enabled"] == "False" for row in matrix_rows)
    assert all(
        row["review_disposition"] == "ADVANCE_TO_SEMANTIC_REVIEW_ONLY"
        for row in queue_rows
    )
    assert len({
        (row["source"], row["actor_id"]) for row in matrix_rows
    }) == 2354
    saved = json.loads(summary_path.read_text(encoding="utf-8"))
    assert saved["disposition_counts"] == {
        "ADVANCE_TO_SEMANTIC_REVIEW_ONLY": 2270,
        "HOLD_FOR_TOPOLOGY_REVIEW": 81,
        "CATALOG_ONLY_NON_SURFACE": 3,
    }
