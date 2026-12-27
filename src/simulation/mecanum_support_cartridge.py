"""First-order geometry for inboard Mecanum roller support cartridges.

This module describes packaging envelopes only. It does not select a bearing,
material, fit, retention method, or structural carrier.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math


@dataclass(frozen=True)
class InboardSupportCartridgeScenario:
    """Dimensioned screening scenario derived from the V1 support study."""

    roller_axis_length_mm: float = 25.993245276417486
    roller_centreline_radius_mm: float = 35.2
    tread_envelope_radius_mm: float = 44.2
    roller_axis_angle_deg: float = 45.0
    inner_face_clearance_mm: float = 0.25
    cartridge_axial_width_mm: float = 2.0
    cartridge_outer_diameter_mm: float = 12.0
    roller_bore_diameter_mm: float = 8.088530451232796
    pin_diameter_mm: float = 7.888530451232796
    roller_count_per_wheel: int = 9
    wheel_assembly_count: int = 8

    @property
    def roller_half_length_mm(self) -> float:
        return self.roller_axis_length_mm / 2.0

    @property
    def support_station_mm(self) -> float:
        return (
            self.roller_half_length_mm
            + self.inner_face_clearance_mm
            + self.cartridge_axial_width_mm / 2.0
        )

    @property
    def support_span_mm(self) -> float:
        return 2.0 * self.support_station_mm

    @property
    def inner_face_gap_mm(self) -> float:
        return self.support_station_mm - self.cartridge_axial_width_mm / 2.0 - self.roller_half_length_mm

    @property
    def cartridge_radial_wall_mm(self) -> float:
        return (self.cartridge_outer_diameter_mm - self.roller_bore_diameter_mm) / 2.0

    @property
    def bore_to_pin_diametral_clearance_mm(self) -> float:
        return self.roller_bore_diameter_mm - self.pin_diameter_mm

    @property
    def support_centre_radius_mm(self) -> float:
        angle = math.radians(self.roller_axis_angle_deg)
        return math.hypot(
            self.roller_centreline_radius_mm,
            self.support_station_mm * math.cos(angle),
        )

    @property
    def adjacent_cartridge_centre_distance_mm(self) -> float:
        pitch_angle = math.pi / self.roller_count_per_wheel
        return 2.0 * self.support_centre_radius_mm * math.sin(pitch_angle)

    @property
    def adjacent_cartridge_outer_clearance_mm(self) -> float:
        return self.adjacent_cartridge_centre_distance_mm - self.cartridge_outer_diameter_mm

    @property
    def cartridge_outer_radial_envelope_mm(self) -> float:
        return self.support_centre_radius_mm + self.cartridge_outer_diameter_mm / 2.0

    @property
    def clearance_to_tread_envelope_mm(self) -> float:
        return self.tread_envelope_radius_mm - self.cartridge_outer_radial_envelope_mm

    @property
    def total_cartridge_positions(self) -> int:
        return self.wheel_assembly_count * self.roller_count_per_wheel * 2

    def as_report(self) -> dict[str, object]:
        result: dict[str, object] = asdict(self)
        result.update(
            roller_half_length_mm=self.roller_half_length_mm,
            support_station_from_roller_midplane_mm=self.support_station_mm,
            support_span_mm=self.support_span_mm,
            inner_face_gap_mm=self.inner_face_gap_mm,
            cartridge_radial_wall_mm=self.cartridge_radial_wall_mm,
            bore_to_pin_diametral_clearance_mm=self.bore_to_pin_diametral_clearance_mm,
            support_centre_radius_mm=self.support_centre_radius_mm,
            adjacent_cartridge_centre_distance_mm=self.adjacent_cartridge_centre_distance_mm,
            adjacent_cartridge_outer_clearance_mm=self.adjacent_cartridge_outer_clearance_mm,
            cartridge_outer_radial_envelope_mm=self.cartridge_outer_radial_envelope_mm,
            clearance_to_tread_envelope_mm=self.clearance_to_tread_envelope_mm,
            total_cartridge_positions=self.total_cartridge_positions,
            bearing_selected=False,
            carrier_load_path_validated=False,
            structural_release=False,
            manufacturing_release_authorized=False,
        )
        return result
