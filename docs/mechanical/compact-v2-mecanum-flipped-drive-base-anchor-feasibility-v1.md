# Compact V2 Mecanum flipped-drive / base-anchor feasibility screen V1

## Purpose

This screen tested whether the existing through-fastener locations could be reversed so the screw head and driver approach from the vehicle-outboard side, with a blind threaded anchor formed directly in the actual Compact V2 base CAD.

The screen was performed before developing the captive-nut candidate. It establishes that outboard head access is geometrically attractive, but a uniform blind anchor in the base is not supported at all144 locations.

## Candidate envelope used for the screen

| Parameter | Illustrative value |
|---|---:|
| Side-plate counterbore | Ø8.4 ×0.75 mm deep |
| Residual side-plate floor | 2.25 mm |
| Outboard head | Ø8.0 ×1.0 mm |
| Head projection | 0.25 mm |
| Hypothetical driver bit | 2.8 mm across flats |
| Outboard bit corridor | 15 mm |
| Base anchor depth target | 8 mm nominal |

The screen replaces the old inboard nut and bolt proxies conceptually, without modifying the saved source scene.

## Method

- 144 attachment positions across16 interfaces.
- 13 driver-bit rays per site: one centre ray and12 around the hypothetical bit circumscribed radius.
- Driver rays are cast15 mm vehicle-outboard from the side-plate face.
- A cylindrical Ø8×1 mm outboard head envelope is checked by BVH overlap against the nine rollers on the matching wheel.
- A centreline ray is cast from the cap inboard face through the actual base CAD mesh. It records the first base hit and the far-side exit to screen for an8 mm nominal path inside the base.

This is a geometry-only screen. A ray passing through base material does not establish a tapped hole, material, effective thread engagement or joint capacity.

## Results

| Check | Result |
|---|---:|
| Fastening sites screened | 144 |
| Driver-bit corridor ray samples | 1,872 |
| Driver-bit ray hits | 0 |
| Outboard heads clear of roller surfaces | 144 / 144 |
| Outboard head/roller intersections | 0 |
| Sites with a base intersection | 46 / 144 |
| Sites with at least8 mm nominal base path | 46 / 144 |

The outboard head/driver arrangement passes the sampled access and roller checks at all sites. The base itself only provides the chosen8 mm path at46 locations. The site-by-site distribution is preserved in the JSON report.

## Decision

A base-integrated blind anchor is not a uniform architecture for all144 sites without modifying the chassis. The more uniform follow-on concept is the outboard-drive / inboard captive-nut arrangement, in which a custom hex insert is held in the existing monoblock/cap stack rather than depending on local base depth.

No fastener standard, thread, base material, thread engagement, preload, torque, joint capacity, structural release or manufacturing release is selected or authorized.

## Artefacts

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_flipped_drive_and_base_anchor_feasibility_v1.py`
- Report: `simulation/results/compact_v2_mecanum_flipped_drive_and_base_anchor_feasibility_v1.json`
- Tests: `tests/test_mecanum_flipped_drive_base_anchor_feasibility_v1.py`

Reproduce:

    blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_flipped_drive_and_base_anchor_feasibility_v1.py
    pytest -q tests/test_mecanum_flipped_drive_base_anchor_feasibility_v1.py
