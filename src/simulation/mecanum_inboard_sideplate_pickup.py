"""Geometric ligament screen for picking up an inboard Mecanum support at the existing side plate."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math


@dataclass(frozen=True)
class InboardSidePlatePickupScenario:
    roller_centreline_radius_mm: float = 35.2
    side_plate_centre_y_mm: float = 16.870937945958953
    roller_axis_angle_deg: float = 45.0
    side_plate_outer_radius_mm: float = 43.7
    side_plate_hub_bore_diameter_mm: float = 38.2
    existing_roller_hole_diameter_mm: float = 3.2
    redesigned_pin_bore_diameter_mm: float = 8.088530451232796
    tread_envelope_radius_mm: float = 44.2
    minimum_outer_ligament_mm: float = 3.0

    @property
    def roller_axis_offset_in_wheel_plane_mm(self) -> float:
        angle = math.radians(self.roller_axis_angle_deg)
        return self.side_plate_centre_y_mm / math.tan(angle)

    @property
    def hole_centre_radius_mm(self) -> float:
        return math.hypot(self.roller_centreline_radius_mm, self.roller_axis_offset_in_wheel_plane_mm)

    @property
    def existing_outer_ligament_mm(self) -> float:
        return self.side_plate_outer_radius_mm - self.hole_centre_radius_mm - self.existing_roller_hole_diameter_mm / 2.0

    @property
    def redesigned_outer_ligament_mm(self) -> float:
        return self.side_plate_outer_radius_mm - self.hole_centre_radius_mm - self.redesigned_pin_bore_diameter_mm / 2.0

    @property
    def redesigned_inner_ligament_mm(self) -> float:
        return self.hole_centre_radius_mm - self.side_plate_hub_bore_diameter_mm / 2.0 - self.redesigned_pin_bore_diameter_mm / 2.0

    @property
    def maximum_hole_diameter_at_minimum_ligament_mm(self) -> float:
        return 2.0 * (self.side_plate_outer_radius_mm - self.hole_centre_radius_mm - self.minimum_outer_ligament_mm)

    @property
    def required_plate_outer_radius_mm(self) -> float:
        return self.hole_centre_radius_mm + self.redesigned_pin_bore_diameter_mm / 2.0 + self.minimum_outer_ligament_mm

    @property
    def required_plate_diameter_mm(self) -> float:
        return 2.0 * self.required_plate_outer_radius_mm

    @property
    def required_radius_excess_beyond_tread_mm(self) -> float:
        return self.required_plate_outer_radius_mm - self.tread_envelope_radius_mm

    @property
    def required_inward_hole_shift_mm(self) -> float:
        return max(0.0, self.minimum_outer_ligament_mm - self.redesigned_outer_ligament_mm)

    @property
    def existing_plate_passes_new_bore_screen(self) -> bool:
        return self.redesigned_outer_ligament_mm >= self.minimum_outer_ligament_mm

    def as_report(self) -> dict[str, object]:
        report: dict[str, object] = asdict(self)
        report.update(
            roller_axis_offset_in_wheel_plane_mm=self.roller_axis_offset_in_wheel_plane_mm,
            hole_centre_radius_mm=self.hole_centre_radius_mm,
            existing_outer_ligament_mm=self.existing_outer_ligament_mm,
            redesigned_outer_ligament_mm=self.redesigned_outer_ligament_mm,
            redesigned_inner_ligament_mm=self.redesigned_inner_ligament_mm,
            maximum_hole_diameter_at_minimum_ligament_mm=self.maximum_hole_diameter_at_minimum_ligament_mm,
            required_plate_outer_radius_mm=self.required_plate_outer_radius_mm,
            required_plate_diameter_mm=self.required_plate_diameter_mm,
            required_radius_excess_beyond_tread_mm=self.required_radius_excess_beyond_tread_mm,
            required_inward_hole_shift_mm=self.required_inward_hole_shift_mm,
            existing_plate_passes_new_bore_screen=self.existing_plate_passes_new_bore_screen,
            material_strength_validated=False,
            carrier_load_path_validated=False,
            roller_axis_relocation_authorized=False,
            structural_release=False,
            manufacturing_release_authorized=False,
        )
        return report
