# Compact V2 — Mecanum integral shear-key torque-demand screen V1

**Status:** idealized per-key load-demand sensitivity only. No material strength, key capacity or release is established.

## Purpose and traceable input

This screen follows the independently validated V1 positive-key CAD candidate. Each of the 16 wheel-side interfaces contains nine integral keys, each with a 35 mm pitch radius, 5 × 3 mm root section and 1 mm projection into its matching side-plate mortise.

The torque input is **3.854965 N·m**, the maximum simulated wheel-output torque in the existing nominal closed-loop mission. It is not a rated or stall torque, configured ceiling or verified upper bound; no wheel-output torque limit is configured. The calculation repeats that input at 1.0×, 1.5× and 2.0× as scenario axes.

## Engagement scenarios

The key/mortise fit has 0.15 mm clearance per side. Therefore all nine keys are not guaranteed to contact at the same time. Rather than claiming equal engagement, the screen evaluates four idealized cases: one, two, four or all nine keys sharing the torque equally within that case.

For each case:

```text
T = n_engaged · F_key · r_key
F_key = T / (n_engaged · r_key)
```

At 3.855 N·m, this gives approximately:

| Assumed engaged keys | Tangential force per key | Average projected flank pressure |
|---:|---:|---:|
| 1 | 110.14 N | 22.03 MPa |
| 2 | 55.07 N | 11.01 MPa |
| 4 | 27.54 N | 5.51 MPa |
| 9 | 12.24 N | 2.45 MPa |

At the 2.0× torque scenario (7.710 N·m), the one-key case reaches **220.28 N per key** and **44.06 MPa average projected flank pressure**. The nine-key equal-share case is 24.48 N per key and 4.90 MPa average projected flank pressure.

These figures are demand estimates under the stated equal-share scenarios, not material allowables or evidence that the keys actually share in those proportions.

## Section-demand proxies

The geometry provides:
- projected flank area: `5 mm radial length × 1 mm engagement = 5 mm²`;
- root direct-shear area: `5 mm × 3 mm = 15 mm²`;
- rectangular root section modulus for the assumed tangential bending direction: `5 × 3² / 6 = 7.5 mm³`;
- resultant force offset: half the engagement depth, or 0.5 mm.

The script reports average flank pressure, average direct root shear and a simple cantilever root-bending proxy using these dimensions. At the 2.0× one-key case, the two root proxies are both approximately **14.69 MPa**. They are nominal section averages from a simplified rectangular model; they exclude fillets, local stress concentration, nonuniform contact, plate/monoblock compliance and edge loading.

## Engineering interpretation

The screen makes the load-sharing dependency explicit. If clearance/tolerance variation causes only one key to engage initially, its demand is nine times the equal-share-per-key value for nine engaged keys. Multiple keys may engage as the assembly deforms, but the current model does not solve that contact sequence or load redistribution.

## Exclusions and release status

- No verified motor/reducer torque ceiling, stall torque or dynamic upper-bound load is available.
- No translation force, vertical wheel reaction, lateral load, bending, prying or combined interface load is included.
- No contact finite-element model, local flank pressure distribution or nonlinear fit/contact analysis is included.
- No material, yield/fatigue allowable, wear limit, safety factor, duty cycle or thermal/environmental condition is selected.
- No friction transfer is credited and no fastener preload is selected.
- No key bearing capacity, root strength, side-plate strength, joint strength, structural release, manufacturing release or loaded operation is authorized.

## Reproduction and artefacts

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_integral_shear_key_load_demand_v1.py`
- Report: `simulation/results/compact_v2_mecanum_integral_shear_key_load_demand_v1.json`
- Tests: `tests/test_mecanum_integral_shear_key_load_demand_v1.py`
- Key CAD: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend`

```bash
python3 simulation/experiments/mechanical-design/screen_compact_v2_mecanum_integral_shear_key_load_demand_v1.py
python3 -m pytest -q tests/test_mecanum_integral_shear_key_load_demand_v1.py
```
