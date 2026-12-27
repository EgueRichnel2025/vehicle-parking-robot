# Compact V2 Mecanum axial standoff support candidate

## Objective

Screen a possible load-transfer path for the 144 inboard roller support cartridges without routing radial spokes through the skewed roller barrels. The concept uses one hollow, tapered axial standoff from each cartridge's outer face to the inner face of the existing outer side plate.

## Geometry scenario

The separate Blender scene contains 144 ideal standoff envelopes across eight wheel assemblies:

| Parameter | Value |
| --- | ---: |
| Number of wheel assemblies | 8 |
| Rollers | 72 |
| Cartridge envelopes | 144 |
| Axial standoff envelopes | 144 |
| Standoff length | 6.4912 mm |
| Outer diameter at cartridge | 12.0 mm |
| Outer diameter at side plate | 10.0 mm |
| Through-bore diameter | 8.0885 mm |
| Radial wall at cartridge end | 1.9557 mm |
| Radial wall at plate end | 0.9557 mm |
| Cartridge outer face to side-plate inner face | 6.4912 mm |
| Side-plate inner-face Y coordinate | 15.3709 mm |

The standoff begins just beyond the outer face of its cartridge and follows the roller axis outboard. It terminates at the measured inner face of the existing side plate. This avoids the roller barrel volumes rather than crossing them in a transverse plane.

## Blender and geometry checks

- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_axial_standoff_candidate_v1.blend`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_axial_cartridge_standoff_candidate_v1.py`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_axial_standoff_candidate_v1.py`
- Build report: `simulation/results/compact_v2_mecanum_axial_standoff_candidate_v1.json`
- Validation report: `simulation/results/compact_v2_mecanum_axial_standoff_candidate_v1_validation.json`

The builder reports zero surface intersections between standoffs and the 72 roller barrels, and zero intersections with the eight hub sleeves. It records 144 side-plate interface pairs. The cartridge interface AABB screen finds 144 candidates; 140 produce a BVH surface-overlap pair due to exact coincident-face and tessellation behaviour, so this is recorded as an interface screen rather than represented as a 144/144 solid-contact proof. The independent validator reopens the saved scene, verifies the 144 unique positions and recomputes the standoff length and plate clearances from the actual mesh geometry.

## Critical limitation: side-plate edge margin

The standoff's 10 mm outer diameter at the plate end leaves only approximately **0.2903 mm** between its outer radial envelope and the measured 43.7 mm side-plate edge. This is below the earlier 3 mm geometric ligament reference used for hole-edge screening. The nominal clearance to the 44.2 mm tread envelope is approximately 0.7903 mm, so it remains inside that reference envelope, but the side-plate attachment region is very tight.

The end wall of the tapered standoff is approximately 0.9557 mm. These are geometry-only dimensions. They do not establish adequate side-plate bending strength, local bearing pressure, attachment area, weld/fastener capacity, fatigue life or load transfer. A widened inward-facing pad, a petal-shaped plate reinforcement, a revised attachment, or a different carrier may be required. Any such feature must be checked against the roller envelopes and the existing wheel package.

## Rejected alternative

The first straight radial spoke concept placed 144 spokes from the hub toward the cartridge inner tangencies. Every spoke intersected its own roller barrel (144 spoke-to-roller pairs), so that route was rejected. The failed experiment is retained separately as a negative geometry result and is not part of the candidate scene.

## Release boundary

The tapered standoffs are placeholders, not manufactured parts, bearing housings or selected materials. No structural carrier has been released. No material, fastener, weld, bearing, fit, retention, lubrication, load, stiffness, fatigue or thermal validation is complete. Loaded movement, vehicle lifting and manufacturing remain unauthorized.
