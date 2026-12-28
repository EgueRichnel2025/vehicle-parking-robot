# Compact V2 — Mecanum shear-key root-fillet candidate V2

**Status:** independently reopened and geometry-validated candidate only. No stress-capacity, fatigue, manufacturing or structural release is established.

## Purpose

The V1 positive shear-key candidate uses rectangular integral tongues. Its tongue-to-monoblock transitions have sharp root edges. This V2 explores a rounded root geometry while retaining the V1 key pitch, nominal key section, projection and main mortise. Because a root fillet expands the tongue footprint near the mating plane, the V2 side-plate mortises also receive a shallow enlarged entry relief. The V1 scene remains unchanged and is the source for this separate V2 candidate.

## Geometry changes

| Feature | V1 baseline | V2 candidate |
|---|---:|---:|
| Integral keys per interface | 9 | 9 |
| Interfaces | 16 | 16 |
| Key section (radial × tangential) | 5.0 × 3.0 mm | 5.0 × 3.0 mm |
| Key projection | 1.0 mm | 1.0 mm |
| Root transition | sharp rectangular edge | R0.25 mm, 4 bevel segments |
| Main mortise section | 5.3 × 3.3 mm | 5.3 × 3.3 mm retained |
| Main mortise depth | 1.2 mm | 1.2 mm retained |
| Main mortise side clearance | 0.15 mm per side | 0.15 mm per side below the entry relief |
| Entry relief | none | 5.8 × 3.8 mm, 0.25 mm deep |

The 0.25 mm entry-relief enlargement per side accommodates the nominal R0.25 mm root envelope while preserving the original 0.15 mm side clearance around the key. The enlarged mouth is a clearance feature; it is not credited as a bearing or strength surface. The main mortise remains 1.2 mm deep, leaving a nominal 1.8 mm floor in the 3.0 mm side plate. The 0.25 mm-deep entry relief alone leaves 2.75 mm of floor.

## CAD construction and local geometry screens

- A BMesh edge bevel was applied only to the split perimeter edges at each key-root interface plane. Each of the 144 key roots had 8 selected perimeter segments, giving 72 beveled edges per interface.
- The root bevel uses a 0.25 mm offset and 4 segments. Its nominal added monoblock volume was 2.173904 mm³ per interface in this scene.
- Nine shallow reliefs were cut into each mating side plate using a Boolean difference. The original V1 main mortises remain below these reliefs.
- The enlarged entry-relief ring was checked against the actual V1 mating-face geometry using a 0.5 mm sample grid. All 360 ring samples per interface passed.
- Conservative geometry screens on the enlarged entry footprint gave a minimum 2.6018 mm counterbore-edge gap, 5.2330 mm outer radial ligament and 12.4330 mm inner radial ligament.
- All 16 monoblocks and 16 side plates remained closed, single-component manifold meshes with no boundary or non-manifold edges and positive signed volume.

These are geometry-envelope checks. They do not prove that the surface has no self-intersection, that the fillet is manufacturable with a particular process, or that its local stress concentration is reduced by a specified factor.

## Independent reopen validation

The V2 `.blend` scene was saved, reopened independently in Blender 5.2.6, and checked against the build report. The independent validator passed all of the following:

| Check | Verified |
|---|---:|
| Root-fillet flank rays | 144 / 144 |
| Preserved tongue-tip projection rays | 144 / 144 |
| Preserved main-mortise floor rays | 144 / 144 |
| Shallow entry-relief floor rays | 144 / 144 |
| Fastener envelopes preserved | 144 |
| Captive-nut envelopes preserved | 144 |
| Monoblocks and side plates | 16 + 16 closed single-component meshes |

The ray checks use representative local sections: the root-fillet flank probe is cast 0.05 mm from the mating plane; the main mortise floor probe is expected at 1.25 mm including its 0.05 mm start offset; and the shallow entry-relief floor probe is expected at 0.30 mm including the same start offset.

## Important limitations

- R0.25 mm is an analyst-selected geometry sensitivity point, not a qualified radius, tolerance or design standard.
- No stress concentration factor has been calculated. The geometry has not been analyzed with local finite-element/contact methods.
- No monoblock or side-plate alloy, temper, certified yield value, bearing allowable or fatigue curve has been identified.
- The 0.15 mm nominal mortise side clearance, actual manufacturing tolerance stack, surface finish, assembly sequence and number of initially engaged keys remain unqualified.
- No verified Mecanum wheel torque ceiling, transient load envelope, measured reaction load or validated load-sharing distribution is available.
- No structural strength, fatigue life, joint capacity, manufacturing feasibility, structural release or loaded-operation authorization is provided.

Before the radius can be accepted, the actual part material and production route must be fixed, and the root geometry must be assessed with a defensible load path, contact conditions, tolerances and mesh-converged local stress analysis. The result must then be correlated with suitable tests.

## Reproduction and artefacts

- Source CAD scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend`
- V2 CAD scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v2.blend`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_shear_key_root_fillet_candidate_v2.py`
- Build report: `simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v2.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_shear_key_root_fillet_candidate_v2.py`
- Validation report: `simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v2_validation.json`
- Tests: `tests/test_mecanum_shear_key_root_fillet_candidate_v2.py`

```bash
/snap/bin/blender -b --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_shear_key_root_fillet_candidate_v2.py
/snap/bin/blender -b --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_shear_key_root_fillet_candidate_v2.py
python3 -m pytest -q tests/test_mecanum_shear_key_root_fillet_candidate_v2.py
```
