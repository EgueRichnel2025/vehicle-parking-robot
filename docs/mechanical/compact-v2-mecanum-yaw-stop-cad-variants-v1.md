# Compact V2 — positive yaw-stop CAD section comparison V1

**Status:** `THREE_YAW_STOP_GEOMETRY_CANDIDATES_VALIDATED_STATIC_SENSITIVITY_COMPARED_NOT_SELECTED`  
**Baseline:** existing 4×2 mm positive yaw-stop concept V1.  
**Candidates:** independently regenerated 6×3 mm and 8×4 mm stop-dog sections.

## Purpose

The first stop concept used a 4×2 mm rectangular radial dog. The subsequent nominal torque sensitivity screen showed that the dog root section dominates the simplified bending proxy. This study creates two actual CAD alternatives, rather than changing only the analytical dimensions, then independently checks topology, stop engagement, the inherited motion scenario and selected vehicle-proxy clearances.

Each candidate is rebuilt from the validated two-row yaw-cartridge source scene. The original 4×2 mm scene is not edited. The fixed stop bosses move tangentially with the dog width to preserve a nominal 0.25 mm gap:

`boss offset = dog width / 2 + boss tangential size / 2 + nominal gap`

## Candidate geometry and CAD validation

| Candidate | Dog width × thickness | Boss tangential offset | Nominal dog prism volume* | Minimum stop AABB gap | First contact after start / end | Motion collisions | Start / end stops engaged |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4×2 baseline | 4 × 2 mm | 6.25 mm | 91.2 mm³ | 0.249982 mm | 0.911° / 0.908° | 0 | 8/8 / 8/8 |
| 6×3 | 6 × 3 mm | 7.25 mm | 205.2 mm³ (2.25×) | 0.249982 mm | 0.908° / 0.908° | 0 | 8/8 / 8/8 |
| 8×4 | 8 × 4 mm | 8.25 mm | 364.8 mm³ (4.00×) | 0.249997 mm | 0.905° / 0.905° | 0 | 8/8 / 8/8 |

*The dog prism volume is the isolated rectangular flag envelope (`11.4 × width × thickness`), not net added CAD volume. It excludes the collar intersection and is not a mass estimate.

For each candidate, the independent validator reopened the saved Blender scene and checked 16 modified bridge/spindle meshes for closed-manifold, single-component, positive-volume topology. It screened 2,896 flag-to-stop-pad pairs across all 181 integer frames, found no permitted-motion stop collision, and verified that all eight start and all eight end stops block 1° of prohibited overtravel. The selected Mecanum-drive and underbody AABB proxy sets remain clear: minimum gaps are 7.823303 mm and 3.000005 mm respectively for both variants.

These checks are saved-scene geometry and proxy-envelope checks. They do not prove continuous-time collision freedom, production tolerances or complete physical vehicle clearance.

## Nominal static section sensitivity

The same nominal rectangular-cantilever screen was applied to all three candidates at six hypothetical torques. At 10 Nm, the root bending proxies are:

| Candidate | Nominal root bending proxy | Reduction vs 4×2 |
|---|---:|---:|
| 4×2 baseline | 1,182.7 MPa | — |
| 6×3 | 350.4 MPa | 70,4 % |
| 8×4 | 147.8 MPa | 87,5 % |

The 8×4 section has the lowest nominal bending proxy, but its isolated dog-prism volume is four times the baseline. The 6×3 section reaches most of the nominal bending improvement with 2.25 times the baseline dog-prism volume. Neither volume ratio nor nominal stress alone establishes assembly mass, stiffness, material strength or impact capacity.

This model uses `F = T / r`, `M = F × (13.0 − 4.8 mm)` and `Z = thickness × width² / 6`. It excludes notch concentration, local three-dimensional contact, elastic contact redistribution, plasticity, material allowables, fatigue, temperature, fasteners and safety factors. The torque inputs are illustrative; no yaw-drive torque, inertia, speed or impact energy has been specified. The values are not FEA and are not pass/fail ratings.

## Design decision and unresolved inputs

**No candidate is selected.** The CAD variants establish that both larger dog sections can be integrated and pass the present geometry checks. Before choosing one, the design still needs a defined operating yaw range, yaw drive stall/limit torque, yaw inertia and maximum angular speed, stop energy or deceleration requirement, stop compliance/damping, material and heat treatment, allowable stresses, fatigue target, tolerances, temperature range and a physical attachment/manufacturing concept. The hard-stop load path through the dog, bridge and spindle then needs a properly bounded structural/contact analysis.

No impact capacity, structural release, loaded movement, vehicle lifting or manufacturing release is authorized.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_stop_cad_variants_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_stop_cad_variants_v1.py
python3 simulation/experiments/mechanical-design/compare_compact_v2_mecanum_yaw_stop_cad_variants_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_stop_cad_variants_v1.py
```

## Evidence

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_yaw_stop_cad_variants_v1.py`
- Independent variant validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_stop_cad_variants_v1.py`
- Static comparison: `simulation/experiments/mechanical-design/compare_compact_v2_mecanum_yaw_stop_cad_variants_v1.py`
- Test: `tests/test_compact_v2_mecanum_yaw_stop_cad_variants_v1.py`
- Comparison report / CSV: `simulation/results/compact_v2_mecanum_yaw_stop_cad_variant_comparison_v1.json` / `.csv`
- Candidate 6×3 scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_study_v1.blend`
- Candidate 8×4 scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_8x4_study_v1.blend`
- Candidate renders: `assets/renders/compact_v2_mecanum_yaw_positive_stops_variants_v1/positive_yaw_stops_6x3.png` and `.../positive_yaw_stops_8x4.png`
- Validation reports: `cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1_validation.json` and `...variant_8x4_study_v1_validation.json`
