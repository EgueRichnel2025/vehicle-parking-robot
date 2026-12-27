# Compact V2 Mecanum inboard retention-envelope screen V1

## Purpose

Measure the available internal wheel-space volume around the 144 candidate bolt axes on the inboard side of the drilled side plates. The earlier corridor screen verified only a small radius around the bolt passage. This audit expands the sampled annular envelope to compare potential washer/nut sizes and axial thicknesses.

This is a geometry-only sensitivity study. No screw, washer, nut or retention method is selected.

## Inputs and artefacts

- Source scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend
- Reference centres: simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv
- Audit: simulation/experiments/mechanical-design/audit_compact_v2_mecanum_inboard_retention_envelope_screen_v1.py
- Report: simulation/results/compact_v2_mecanum_inboard_retention_envelope_screen_v1.json
- Tests: tests/test_mecanum_inboard_retention_envelope_screen_v1.py

Reproduce from the repository root:

    blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_inboard_retention_envelope_screen_v1.py
    pytest -q tests/test_mecanum_inboard_retention_envelope_screen_v1.py
## Method

One combined world-space BVH is built for each of the eight wheel assemblies, containing 55 internal mesh obstacles: 18 standoffs, 18 cartridges, nine rollers, nine replacement axle pins and one hub sleeve.

For every one of the 144 candidate axes, rays start 0.2 mm inboard of the side plate and sample the annular region around the 3.2 mm clearance passage. The sampled annulus starts at radius1.8 mm (3.6 mm illustrative inner diameter) and extends to the tested outer radius. Radial spacing is0.25 mm with32 angular samples per ring. Each ray checks the first internal obstacle up to5 mm inward.

An envelope passes a site only if every sampled annular point has free axial distance at least equal to its illustrative thickness plus a0.2 mm safety gap.

## Results

| Outer envelope diameter | Axial thickness | Sites passing | Interfaces with all nine passing | Minimum first-obstacle distance |
|---:|---:|---:|---:|---:|
| 7 mm | 2.5 mm | 144 / 144 | 16 / 16 | 5.000 mm |
| 8 mm | 2.5 mm | 144 / 144 | 16 / 16 | 5.000 mm |
| 10 mm | 2.5 mm | 144 / 144 | 16 / 16 | 3.943 mm |

All seven tested diameters (4 to10 mm) pass all six tested thicknesses (0.5 to2.5 mm) at all144 sites in this sampled envelope screen. The10 mm diameter case is the limiting case, with a minimum detected first-obstacle distance of3.943 mm; it still exceeds the2.7 mm required depth for a2.5 mm envelope plus the0.2 mm safety gap.

The seven millimetre /2.5 mm case retains at least5 mm sampled axial clearance at every site. It is a useful nominal envelope for constructing a geometric nut proxy, not a selected part.
## Interpretation and limitations

The test treats a circular annulus as the conservative outer envelope of a washer or hexagonal nut. It does not model flats, chamfers, wrench engagement, a real washer face, central thread geometry or installation motion.

The sample rays are discrete. They do not prove continuous swept-volume clearance, a tolerance stack or deflection under load. The inner surface of the plate is the assumed seating plane; the actual bearing footprint is checked separately by the inboard seat-support audit.

No fastener family, thread, material, preload, torque, joint capacity, cap stiffness or carrier load path is selected or validated. Bearings and axle-pin axial retention remain open. Structural and manufacturing release are not authorized.

## Next gate

Build a separate, replaceable nut-envelope proxy at the seven millimetre outer envelope,3.6 mm central opening and2.5 mm thickness. Reopen the resulting scene, validate topology and seat contact, and collision-check all144 envelopes against the internal wheel components before considering a real retention standard.
