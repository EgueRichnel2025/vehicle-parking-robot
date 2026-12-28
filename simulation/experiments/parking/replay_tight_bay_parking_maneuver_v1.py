#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run two isolated fresh-state passes and compare the parking scenario outputs.

Each pass calls run_scenario(), which constructs a new MuJoCo MjModel and
MjData. The source MJCF is read-only. This is a deterministic replay audit of
the kinematic reference path and sampled contact screen, not vehicle dynamics.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulation.experiments.parking.simulate_tight_bay_parking_maneuver_v1 import (
    SAMPLE_PERIOD_S,
    SOURCE_SCENE,
    run_scenario,
)

DEFAULT_OUTPUT = ROOT / "simulation/results/tight_bay_parking_replay_v1"
ARTIFACT_NAMES = (
    "tight_bay_parking_summary_v1.json",
    "tight_bay_parking_trajectory_v1.csv",
    "tight_bay_parking_topdown_v1.png",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _artifact_hashes(run_dir: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for name in ARTIFACT_NAMES:
        path = run_dir / name
        if not path.is_file():
            raise FileNotFoundError(f"scenario did not create expected artifact: {path}")
        hashes[name] = _sha256(path)
    return hashes


def run_replay_audit(
    output_dir: Path,
    sample_period_s: float = SAMPLE_PERIOD_S,
) -> dict[str, Any]:
    """Run the same scenario twice from fresh MuJoCo model/data instances."""
    if not math.isfinite(sample_period_s) or sample_period_s <= 0.0:
        raise ValueError("sample_period_s must be finite and positive")
    if not SOURCE_SCENE.is_file():
        raise FileNotFoundError(SOURCE_SCENE)

    source_hash_before = _sha256(SOURCE_SCENE)
    output_dir.mkdir(parents=True, exist_ok=True)
    passes: list[dict[str, Any]] = []

    for pass_index in (1, 2):
        pass_id = f"pass_{pass_index:02d}"
        pass_dir = output_dir / pass_id
        summary = run_scenario(pass_dir, sample_period_s=sample_period_s)
        passes.append({
            "pass_id": pass_id,
            "output_directory": str(pass_dir.relative_to(ROOT))
            if pass_dir.is_relative_to(ROOT) else str(pass_dir),
            "fresh_mujoco_state": True,
            "scenario_checks_passed": bool(summary["all_checks_passed"]),
            "source_scene_sha256": summary["source_scene_sha256"],
            "sample_count": summary["path_model"]["sample_count"],
            "path_duration_s": summary["path_model"]["path_duration_s"],
            "artifact_sha256": _artifact_hashes(pass_dir),
        })

    source_hash_after = _sha256(SOURCE_SCENE)
    first, second = passes
    checks = {
        "source_scene_unchanged_during_both_passes": source_hash_before == source_hash_after,
        "both_passes_used_same_source_scene": first["source_scene_sha256"] == second["source_scene_sha256"] == source_hash_before,
        "two_distinct_output_directories": first["output_directory"] != second["output_directory"],
        "both_scenario_checks_passed": first["scenario_checks_passed"] and second["scenario_checks_passed"],
        "same_sample_count_and_duration": (
            first["sample_count"] == second["sample_count"]
            and math.isclose(first["path_duration_s"], second["path_duration_s"], rel_tol=0.0, abs_tol=1e-12)
        ),
        "identical_summary_json": (
            first["artifact_sha256"][ARTIFACT_NAMES[0]] == second["artifact_sha256"][ARTIFACT_NAMES[0]]
        ),
        "identical_trajectory_csv": (
            first["artifact_sha256"][ARTIFACT_NAMES[1]] == second["artifact_sha256"][ARTIFACT_NAMES[1]]
        ),
        "identical_topdown_render": (
            first["artifact_sha256"][ARTIFACT_NAMES[2]] == second["artifact_sha256"][ARTIFACT_NAMES[2]]
        ),
    }

    audit = {
        "schema_version": 1,
        "scenario": "tight_north_bay_slow_forward_parking_replay_audit_v1",
        "status": "TWO_FRESH_KINEMATIC_RUNS_COMPARED_NOT_DYNAMIC_VEHICLE_VALIDATION",
        "execution_strategy": "Each pass invokes run_scenario independently; each call loads a new MjModel and allocates a new MjData.",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256_before": source_hash_before,
        "source_scene_sha256_after": source_hash_after,
        "sample_period_s": sample_period_s,
        "pass_count": len(passes),
        "passes": passes,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "Both passes replay the same prescribed kinematic reference path; no steering, force-driven dynamics or controller tracking is evaluated.",
            "MuJoCo contact checks occur only at sampled states; no continuous collision detection between samples is claimed.",
            "Byte-identical outputs establish deterministic software replay in this environment, not physical repeatability or safety.",
            "The source MJCF is read-only; outputs are written only beneath the requested replay output directory.",
        ],
    }
    audit_path = output_dir / "tight_bay_parking_replay_audit_v1.json"
    audit_path.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return audit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--sample-period-s", type=float, default=SAMPLE_PERIOD_S)
    args = parser.parse_args()
    audit = run_replay_audit(args.output_dir, sample_period_s=args.sample_period_s)
    print(json.dumps({
        "output_dir": str(args.output_dir),
        "pass_count": audit["pass_count"],
        "checks": audit["checks"],
        "all_checks_passed": audit["all_checks_passed"],
        "pass_artifacts": [item["artifact_sha256"] for item in audit["passes"]],
    }, indent=2))
    if not audit["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
