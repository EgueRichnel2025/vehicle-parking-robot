# SPDX-License-Identifier: Apache-2.0
import hashlib
import json

import pytest

pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")

from simulation.experiments.parking.simulate_tight_bay_parking_maneuver_v1 import SOURCE_SCENE
from simulation.experiments.parking.replay_tight_bay_parking_maneuver_v1 import (
    ARTIFACT_NAMES,
    run_replay_audit,
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_two_fresh_parking_passes_are_byte_identical_and_keep_scene_read_only(tmp_path):
    source_hash_before = _sha256(SOURCE_SCENE)
    sentinel = tmp_path / "unrelated-user-file.txt"
    sentinel.write_text("keep this file\n", encoding="utf-8")

    audit = run_replay_audit(tmp_path, sample_period_s=0.2)

    assert _sha256(SOURCE_SCENE) == source_hash_before
    assert sentinel.read_text(encoding="utf-8") == "keep this file\n"
    assert audit["pass_count"] == 2
    assert audit["source_scene_sha256_before"] == source_hash_before
    assert audit["source_scene_sha256_after"] == source_hash_before
    assert audit["all_checks_passed"]
    assert all(audit["checks"].values())

    first, second = audit["passes"]
    assert first["fresh_mujoco_state"] and second["fresh_mujoco_state"]
    assert first["output_directory"] != second["output_directory"]
    assert first["scenario_checks_passed"] and second["scenario_checks_passed"]
    assert first["sample_count"] == second["sample_count"]
    assert first["path_duration_s"] == pytest.approx(second["path_duration_s"])
    assert first["artifact_sha256"] == second["artifact_sha256"]

    for pass_record in audit["passes"]:
        run_dir = tmp_path / pass_record["pass_id"]
        for name in ARTIFACT_NAMES:
            artifact = run_dir / name
            assert artifact.is_file()
            assert _sha256(artifact) == pass_record["artifact_sha256"][name]

    audit_path = tmp_path / "tight_bay_parking_replay_audit_v1.json"
    assert json.loads(audit_path.read_text(encoding="utf-8"))["all_checks_passed"]


def test_replay_audit_rejects_nonpositive_or_nonfinite_sample_period(tmp_path):
    for value in (0.0, -0.1, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="sample_period_s"):
            run_replay_audit(tmp_path / "invalid", sample_period_s=value)
    assert not (tmp_path / "invalid").exists()
