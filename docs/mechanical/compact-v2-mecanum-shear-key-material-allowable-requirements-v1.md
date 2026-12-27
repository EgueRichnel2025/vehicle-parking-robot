# Compact V2 — Mecanum shear-key material allowable requirement screen V1

**Status:** material-property threshold sensitivity only. No physical material is selected and no strength approval is established.

## Why this screen exists

The V1 positive-key geometry is independently validated, and the preceding demand screen evaluates one, two, four or nine equally engaged keys at 1.0×, 1.5× and 2.0× the simulated nominal wheel-output torque. The next missing input is not another arbitrary material assumption: it is the actual material specification for both the integral key/monoblock and the side plate.

An inspection of the saved V1 Blender scene found these material labels on representative components:

| Component | Blender material label | Object metadata |
|---|---|---|
| Monoblock / integral key | `MECANUM | external spider reinforcement | concept proxy` | `physical_component = false`; packaging/topology study only |
| Side plate / mortise | `MECANUM | Side plate | alloy proxy` | `physical_component = false`; packaging study only |

These are visual labels, not material specifications. There is no alloy/grade, temper, heat treatment, certified yield strength, bearing allowable, fatigue curve or material certificate attached to the parts.

The traction model also has no configured motor/wheel torque limit. Its 3.854965 N·m input is a nominal simulated mission demand, not a verified maximum or stall torque. Therefore no unconditional strength conclusion is possible.

## Simplified stress-demand model

The screen uses the candidate V1 nominal sections:
- key radial length: 5 mm;
- key tangential width: 3 mm;
- key projection into the side plate: 1 mm;
- projected flank bearing area: 5 mm²;
- nominal root direct-shear area: 15 mm²;
- rectangular root section modulus: 7.5 mm³;
- resultant force offset from root: 0.5 mm.

For each engagement scenario the demand terms are:

```text
p_flank = F_key / 5 mm²
tau_root = F_key / 15 mm²
M_root = F_key × 0.5 mm
sigma_b = M_root / 7.5 mm³
sigma_vm,idealized = sqrt(sigma_b² + 3 tau_root²)
```

The von Mises term is a simple root-section proxy using the nominal bending stress and average direct shear. It omits fillet/notch concentration, 3D contact, load concentration, unequal stiffness and local peak stresses. The flank pressure is an average across the nominal projected contact area, not a resolved contact-pressure distribution.

## Required-property sensitivity (not selected allowables)

Rather than assigning an alloy, the report multiplies these nominal demand terms by three analyst-selected comparison factors: 1.5, 2.0 and 3.0. These are scenario axes only; no design factor or governing standard is adopted.

The worst case in the current screen is 2.0× nominal torque with only one key engaged:

| Comparison factor | Required yield threshold for idealized root von Mises | Required mean flank-bearing allowable | Required root direct-shear allowable |
|---:|---:|---:|---:|
| 1.5 | 44.06 MPa | 66.08 MPa | 22.03 MPa |
| 2.0 | 58.74 MPa | 88.11 MPa | 29.37 MPa |
| 3.0 | 88.11 MPa | 132.17 MPa | 44.06 MPa |

These values are minimum thresholds only within the simplified equations and assumed load share. They are not material certificates, code allowables, proof of design adequacy or fatigue limits. The bearing threshold is a required mean bearing allowable and must not be substituted directly for a material yield strength without an applicable contact/bearing design basis.

## What must be obtained before material selection

1. Monoblock / key material grade, product form, temper or heat treatment, thickness-dependent properties and certified minimum yield/tensile values.
2. Side-plate material grade and certified bearing/yield properties, including the actual manufacturing route and orientation.
3. Fatigue data or an applicable design basis for the expected reversing torque cycles, duty cycle, temperature and corrosion environment.
4. Actual motor/reducer torque-speed curve, current limit, stall/peak torque, wheel torque limiting strategy and transient torque envelope.
5. Fit/tolerance and assembly measurements to determine how many keys engage initially and how load redistributes after clearance take-up.

## Explicit exclusions

- No material is selected from the visual proxy labels.
- No key or plate bearing, root shear, root bending, net-section, tear-out, local buckling, fatigue or fretting capacity is validated.
- No stress concentration factor, local finite-element/contact model or plasticity is included.
- No combined vertical wheel reaction, lateral load, prying, impact or torsional reversal spectrum is included.
- No allowable, safety factor, joint strength, structural release, manufacturing release or loaded-operation authorization is provided.

## Reproduction and artefacts

- Source demand: `simulation/results/compact_v2_mecanum_integral_shear_key_load_demand_v1.json`
- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_shear_key_material_allowable_requirements_v1.py`
- Report: `simulation/results/compact_v2_mecanum_shear_key_material_allowable_requirements_v1.json`
- Tests: `tests/test_mecanum_shear_key_material_allowable_requirements_v1.py`

```bash
python3 simulation/experiments/mechanical-design/screen_compact_v2_mecanum_shear_key_material_allowable_requirements_v1.py
python3 -m pytest -q tests/test_mecanum_shear_key_material_allowable_requirements_v1.py
```
