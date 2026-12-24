#!/usr/bin/env python3
"""Run deterministic synthetic stress scenarios for TR24x5 robust regressions.

This is a software sensitivity experiment. It does not create field evidence,
replace the measurement protocol, or validate physical repeatability.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = ROOT / "simulation/experiments/mechanical-design/tr24x5_v3_cross_frame_repeatability_v1.py"
SPEC = importlib.util.spec_from_file_location("tr24x5_cross_frame_model", MODEL_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Unable to load model module: {MODEL_PATH}")
MODEL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODEL)

PAIR_COUNT = 50
TARGET_ID = "P1"
SCENARIOS: dict[str, str] = {
    "baseline": "Base synthétique sans perturbation additionnelle.",
    "quadratic_drift": "Dérive quadratique progressive ajoutée aux six coordonnées.",
    "known_mounting_change": "Saut de mesure après P40 avec états de montage déjà vus en entraînement.",
    "unseen_setup_state": "Saut après P40 avec un nouvel identifiant de configuration, absent du préfixe d'entraînement.",
    "single_frame_shock": "Perturbation isolée de la seule trame globale au point P35.",
}


def _campaign(campaign_id: str, frame: str, pair_ids: tuple[str, ...]) -> dict[str, Any]:
    conditions = {
        "survey_date": "2026-12-24",
        "measurement_session_id": f"synthetic-session-{frame}",
        "measured_by": "synthetic scenario generator",
        "instrument_id": f"synthetic-tracker-{frame}",
        "measurement_method": "deterministic synthetic paired coordinate observation",
        "operating_conditions_reference": f"synthetic/{frame}/conditions",
        "coordinate_frame": frame,
    }
    return {
        "campaign_id": campaign_id,
        "unit": "mm",
        "coordinate_frame_definition_reference": f"synthetic/{frame}/frame-definition",
        "target_parameter_ids": [TARGET_ID],
        "repeatability_component_ids": [f"{frame}-synthetic-repeatability"],
        "component_scope_evidence_reference": f"synthetic/{frame}/component-scope",
        "survey_rounds": [
            {
                "round_id": f"{campaign_id}-round-{index + 1}",
                "pair_id": pair_id,
                "acquisition_sequence": int(pair_id[1:]),
                "conditions": dict(conditions),
                "points": {TARGET_ID: [0.0, 0.0, 0.0]},
            }
            for index, pair_id in enumerate(pair_ids)
        ],
    }


def build_synthetic_campaign() -> dict[str, Any]:
    """Create a fully synthetic, paired 50-row campaign with recorded context."""
    pair_ids = tuple(f"P{index + 1}" for index in range(PAIR_COUNT))
    local = _campaign("LOCAL-SYNTHETIC-STRESS", MODEL.LOCAL_FRAME, pair_ids)
    portal = _campaign("PORTAL-SYNTHETIC-STRESS", MODEL.PORTAL_FRAME, tuple(reversed(pair_ids)))
    records = {
        "local": {row["pair_id"]: row for row in local["survey_rounds"]},
        "portal_global": {row["pair_id"]: row for row in portal["survey_rounds"]},
    }
    for index, pair_id in enumerate(pair_ids):
        t = float(index)
        environments = {
            "local": {
                "ambient_temperature_c": 22.0 + np.sin(2.0 * np.pi * t / 7.0) + 0.15 * np.cos(2.0 * np.pi * t / 5.0),
                "relative_humidity_percent": 48.0 + 4.0 * np.sin(2.0 * np.pi * t / 5.0 + 0.3),
                "ambient_pressure_kpa": 100.0 + 0.25 * np.cos(2.0 * np.pi * t / 9.0 + 0.5),
                "instrument_temperature_c": 24.0 + 0.5 * np.sin(2.0 * np.pi * t / 6.0 + 0.7),
            },
            "portal_global": {
                "ambient_temperature_c": 23.0 + np.cos(2.0 * np.pi * t / 8.0 + 0.2),
                "relative_humidity_percent": 51.0 + 3.0 * np.cos(2.0 * np.pi * t / 7.0 + 0.6),
                "ambient_pressure_kpa": 100.4 + 0.2 * np.sin(2.0 * np.pi * t / 10.0 + 0.4),
                "instrument_temperature_c": 25.0 + 0.4 * np.cos(2.0 * np.pi * t / 5.5 + 0.8),
            },
        }
        local_setup = "SETUP-A" if index < 12 else "SETUP-B"
        local_mount = "MOUNT-1" if index % 4 < 2 else "MOUNT-2"
        portal_setup = f"PORTAL-SETUP-{index % 3}"
        portal_mount = "PORTAL-MOUNT-A" if index % 5 < 3 else "PORTAL-MOUNT-B"
        for label, frame in (("local", MODEL.LOCAL_FRAME), ("portal_global", MODEL.PORTAL_FRAME)):
            record = records[label][pair_id]
            context = {
                **{name: float(value) for name, value in environments[label].items()},
                "environmental_sensor_reference": f"synthetic-sensor-register/{frame}/ENV-01",
                "environmental_evidence_reference": f"synthetic-environment-log/{frame}/pair-{index + 1}",
                "environmental_recorded_at": f"2026-12-24T09:{index + 1:02d}:00Z",
                "setup_state_id": local_setup if label == "local" else portal_setup,
                "mounting_state_id": local_mount if label == "local" else portal_mount,
                "setup_state_evidence_reference": f"synthetic-setup-log/{frame}/pair-{index + 1}",
                "intervention_since_previous_pair": (
                    index + 1 in {5, 13, 21} if label == "local" else index + 1 in {8, 16, 24}
                ),
            }
            if context["intervention_since_previous_pair"]:
                context["intervention_evidence_reference"] = f"synthetic-intervention-log/{frame}/pair-{index + 1}"
            record["acquisition_context"] = context
            values = np.asarray(list(environments[label].values()), dtype=float)
            setup_effect = 1.2 if context["setup_state_id"] != sorted({local_setup, portal_setup})[0] else 0.0
            noise = np.asarray([
                0.08 * np.sin(1.7 * t + 0.2),
                0.06 * np.cos(1.3 * t + 0.5),
                0.05 * np.sin(2.1 * t + 0.8),
            ])
            xyz = np.asarray([10.0, 20.0, 30.0]) + 0.12 * values[:3] + setup_effect + noise
            if label == "portal_global":
                xyz += np.asarray([80.0, 150.0, 170.0])
            record["points"][TARGET_ID] = xyz.astype(float).tolist()

    return {
        "schema": MODEL.SCHEMA,
        "campaign_id": "TR24-V3-SYNTHETIC-ROBUST-STRESS-001",
        "local_campaign": local,
        "portal_global_campaign": portal,
        "pairing": {
            "pairing_method": "SYNCHRONIZED_REACQUISITION",
            "approved_protocol_reference": "synthetic/protocol-v1",
            "protocol_approval_evidence_reference": "synthetic/protocol-approval",
            "protocol_approved_by": "synthetic test harness",
            "protocol_approved_at": "2026-12-24T08:00:00Z",
            "first_paired_acquisition_started_at": "2026-12-24T08:30:00Z",
            "pairing_evidence_reference": "synthetic/pairing-map",
            "paired_round_independence_evidence_reference": "synthetic/independent-cycles",
        },
    }


def apply_scenario(data: dict[str, Any], scenario: str) -> dict[str, Any]:
    """Apply one named perturbation in-place and return the same campaign."""
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown scenario: {scenario}")
    if scenario == "baseline":
        return data
    local_rows = {row["pair_id"]: row for row in data["local_campaign"]["survey_rounds"]}
    portal_rows = {row["pair_id"]: row for row in data["portal_global_campaign"]["survey_rounds"]}
    for index in range(PAIR_COUNT):
        pair_id = f"P{index + 1}"
        local = local_rows[pair_id]
        portal = portal_rows[pair_id]
        local_xyz = np.asarray(local["points"][TARGET_ID], dtype=float)
        portal_xyz = np.asarray(portal["points"][TARGET_ID], dtype=float)
        if scenario == "quadratic_drift":
            progress = max(0.0, (index - 9) / 40.0)
            drift = 0.9 * progress**2
            local_xyz += drift * np.asarray([1.0, -0.55, 0.7])
            portal_xyz += drift * np.asarray([-0.65, 0.85, -0.45])
        elif scenario == "known_mounting_change" and index >= 40:
            local["acquisition_context"]["setup_state_id"] = "SETUP-A"
            local["acquisition_context"]["mounting_state_id"] = "MOUNT-1"
            portal["acquisition_context"]["setup_state_id"] = "PORTAL-SETUP-1"
            portal["acquisition_context"]["mounting_state_id"] = "PORTAL-MOUNT-A"
            local_xyz += np.asarray([0.55, -0.3, 0.42])
            portal_xyz += np.asarray([-0.4, 0.5, 0.25])
        elif scenario == "unseen_setup_state" and index >= 40:
            local["acquisition_context"]["setup_state_id"] = "SETUP-C"
            local_xyz += np.asarray([1.1, -0.8, 0.6])
        elif scenario == "single_frame_shock" and index == 34:
            portal_xyz += np.asarray([5.0, -4.0, 3.0])
        local["points"][TARGET_ID] = local_xyz.astype(float).tolist()
        portal["points"][TARGET_ID] = portal_xyz.astype(float).tolist()
    return data


def _model_metrics(rolling: dict[str, Any], method: str) -> dict[str, Any]:
    if method == "ols":
        metrics = rolling.get("pooled_metrics") or {}
        return {
            "status": rolling.get("status"),
            "available": rolling.get("available") is True,
            "successful_fold_count": rolling.get("successful_fold_count", 0),
            "fold_count": rolling.get("fold_count", 3),
            "out_of_fold_pair_count": len(rolling.get("out_of_fold_pair_predictions", [])),
            "rmse_mm": metrics.get("rmse_mm"),
            "baseline_rmse_mm": metrics.get("fold_specific_training_mean_baseline_rmse_mm"),
            "rmse_skill_vs_baseline": metrics.get("rmse_skill_vs_fold_specific_training_mean_baseline"),
        }
    diagnostics = (rolling.get("robust_prediction_sensitivity") or {}).get(method, {})
    metrics = diagnostics.get("pooled_metrics") or {}
    return {
        "status": diagnostics.get("status"),
        "available": diagnostics.get("available") is True,
        "successful_fold_count": diagnostics.get("successful_fold_count", 0),
        "fold_count": diagnostics.get("fold_count", 3),
        "out_of_fold_pair_count": diagnostics.get("out_of_fold_pair_count", 0),
        "rmse_mm": metrics.get("rmse_mm"),
        "baseline_rmse_mm": metrics.get("fold_specific_training_mean_baseline_rmse_mm"),
        "rmse_skill_vs_baseline": metrics.get("rmse_skill_vs_fold_specific_training_mean_baseline"),
    }


def run_scenarios() -> dict[str, Any]:
    """Evaluate all synthetic cases and return detailed, JSON-safe diagnostics."""
    scenario_results: list[dict[str, Any]] = []
    flat_rows: list[dict[str, Any]] = []
    for name, description in SCENARIOS.items():
        data = apply_scenario(build_synthetic_campaign(), name)
        result = MODEL.estimate_paired_cross_frame_repeatability(data)
        candidate = result.get("candidate") or {}
        combined = (
            candidate.get("acquisition_context_sensitivity", {})
            .get("combined_condition_covariance_sensitivity", {})
        )
        rolling = combined.get("rolling_origin_validation", {})
        full_robust = combined.get("robust_regression_sensitivity", {})
        metrics = {method: _model_metrics(rolling, method) for method in ("ols", "huber", "ransac")}
        scenario_results.append({
            "scenario": name,
            "description": description,
            "synthetic_only": True,
            "estimator_status": result.get("status"),
            "rolling_origin_status": rolling.get("status"),
            "rolling_origin_available": rolling.get("available") is True,
            "initial_training_pair_count": rolling.get("initial_training_pair_count"),
            "folds": rolling.get("folds", []),
            "metrics_by_method": metrics,
            "full_sample_robust_sensitivity": {
                "status": full_robust.get("status"),
                "huber_downweighted_pair_ids": (full_robust.get("huber") or {}).get("downweighted_pair_ids", []),
                "huber_minimum_pair_weight": min(
                    (item.get("weight", 1.0) for item in (full_robust.get("huber") or {}).get("pair_weights", [])),
                    default=None,
                ),
                "ransac_status": (full_robust.get("ransac") or {}).get("status"),
                "ransac_candidate_non_consensus_pair_ids": (full_robust.get("ransac") or {}).get("candidate_non_consensus_pair_ids", []),
            },
        })
        for method, values in metrics.items():
            flat_rows.append({
                "scenario": name,
                "description": description,
                "estimator": method.upper(),
                "status": values["status"],
                "available": values["available"],
                "successful_fold_count": values["successful_fold_count"],
                "fold_count": values["fold_count"],
                "out_of_fold_pair_count": values["out_of_fold_pair_count"],
                "rmse_mm": values["rmse_mm"],
                "baseline_rmse_mm": values["baseline_rmse_mm"],
                "rmse_skill_vs_baseline": values["rmse_skill_vs_baseline"],
            })
    return {
        "schema": "tr24x5_v3_robust_stress_scenarios_v1",
        "status": "SYNTHETIC_STRESS_SCENARIOS_EXECUTED_REVIEW_REQUIRED",
        "synthetic_only": True,
        "pair_count_per_scenario": PAIR_COUNT,
        "fold_count": 3,
        "methods": ["OLS", "HUBER", "RANSAC"],
        "scenario_count": len(scenario_results),
        "scenarios": scenario_results,
        "summary_rows": flat_rows,
        "limitations": [
            "ALL_COORDINATES_AND_CONTEXT_RECORDS_ARE_SYNTHETIC; NO_PHYSICAL_CAMPAIGN_IS_INCLUDED.",
            "SCENARIO_AMPLITUDES_ARE_SOFTWARE_STRESS_INPUTS_NOT_ACCEPTANCE_LIMITS_OR_MEASURED_ERROR_BOUNDS.",
            "A_KNOWN_STATE_TRANSITION_IS_NOT_EVIDENCE_THAT_THE_REAL_MOUNTING_SHIFT_IS_REPEATABLE.",
            "A_NEW_UNSEEN_CONFIGURATION_LEVEL_IS_EXPECTED_TO_BLOCK_A_FOLD_UNTIL_IT_HAS_TRAINING_REPLICATION.",
            "LOWER_SYNTHETIC_RMSE_DOES_NOT_SELECT_A_MODEL_FOR_FIELD_USE_OR_ESTABLISH_METROLOGICAL_TRACEABILITY.",
        ],
    }


def write_results(results: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "tr24x5_v3_robust_stress_scenarios_v1.json"
    csv_path = output_dir / "tr24x5_v3_robust_stress_scenarios_v1.csv"
    json_path.write_text(json.dumps(results, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    rows = results["summary_rows"]
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return json_path, csv_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "simulation/results/tr24x5_v3_robust_stress_scenarios_v1",
    )
    args = parser.parse_args()
    results = run_scenarios()
    json_path, csv_path = write_results(results, args.output_dir)
    print(f"{results['status']}: {results['scenario_count']} scenarios x 3 estimators")
    for scenario in results["scenarios"]:
        print(f"\n{scenario['scenario']}: {scenario['rolling_origin_status']}")
        for method, values in scenario["metrics_by_method"].items():
            rmse = "n/a" if values["rmse_mm"] is None else f"{values['rmse_mm']:.5f} mm"
            print(f"  {method.upper():5s} {values['status']} | {values['successful_fold_count']}/{values['fold_count']} folds | RMSE {rmse}")
    print(f"JSON: {json_path.relative_to(ROOT)}")
    print(f"CSV:  {csv_path.relative_to(ROOT)}")
    print("SYNTHETIC_ONLY: do not use these values as field evidence or acceptance criteria.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
