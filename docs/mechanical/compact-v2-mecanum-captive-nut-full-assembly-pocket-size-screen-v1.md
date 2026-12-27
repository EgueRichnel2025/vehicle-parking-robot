# Compact V2 — full-assembly captive-nut pocket-size screen V1

**Status:** all tested variants pass connected/watertight topology on 16/16 monoblocks; geometric comparison only. No pocket size is selected for manufacture.

## Purpose

The current captive-nut candidate uses a 5.5 mm AF pocket around a 5.3 mm AF nut. Its idealized rigid-hex model permits approximately 7.98 degrees of total bidirectional angular backlash. This screen compares smaller pockets to reduce that clearance while checking that the existing nine-site pattern does not split any of the 16 reinforcement monoblocks.

Unlike the earlier representative-interface study, this script reopens the same source scene and applies exact Boolean Difference cuts to all 16 monoblocks for every pocket size.

## Inputs and artefacts

- Source geometry: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend`
- Fastener locations: `simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv`
- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_captive_nut_full_assembly_pocket_size_v1.py`
- Report: `simulation/results/compact_v2_mecanum_captive_nut_full_assembly_pocket_size_screen_v1.json`
- Tests: `tests/test_mecanum_captive_nut_full_assembly_pocket_size_v1.py`

Reproduce the Blender screen from the repository root:

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/screen_compact_v2_mecanum_captive_nut_full_assembly_pocket_size_v1.py
pytest -q tests/test_mecanum_captive_nut_full_assembly_pocket_size_v1.py
```

## Results

All four pocket sizes preserve one connected, watertight, positive-volume monoblock on all 16 interfaces (144 captive-nut locations per variant).

| Pocket AF | Nut AF | Total AF clearance | Per-flat clearance | Ideal total angular backlash | Monoblocks passing |
|---:|---:|---:|---:|---:|---:|
| 5.35 mm | 5.30 mm | 0.05 mm | 0.025 mm | 1.90° | 16/16 |
| 5.40 mm | 5.30 mm | 0.10 mm | 0.050 mm | 3.86° | 16/16 |
| 5.45 mm | 5.30 mm | 0.15 mm | 0.075 mm | 5.88° | 16/16 |
| 5.50 mm | 5.30 mm | 0.20 mm | 0.100 mm | 7.98° | 16/16 |

The 5.50 mm row reproduces the current candidate pocket. The 5.40 mm pocket cuts the idealized angular backlash to less than half the 5.50 mm value while maintaining connected topology across all 16 monoblocks. The 5.35 mm pocket has the smallest nominal backlash in this sweep, but leaves only 0.025 mm nominal clearance per flat.

The minimum monoblock signed volumes also increase as the pocket becomes smaller, as expected from removing less material. These are volume comparisons, not stiffness or strength results.

## Ideal hex backlash model

The model assumes aligned, rigid, sharp regular hexagons. The captive-nut circumradius is `R = AF_nut / sqrt(3)`. At first contact after rotation `theta`, the nut support distance along a pocket-flat normal equals the pocket apothem:

`AF_pocket / 2 = R * cos(30 degrees - theta)`

The solution estimates free angular motion up to first wall contact. It does not model actual contact patch formation, local stress, elastic deformation, surface finish, corner radii, chamfers, burrs or wear.

## Interpretation

- **5.40 mm AF is a useful follow-on geometry candidate**, not a selected design. It provides a meaningful reduction in idealized free rotation while leaving more nominal AF clearance than the 5.35 mm alternative.
- **5.35 mm AF remains a tight-fit boundary case.** Its 0.025 mm clearance per flat may be sensitive to manufacturing variation and surface condition; this screen does not assign tolerances.
- The current 5.50 mm pocket remains the independently reopened candidate already validated for the full assembly. This screen does not overwrite that candidate scene.
- All variants preserve one connected watertight monoblock. This proves only the tested Boolean topology, not load capacity.

## Next gate and limitations

Before changing the candidate scene, define the real nut geometry, corner radii/chamfers, manufacturing process, dimensional tolerance and inspection method. Then run the axial/AF tolerance chain for each shortlisted size and validate assembly fit with the production-intent nut geometry.

No material, anti-rotation torque demand, preload, contact pressure, local bearing capacity, stress concentration, fatigue life, structural release or manufacturing release is included. A connected monoblock is not necessarily structurally adequate. The 5.40 mm size must not be substituted into the vehicle assembly until the full captive-nut, fastener, cap and side-plate candidate is rebuilt and independently reopened and validated.
