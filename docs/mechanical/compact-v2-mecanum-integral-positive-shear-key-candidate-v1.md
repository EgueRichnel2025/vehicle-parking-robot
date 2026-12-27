# Compact V2 — Mecanum integral positive shear-key candidate V1

**Status:** built and independently reopened geometry candidate only. No strength or release approval.

## Purpose

The preceding load-transfer comparison identified friction-only clamp resistance as sensitive to unknown preload, surface friction and effective friction radius. V4 also had 0.10 mm radial M3 shank clearance, so the screws were not initial positive shear keys. This study adds an integral geometric shear-transfer concept between each Mecanum reinforcement monoblock and its side plate while retaining the existing nine M3 fasteners for stack closure.

The original V4 scene is unchanged. V1 is saved as a separate Blender scene.

## Candidate architecture

Each of the 16 wheel-side interfaces now has nine integral rectangular tongues on the monoblock and nine matching shallow mortises in the side plate, for **144 tongues and 144 mortises** total.

| Feature | Dimension |
|---|---:|
| Key pitch radius | 35.0 mm |
| Key radial length | 5.0 mm |
| Key tangential width | 3.0 mm |
| Key projection into side plate | 1.0 mm |
| Key root overlap into monoblock | 0.10 mm |
| Mortise radial length | 5.3 mm |
| Mortise tangential width | 3.3 mm |
| Mortise side clearance | 0.15 mm per side |
| Mortise depth | 1.20 mm |
| Clearance beyond key tip at mortise floor | 0.20 mm |
| Side-plate thickness | 3.0 mm |
| Residual side-plate floor | **1.80 mm** |

Key centres are derived from the exact polar angle of the existing M3 fastener centres and moved radially outward to 35 mm. This preserves the nine-site angular pattern while placing the keys outside the M3 head counterbores.

The key is fused into the monoblock with an exact Boolean union. The matching oversize pocket is removed from the side plate with an exact Boolean difference. The separate source meshes remain closed, single-component solids after the operations.

## Placement screening

The placement gate was refined to test the **actual mating-face plane**, not merely the presence of material somewhere through the part thickness. A larger 6 × 4 mm key proposal was rejected because its expanded mortise footprint crossed areas without a backing face. The retained 5 × 3 mm key and 5.3 × 3.3 mm mortise both pass on all 16 interfaces.

For every site, the build samples:
- 77 points across the monoblock tongue root footprint;
- 96 points across the expanded side-plate mortise footprint.

The ray-cast starts just outside the true contact plane and only searches 0.15 mm into the corresponding solid. Sample spacing is 0.5 mm. This is a geometry screen, not physical metrology.

| Clearance / ligament | Minimum across the 16 interfaces |
|---|---:|
| Mortise edge to nearest M3 counterbore edge | 2.852 mm |
| Conservative outer radial ligament to plate rim | 5.578 mm |
| Conservative inner radial ligament to central bore | 12.778 mm |

All mortise footprints are backed by the plate face, all tongue roots are backed by the monoblock face, and all 144 sites pass the counterbore and radial-ligament screens.

## Independent reopen validation

The saved candidate was reopened in a separate Blender process. The independent validator confirms:

- 16 monoblocks and 16 side plates are present;
- all 144 fastener envelopes and 144 captive-nut envelopes remain in the scene;
- every modified monoblock and plate is one connected closed manifold with no boundary or non-manifold edges and positive signed volume;
- 144 tongue-tip rays reach the expected 1.0 mm projection;
- 144 mortise-floor rays reach the expected 1.2 mm depth, leaving the nominal 0.2 mm floor clearance below the tongue tip.

The actual ray distances agree with their nominal targets to within approximately 0.000001 mm in the saved CAD mesh. This is numerical geometric consistency, not a manufacturing tolerance.

## Geometric load-path interpretation

The tongues provide a positive geometric feature for in-plane torque transfer after the 0.15 mm side clearance is taken up. They do not create zero-backlash contact at the nominal unloaded position. The nine keys are not assumed to share load equally; fit variation and compliance can cause one or a subset of keys to engage first.

The nominal projected bearing flank area is 5.0 mm² per key (5 mm radial length × 1 mm engagement depth), or 45 mm² across nine keys on one loaded flank per interface if all nine shared uniformly. This is geometric area only and is not used as an allowable or capacity.

## Not yet validated

- Key flank bearing/crushing, key shear or local root bending.
- Monoblock stress concentration around the integrated key roots.
- Side-plate mortise bearing, tear-out, net-section strength or bending.
- Adequacy of the 1.8 mm residual plate floor for the selected material and manufacturing process.
- Unequal key engagement, fit tolerance, backlash impact, fatigue, fretting or wear.
- Combined wheel torque, vertical wheel reaction, lateral force, prying or dynamic loads.
- Material, manufacturing process, surface finish, preload, fastener grade or torque limit.

No friction capacity is credited. No structural release, manufacturing release or loaded operation is authorized.

## Artefacts and reproduction

- Source scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_outboard_drive_threaded_captive_nut_candidate_v4.blend`
- Candidate scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend`
- Builder: `simulation/experiments/mechanical-design/build_compact_v2_mecanum_integral_positive_shear_key_candidate_v1.py`
- Build report: `simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_integral_positive_shear_key_candidate_v1.py`
- Validation report: `simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json`
- Tests: `tests/test_mecanum_integral_positive_shear_key_candidate_v1.py`

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_integral_positive_shear_key_candidate_v1.py
blender -b -t 2 --python simulation/experiments/mechanical-design/validate_compact_v2_mecanum_integral_positive_shear_key_candidate_v1.py
python3 -m pytest -q tests/test_mecanum_integral_positive_shear_key_candidate_v1.py
```
