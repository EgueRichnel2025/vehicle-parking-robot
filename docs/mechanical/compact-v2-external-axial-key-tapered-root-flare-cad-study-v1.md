# Compact V2 — tapered tongue-root flare CAD study V1

**Status:** separate V3-derived CAD concept with independent reopen validation. It is not a replacement for the V3 baseline and is not released for manufacturing or loaded operation.

## What changed from the V3 base scene

The study adds eight four-sided tapered root flares, one at the cheek-side root of each upper/lower tongue. Each flare transitions from a **5.0 × 3.0 mm** footprint at the cheek face to the existing **4.0 × 2.0 mm** tongue body over approximately 0.55 mm including the 0.05 mm Boolean overlap into the cheek. The intended taper is approximately 45 degrees in both plan directions; it is a faceted rectangular frustum, not a circular fillet.

The upper monolithic cap and lower cap receive matching enlarged entry reliefs at the lower mouth of each mortise. Each relief is **5.4 × 3.4 mm** and extends from 0.05 mm below the cap underside to 0.05 mm above the flare transition. The original upper mortise body and Ø12 mm M6 headwells are retained.

## Geometric results

| Check | Result |
|---|---:|
| Integrated root flares | 8 |
| Matching lower entry reliefs | 8 |
| Web between neighbouring X-station reliefs | 0.60 mm |
| Vertical gap from entry-relief top to M6 headwell start | 0.95 mm |
| Upper mortise/headwell land (unchanged nominal value) | 0.5215 mm |
| Cheek-to-upper/lower-cap exact intersection | 0 mm³ for all four pairs |
| M6 shaft/head/nut proxy intersections with upper cap | 0 mm³ for all 12 proxies |
| Structural solid topology | 4 closed, single-component, positive-volume solids |
| Discrete telescope checks | 160 exact pairs, 0 collisions across 5 frames |

The independent validator reopens the saved `.blend` and repeats the topology, Boolean intersection, fastener and moving-stage checks. The saved-scene hash also matches the builder report.

## Interpretation

This scene demonstrates that a 0.5 mm tapered root flare and its matching lower mortise-entry relief can be represented as a closed CAD assembly without the tested exact intersections. It also shows that the lower relief leaves a narrow **0.60 mm** web between the two X-station mortises and **0.95 mm** axial separation to the headwell start. Those are geometric dimensions only; the cap web has not been strength-qualified.

The earlier fixed-load section-sizing screen estimated reduced nominal section demands for a larger root footprint, but it held the original reaction vectors fixed. The flare changes stiffness, so the load distribution must be recomputed before interpreting any stress benefit. A local FEA or validated structural calculation is still unavailable on the target machine.

## Limitations and release state

- The transition has sharp edges; no root fillet radius or stress-concentration factor is modelled.
- The wider relief removes cap material. A positive web does not establish adequate strength, stiffness, fatigue resistance or manufacturing robustness.
- Load redistribution from the modified geometry is not recalculated.
- The discrete collision checks cover five saved telescope frames and two selected moving-stage proxies. They do not prove continuous collision freedom, yaw clearance or full vehicle-envelope clearance.
- Existing simplified M6 head/shaft/nut proxies remain unchanged; the actual fastener and tool are not qualified.
- Material, tolerances, surface finish, machining strategy and inspection plan are not selected.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## Evidence

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend`
- Render: `assets/renders/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1/tapered_root_flare.png`
- Builder report: `cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.py`
- Independent validation: `cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1_validation.json`
- Tests: `tests/test_compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.py`
- Sizing sensitivity: `compact-v2-external-axial-key-v3-tapered-root-flare-sizing-screen-v1.md`
