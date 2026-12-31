# ROB-02 structural evidence readiness audit — v1

**Date:** 2026-12-31  
**Decision:** `ROB-02 = BLOCKED`; `MOB-01 = BLOCKED`.  
**Scope:** provenance and input-readiness review only. This is not a structural calculation, FEA, design approval or release.

## Why this gate exists

The output-shaft passage study in PR #43 resolves a specific geometric intersection against simplified rail proxies. Its open-edge Ø24 mm passage and local underside doubler are Boolean-unioned geometry, not a defined structural joint. A closed/manifold Boolean result and a no-new-overlap screen do not establish a safe load path, stiffness, strength, buckling resistance or fatigue life.

## Evidence classification

| Subject | Current status | What the evidence actually supports | What it does not support |
|---|---|---|---|
| 2025 Hyundai Elantra SE US | Provisional candidate | Published model-level reference dimensions | Locked trim/VIN or exact installed configuration |
| Body GLB | Visual proxy only | A common visual reference and coordinate frame | OEM body CAD or structural section geometry |
| 25 underbody component envelopes | Estimated | Bookkeeping envelopes and some component identity/topology clues | Installed positions, local sections, wall thicknesses or fitment dimensions |
| Underbody alignment v2 | Frame check only | Axis conversion, reference-body envelope and round-trip bookkeeping | Calibration of component positions or accuracy of component sections |
| Candidate mass 1236–1301 kg | Published range, exact trim unconfirmed | A provisional vehicle-mass range | Verified curb mass for the exact vehicle build |
| 60% front static share | Assumption | Historical sizing input used by the support model | Measured axle weights |
| CG and 0.55 m CG height | Illustrative | Sensitivity analysis only | Actual vehicle/robot CG |
| 1 MN/m support stiffness and 9 kN capacity | Placeholders | Model behavior under chosen parameters | Suspension calibration or rated support capacity |
| Acceleration cases | Illustrative | Quasi-static sensitivity cases | Measured operational envelope or approved design loads |
| Ø22 mm output shafts / rail passage | Geometry screen only | Intersections against the current simplified rail proxies | Structural adequacy of a cut rail or attached doubler |

Machine-readable version: `simulation/results/rob02_structural_evidence_readiness_audit_v1.json`.

## Required inputs before structural design

1. Exact vehicle build identity and authoritative OEM or measured as-built chassis/body geometry.
2. Actual rail/crossmember sections, wall thicknesses, local reinforcements, material grades and condition.
3. Robot and payload masses, measured CG and configuration-dependent mass distribution.
4. Measured or validated wheel reactions, Mecanum contact forces, drive/brake torque and load sharing.
5. Output-shaft bearing reactions, torque/bending, gear loads, shock and stall/jam cases.
6. Suspension/tire properties and a validated load-transfer model.
7. Fully defined doubler-to-rail joint: weld/fastener design, dimensions, process, material compatibility and inspection.
8. Traceable boundary conditions and load introduction points.
9. Applicable standards, load combinations, safety factors, fatigue spectrum, environment and acceptance criteria.
10. Manufacturing tolerances, fit stack, repairability and a physical validation plan.

## Release gates

| Gate | Required evidence | Status |
|---|---|---|
| G0 — source geometry | OEM/measured rail sections and attachment geometry | BLOCKED |
| G1 — load basis | Validated masses, CG, wheel reactions, shaft torque and multi-axis cases | BLOCKED |
| G2 — materials and joint | Verified material properties and fully defined joint | BLOCKED |
| G3 — analysis | Reviewed boundary conditions, convergence, strength/buckling/fatigue and margins | NOT AUTHORIZED |
| G4 — validation | Instrumented representative tests against acceptance criteria | NOT AUTHORIZED |

## Explicit interpretation of the existing support model

`simulation/experiments/dynamics/audit_vehicle_support_reactions_v1.py` evaluates a rigid chassis with heave/roll/pitch and four independent vertical linear support springs. The 60% front share is an historical assumption; CG height, support stiffness, 9 kN capacity and acceleration values are illustrative. The model omits suspension geometry, tire compliance, chassis torsion, local contact patches, robot-frame flexibility and moving masses. Its scenario count and passing arithmetic checks validate implementation consistency under those inputs—not the physical vehicle or robot.

The 1600 kg legacy comparison must remain separate from the 1236–1301 kg candidate range. Neither is a substitute for measured mass of the selected vehicle and robot assembly.

## Decision / prohibited claims

- Do not run or present FEA as design evidence using the current proxy rail geometry and assumed loads.
- Do not size or authorize rail cuts, doublers, welds, fasteners or material substitutions from this study.
- Do not infer structural safety from watertight meshes, Boolean unions, collision-free geometry or support-model equilibrium.
- Do not authorize loaded operation, fabrication or manufacturing release.

Next legitimate step: obtain and register traceable source geometry and measured load inputs, then independently review the load basis and joint definition before any structural analysis. `ROB-02` and `MOB-01` remain `BLOCKED`.

## Reproduction

```bash
python simulation/experiments/mechanical-design/build_rob02_structural_evidence_readiness_audit_v1.py
python -m pytest -q tests/test_rob02_structural_evidence_readiness_audit_v1.py
```
