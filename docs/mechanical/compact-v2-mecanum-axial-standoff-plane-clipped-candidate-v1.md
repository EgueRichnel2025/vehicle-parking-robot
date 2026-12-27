# Compact V2 Mecanum plane-clipped axial standoff candidate

## Objective

Correct the outboard end geometry of the 144 tapered axial standoff envelopes. The previous candidate stopped the standoff centreline at the side-plate inner-face station, but its end face was perpendicular to the skewed roller axis. The tube cross-section therefore extended obliquely beyond the nominal plate plane. This revision keeps the same support route while trimming the annular tube to the actual side-plate inner-face plane.

## Geometry method

For each angular vertex, the end station is solved from the intersection of the tapered outer or constant-radius bore surface with the target Y plane. The outer and inner end rings are solved independently, so every vertex on both boundaries lies on the same plane. The result is a planar annular cut, not a centreline-only placement correction.

The model retains 144 standoff envelopes across eight wheels, 72 rollers and 144 inboard cartridge envelopes. The nominal centreline span and 12 mm-to-10 mm taper remain scenario inputs. The clipped end's actual radial footprint is recomputed from its generated outer-ring vertices rather than estimated from the nominal 10 mm diameter. This oblique trim reduces the minimum radial wall at the clipped end to approximately 0.288 mm; the earlier 0.956 mm nominal station value therefore overstates the thinnest local wall.

## Blender and validation artifacts

- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_axial_standoff_plane_clipped_candidate_v1.blend
- Builder: simulation/experiments/mechanical-design/build_compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1.py
- Independent validator: simulation/experiments/mechanical-design/validate_compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1.py
- Build report: simulation/results/compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1.json
- Validation report: simulation/results/compact_v2_mecanum_axial_standoff_plane_clipped_candidate_v1_validation.json
- Tests: tests/test_mecanum_axial_standoff_plane_clipped_candidate_v1.py

The independent reopen validator checks all 144 unique support positions, recomputes the end-ring plane deviation, checks that no mesh vertex protrudes through the side-plate inner-face plane, and independently reconstructs the minimum radial wall from the clipped outer ring. It also checks collisions against the roller barrels, hub sleeves, cartridges, side plates and other standoffs. Coplanar side-plate contact is an intended interface, not a structural attachment proof.

## Engineering boundary

This is still a packaging envelope only. The approximately 0.288 mm minimum wall and 0.260 mm side-plate edge clearance are severe packaging warnings, not acceptable structural dimensions. The plane cut does not establish usable bearing-seat geometry, attachment area, fastener or weld layout, plate ligament, local side-plate bending, carrier stiffness, buckling, fatigue, contact pressure, bearing life or load transfer. The minimum radial wall, edge clearance and tread clearance must be reassessed from the clipped mesh. The existing illustrative 8.0885 mm bore and 7.8885 mm pin are not a material or hardware selection.

No loaded movement, vehicle lifting, structural release or manufacturing release is authorized by this geometry study.
