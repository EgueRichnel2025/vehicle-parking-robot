import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_spider_radial_spoke_candidate_v1.json"


def test_radial_spoke_candidate_is_rejected_by_roller_intersections() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["status"] == "RADIAL_SPOKES_INTERSECT_ROLLER_MESHES_REDESIGN_REQUIRED"
    assert report["scenario"]["spokes"] == 144
    screen = report["roller_collision_screen"]
    assert screen["aabb_candidate_pairs"] == 288
    assert screen["surface_intersection_object_pairs"] == 144
    assert len(screen["collisions"]) == 144


def test_each_radial_spoke_collides_with_its_own_roller() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    collisions = report["roller_collision_screen"]["collisions"]
    assert all("RADIAL_SPOKE" in item["spoke"] for item in collisions)
    assert all(item["roller"].split(" | ")[-1] == item["spoke"].split(" | ")[-2] for item in collisions)
