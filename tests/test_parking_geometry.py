# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.simulation.parking_geometry import (
    OrientedRectangle2D,
    rectangles_overlap,
    separating_axis_margin_m,
)


def test_axis_aligned_rectangles_report_exact_projection_gap():
    car = OrientedRectangle2D(0.0, 0.0, 0.0, 4.676, 1.826, "car")
    adjacent = OrientedRectangle2D(0.0, 2.0, 0.0, 4.676, 1.826, "adjacent")
    assert separating_axis_margin_m(car, adjacent) == pytest.approx(0.174)
    assert not rectangles_overlap(car, adjacent)


def test_touching_rectangles_have_zero_margin_and_overlap_is_true():
    a = OrientedRectangle2D(0.0, 0.0, 0.0, 4.0, 2.0)
    b = OrientedRectangle2D(4.0, 0.0, 0.0, 4.0, 2.0)
    assert separating_axis_margin_m(a, b) == pytest.approx(0.0)
    assert rectangles_overlap(a, b)


def test_contained_rectangle_has_negative_margin():
    outer = OrientedRectangle2D(0.0, 0.0, 0.0, 5.0, 4.0)
    inner = OrientedRectangle2D(0.0, 0.0, 0.0, 2.0, 1.0)
    assert separating_axis_margin_m(outer, inner) == pytest.approx(-2.5)
    assert rectangles_overlap(outer, inner)


def test_rotated_rectangle_margin_is_symmetric_and_detects_crossing():
    a = OrientedRectangle2D(0.0, 0.0, math.pi / 4, 4.0, 1.0)
    b = OrientedRectangle2D(0.0, 0.0, -math.pi / 4, 4.0, 1.0)
    assert separating_axis_margin_m(a, b) == pytest.approx(
        separating_axis_margin_m(b, a)
    )
    assert rectangles_overlap(a, b)


def test_rectangle_corners_rotate_about_world_center():
    rectangle = OrientedRectangle2D(2.0, 3.0, math.pi / 2, 4.0, 2.0)
    corners = rectangle.corners_world_m()
    assert corners[0] == pytest.approx((1.0, 5.0))
    assert corners[1] == pytest.approx((1.0, 1.0))
    assert corners[2] == pytest.approx((3.0, 1.0))
    assert corners[3] == pytest.approx((3.0, 5.0))


def test_far_rectangles_have_positive_margin_and_are_order_independent():
    a = OrientedRectangle2D(-3.0, -2.0, 0.3, 4.676, 1.826)
    b = OrientedRectangle2D(4.0, 5.0, -0.7, 4.676, 1.826)
    gap = separating_axis_margin_m(a, b)
    assert gap > 0.0
    assert gap == pytest.approx(separating_axis_margin_m(b, a))


@pytest.mark.parametrize("kwargs", [
    {"x_m": math.nan},
    {"yaw_rad": math.inf},
    {"length_m": 0.0},
    {"width_m": -1.0},
    {"object_id": " "},
])
def test_invalid_rectangle_parameters_are_rejected(kwargs):
    values = dict(x_m=0.0, y_m=0.0, yaw_rad=0.0, length_m=4.0, width_m=2.0)
    values.update(kwargs)
    with pytest.raises(ValueError):
        OrientedRectangle2D(**values)


def test_negative_clearance_tolerance_is_rejected():
    a = OrientedRectangle2D(0.0, 0.0, 0.0, 4.0, 2.0)
    b = OrientedRectangle2D(8.0, 0.0, 0.0, 4.0, 2.0)
    with pytest.raises(ValueError):
        rectangles_overlap(a, b, tolerance_m=-0.01)
