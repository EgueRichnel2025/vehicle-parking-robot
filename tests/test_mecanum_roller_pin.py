# SPDX-License-Identifier: Apache-2.0
"""Regression tests for the preliminary Mecanum roller axle-pin beam screen."""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path

import pytest

from src.simulation import (
    MecanumRollerPinConfig,
    calculate_mecanum_roller_pin_screen,
)

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "simulation/results/compact_v2_mecanum_roller_pin_bending_v1.json"


def test_current_three_mm_pin_baseline_matches_front_platform_wheel_load():
    result = calculate_mecanum_roller_pin_screen(1865.96032875)
    assert result.load_per_pin_n == pytest.approx(1865.96032875)
    assert result.support_span_mm == pytest.approx(47.7182185063)
    assert result.distributed_load_span_mm == pytest.approx(25.9932452764)
    assert result.maximum_bending_moment_nmm == pytest.approx(16197.2801102, rel=1e-9)
    assert result.maximum_bending_stress_mpa == pytest.approx(6110.52371953, rel=1e-9)
    assert result.maximum_transverse_shear_stress_mpa == pytest.approx(175.986257739, rel=1e-9)
    assert result.midspan_deflection_mm == pytest.approx(4.63091449, rel=1e-7)


def test_central_point_load_is_more_demanding_than_uniform_roller_span_load():
    uniform = calculate_mecanum_roller_pin_screen(1865.96032875)
    point = calculate_mecanum_roller_pin_screen(
        1865.96032875,
        replace(MecanumRollerPinConfig(), distributed_load_span_mm=0.0),
    )
    assert point.maximum_bending_moment_nmm > uniform.maximum_bending_moment_nmm
    assert point.maximum_bending_stress_mpa > uniform.maximum_bending_stress_mpa
    assert point.midspan_deflection_mm > uniform.midspan_deflection_mm


def test_load_sharing_and_dynamic_factor_scale_pin_demands_linearly():
    baseline = calculate_mecanum_roller_pin_screen(1865.96032875)
    two_share = calculate_mecanum_roller_pin_screen(
        1865.96032875, load_sharing_roller_count=2,
    )
    dynamic = calculate_mecanum_roller_pin_screen(
        1865.96032875, dynamic_load_factor=1.5,
    )
    assert two_share.maximum_bending_stress_mpa == pytest.approx(
        baseline.maximum_bending_stress_mpa / 2.0
    )
    assert two_share.midspan_deflection_mm == pytest.approx(
        baseline.midspan_deflection_mm / 2.0
    )
    assert dynamic.maximum_bending_stress_mpa == pytest.approx(
        baseline.maximum_bending_stress_mpa * 1.5
    )


def test_larger_pin_reduces_stress_cubically_and_deflection_to_fourth_power():
    baseline = calculate_mecanum_roller_pin_screen(1865.96032875)
    larger = calculate_mecanum_roller_pin_screen(
        1865.96032875, replace(MecanumRollerPinConfig(), pin_diameter_mm=6.0),
    )
    assert larger.maximum_bending_stress_mpa == pytest.approx(
        baseline.maximum_bending_stress_mpa / 8.0
    )
    assert larger.midspan_deflection_mm == pytest.approx(
        baseline.midspan_deflection_mm / 16.0
    )


def test_pin_config_rejects_invalid_geometry_and_material_modulus():
    with pytest.raises(ValueError, match="pin_diameter_mm"):
        MecanumRollerPinConfig(pin_diameter_mm=0.0)
    with pytest.raises(ValueError, match="distributed_load_span_mm"):
        MecanumRollerPinConfig(distributed_load_span_mm=80.0)
    with pytest.raises(ValueError, match="young_modulus_mpa"):
        MecanumRollerPinConfig(young_modulus_mpa=float("nan"))


def test_pin_screen_rejects_invalid_load_sharing_and_dynamic_factor():
    with pytest.raises(ValueError, match="load_sharing_roller_count"):
        calculate_mecanum_roller_pin_screen(100.0, load_sharing_roller_count=0)
    with pytest.raises(ValueError, match="dynamic_load_factor"):
        calculate_mecanum_roller_pin_screen(100.0, dynamic_load_factor=0.0)
    with pytest.raises(ValueError, match="wheel_normal_load_n"):
        calculate_mecanum_roller_pin_screen(-1.0)


def test_generated_pin_audit_flags_current_pin_and_keeps_material_unselected():
    report = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert report["status"] == "PIN_BENDING_SCREEN_FLAGS_CURRENT_3MM_PIN_FOR_REDIMENSIONING"
    assert report["material_scenario"]["material_selected"] is False
    assert report["material_scenario"]["yield_strength_known"] is False
    assert report["design_authorization"]["pin_diameter_selected"] is False
    baseline = report["baseline_front_wheel_single_roller_uniform_load"]
    assert baseline["maximum_bending_stress_mpa"] == pytest.approx(6110.5237, rel=1e-6)
    required = report["required_diameter_screen_sensitivity"]
    at_150_mpa = next(row for row in required if row["screening_allowable_bending_stress_mpa"] == 150.0)
    assert at_150_mpa["required_pin_diameter_mm_uniform_load"] == pytest.approx(10.32247, rel=1e-5)
