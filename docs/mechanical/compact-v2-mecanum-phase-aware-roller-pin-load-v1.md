# Compact V2 — phase-aware roller-to-pin load screen V1

**Date:** 30 December 2026  
**Status:** `PHASE_AWARE_STATIC_ROLLER_PIN_LOAD_SCREEN_NOT_STRUCTURAL_VALIDATION`  
**Decision:** the phase-resolved contact screen supports the conservative single-roller load case for most sampled wheel phases. The current V3 pin beam demand is approximately 150 MPa for the uniform-load idealization and 275.8 MPa for the concentrated-midspan bound at the provisional front wheel reaction. Neither result is a material-capacity approval.

## 1. Purpose and traceability

This audit connects:

1. the MuJoCo static roller-ground-contact report, with 324 phase / handedness / front-rear load scenarios; and
2. the physical-load-path inventory of the current Compact V2 V3 Blender scene.

The two source reports carry the same Blender scene SHA-256:

`d1ee8906d981695faadfc6cad96107f2a6bf160d9bb8a2bc2393d4c3b25233d2`

The contact report's derived roller-mesh SHA-256 is also retained in the generated report. The scene itself is not modified by this audit.

This closes a traceability gap: roller loads are taken from the phase-resolved contact results rather than from an assumed equal split across nine rollers, and pin geometry comes from the current V3 load-path inventory rather than the older narrowed-wheel geometry report.

## 2. Phase-resolved contact result

The contact screen covers the 0–40° periodic sector in 0.5° increments, both LEFT and RIGHT roller handednesses, and the provisional front and rear wheel reactions.

| Contact distribution | Cases | Interpretation |
|---|---:|---|
| One active roller | 320 / 324 | A single roller carries essentially the full wheel normal reaction. |
| Two active rollers | 4 / 324 | Symmetric handoff at approximately 10°; adjacent rollers share the reaction at approximately 50/50. |
| More than two active rollers | 0 | Not observed in this rigid static proxy. |

All 324 source cases pass the source script's numerical vertical-equilibrium screen. This does not make the contact model a physical contact test: the rollers and support remain rigid proxies, and friction, compliance, actual inertia and physical wheel loads are not calibrated.

**Engineering implication:** the one-roller load case is not an arbitrary worst-case assumption in this model. It is the dominant sampled phase state. A nine-way equal load split is not supported by these results.

## 3. Current V3 pin and support geometry

The load-path inventory of the current scene gives:

| Quantity | Current V3 scene |
|---|---:|
| Roller axle-pin diameter | 7.8885 mm |
| Roller bore diameter | 8.0885 mm |
| Roller axial load span | 25.9932 mm |
| Inboard support-centre span | 28.4932 mm |
| Support cartridges per roller | 2 |
| Cartridge outer diameter × axial width | 12 × 2 mm |
| Nominal pin overhang beyond support centres | 1.0 mm per side |

The two cartridge objects are solid packaging envelopes, not selected rolling-element bearings or bushings. Their fit, race geometry, retention, lubrication, rating and life are unknown. Pin axial retention is not defined.

### Revision warning

`compact-v2-mecanum-roller-pin-bending-screen-v1.md` is an earlier study of a 3.0 mm pin over a 47.718 mm support span and must not be used as the current V3 geometry basis. The physical-load-path V1 report and this phase-aware audit use the current V3 values above. The earlier report remains in the repository as historical evidence, not as a current pin specification.

## 4. Beam sensitivity results

Each active roller's normal reaction is applied to its own pin. The audit models two limiting load shapes over the roller axial span:

- **Uniform case:** the roller reaction is uniformly distributed over the full 25.9932 mm roller span.
- **Concentrated bound:** the entire roller reaction is applied at pin midspan.

The pin is idealized as a simply supported circular beam between the two inboard cartridge support centres. Each cartridge receives one half of the roller reaction in the symmetric support model.

The table shows the maximum front and rear demands across all sampled phases for each dynamic sensitivity multiplier.

| Dynamic multiplier | Front load per pin | Front reaction per cartridge | Front bending stress, uniform | Front bending stress, point bound | Rear bending stress, uniform | Rear bending stress, point bound |
|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | 1,865.96 N | 932.98 N | 150.0 MPa | 275.8 MPa | 100.0 MPa | 183.9 MPa |
| 1.5 | 2,798.94 N | 1,399.47 N | 225.0 MPa | 413.7 MPa | 150.0 MPa | 275.8 MPa |
| 2.0 | 3,731.92 N | 1,865.96 N | 300.0 MPa | 551.6 MPa | 200.0 MPa | 367.7 MPa |

The 150 MPa value is an illustrative comparison threshold already used in earlier screening; it is **not** a selected material allowable. The elastic modulus of 200 GPa is also a steel-like scenario input, not a material selection. The current front uniform-load result sits at approximately that illustrative threshold by construction; the point-load bound is substantially higher.

At the approximately 50/50 roller handoff, each of two rollers carries about half the wheel reaction. That lowers each individual pin's beam demand for that isolated phase, but it does not change the governing one-roller phases elsewhere in the sampled cycle.

## 5. Reproduction

From the repository root, using the MuJoCo environment:

```bash
python3 simulation/experiments/mobility/audit_compact_v2_mecanum_phase_aware_roller_pin_load_v1.py
python3 -m pytest -q tests/test_mecanum_phase_aware_roller_pin_load_v1.py
```

Inputs:
- `simulation/results/compact_v2_mecanum_roller_ground_contact_v1.json`
- `simulation/results/compact_v2_mecanum_physical_load_path_v1.json`
- `src/simulation/mecanum_roller_pin.py`

Outputs:
- `simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.json`
- `simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.csv`

The builder rejects mismatched scene hashes, changed source scenes, mismatched roller spans, inconsistent active-roller indices, failed equilibrium cases and normal-load values that do not match the existing provisional wheel-load basis.

## 6. Limits and decision

This remains a sensitivity screen, not a structural qualification. It does not establish:

- measured front/rear wheel reactions or a validated vehicle mass / centre of gravity;
- real roller sharing under elastic deformation, clearance, wear or floor compliance;
- a validated contact-patch pressure or tangential traction force;
- bearing or bushing capacity, fit, preload, life, lubrication or sealing;
- pin/standoff/carrier attachment strength or axial retention;
- local stress concentrations, pin fatigue, impact spectrum or nonlinear contact;
- material allowables, FEA convergence, proof testing or physical correlation.

The current V3 support layout is therefore **not released**. `ROB-02` remains `BLOCKED`; no loaded movement, lifting operation, pin or bearing selection, or manufacturing release is authorized by this audit.

The next mechanical closure work must define the actual bearing/bushing and its retention, close the cartridge-to-carrier load path, obtain measured wheel reactions and material data, then perform a contact-informed structural analysis and correlate it with an instrumented test.
