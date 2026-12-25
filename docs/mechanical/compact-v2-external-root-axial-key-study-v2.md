# Compact V2 — external root axial-key packaging V2 (Z = −1 mm)

**Status:** geometry-only alternate. Independent sampled-state telescope clearance passes; structural capacity and manufacturing release remain open.

## Change from V1

The V1 external axial-key pockets were centred at Z = 0 mm. That left 1.024 mm between the top pocket edge and the inner top face of the 40 × 12 mm root guide channel, versus 3.040 mm below. A vertical-position sweep found that centring the 8 mm pocket at Z = −1.008 mm would equalize the two remaining channel ligaments at 2.032 mm each.

V2 uses a rounded **Z = −1.0 mm** pocket/key centre. This gives:

| Feature | V1, Z = 0 | V2, Z = −1 |
|---|---:|---:|
| Top ligament to guide channel | 1.024 mm | 2.024 mm |
| Bottom ligament to guide channel | 3.040 mm | 2.040 mm |
| Minimum remaining ligament | 1.024 mm | 2.024 mm |
| Improvement in minimum ligament | — | 1.98× |

The analytical equal-ligament optimum is −1.008 mm, so the rounded −1 mm candidate is within 0.008 mm of that theoretical position for this proxy.

## Geometry retained

The key and pocket plan dimensions are unchanged from V1:

- 4 lugs, two per external cheek at root-local X = 112 and 130 mm;
- key size 7.4 × 4.5 × 7.4 mm;
- pocket cutter envelope 8 × 3.8 × 8 mm, with 3.5 mm embed in the side web and 0.3 mm external breakout;
- residual proxy side web 3.304 mm;
- key inner edge to guide channel 3.512 mm;
- same external clamp package and support interfaces.

Only the vertical location of the key/pocket pair changes to Z = −1 mm. The new scene is built independently from the original external root-clamp scene; V1 remains unchanged for comparison.

## Independent validation

The V2 scene is reopened by a separate validator. It confirms the saved scene hash, four key/pocket interfaces, closed single-component positive-volume beam/cheek meshes, no key-to-beam solid overlap and no vertical M5 through-bolts in the sliding passage.

The exact Boolean clearance screen compares the 20 clamp meshes and the modified beam to Stage 1 and Stage 2 at frames 1, 61, 121, 181 and 241:

- 210 exact Boolean pairs;
- 42 tested pairs per frame;
- zero intersections at all five sampled states.

This is a discrete packaging screen. It is not continuous swept collision detection or dynamic yaw validation.

## What remains unverified

The 2.024 mm minimum ligament is a geometric result in the Blender proxy, not a strength allowable. The residual side web, key/pocket faces, stress concentrations, block shear, local bending, fatigue, and clamp-to-support-bridge joints have not been qualified. The prior elastic key-group screen assumes equal key stiffness and full contact; clearance and contact sequencing may concentrate load on fewer keys. All cable loads remain hypothetical.

No loaded motion, vehicle lifting, structural release or manufacturing release is authorized.

## Evidence

- Position sweep: `simulation/experiments/mechanical-design/screen_compact_v2_external_root_axial_key_vertical_position_v1.py`
- Position report: `simulation/results/compact_v2_external_root_axial_key_vertical_position_v1.json`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_external_root_axial_key_study_v2.py`
- Validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_root_axial_key_study_v2.py`
- Build report: `cad/reports/robot/compact_v2_external_root_axial_key_study_v2.json`
- Validation report: `cad/reports/robot/compact_v2_external_root_axial_key_study_v2_validation.json`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_root_axial_key_study_v2.blend`
- Render: `assets/renders/compact_v2_external_root_axial_key_study_v2/external_root_axial_keys.png`
- Tests: `tests/test_compact_v2_external_root_axial_key_study_v2.py`
