# Mechanical blocker roadmap — V1

**Date:** 2026-12-31  
**Decision basis:** merged ROB-02 evidence-readiness audit (PR #44), Compact V2 P1 readiness audit, current task register and prior geometry-only studies.  
**Purpose:** order the next evidence-gathering and engineering decisions. This roadmap does not create dimensions, loads, material properties, approvals or release evidence.

## Executive decision

The project has substantial CAD packaging and simulation artifacts, but the critical mechanical release path is blocked by missing controlled geometry, measured/validated loads, materials and joint definition. Do not interpret clean mesh/Boolean checks, proxy collision screens, kinematic replay or arithmetic model checks as structural or operational approval.

**Current prohibitions remain:** structural analysis as design evidence, fabrication/manufacturing release, loaded lift or movement, and vehicle support/operation. `ROB-02`, `MOB-01`, `VEH-04` and P1 remain blocked; `ROB-01`, `ROB-03`, `ROB-04`, `ROB-06/07` and the architecture baseline remain partial.

## Work packages and exit criteria

| Order | Package | Priority | Dependencies | Work / evidence to collect | Exit criterion | Current gate |
|---|---|---|---|---|---|
| 0 | Freeze candidate and configuration | Critical | None | Record exact vehicle year/trim/market/VIN or controlled equivalent, tires/options/load state; select robot revision, lift family, wheel/drive concept and interfaces. Track alternatives explicitly. | One reviewed configuration baseline; no proxy mistaken for as-built. | Architecture partial |
| 1 | Physical robot chassis metrology | Critical | 0 | Identify actual host rail/member and revision; fill existing 17-field survey with at least three stations, datums, instrument/method/resolution/uncertainty, section type, wall thickness, material evidence, permissions and photos/drawings. If no physical chassis exists, use a controlled approved design drawing or keep gate blocked. | Reviewed, traceable geometry and material record; survey validation complete. | P1 blocked, 0/17 observations |
| 2 | Vehicle geometry and load basis | Critical | 0 | Obtain OEM/controlled underbody and rail/crossmember geometry or qualified measurements; exact mass and operating/payload state; axle/corner weights; CG and suspension/tire state; load cases including vertical, longitudinal, lateral, asymmetric, emergency, uneven floor and fault conditions. | Source-linked load register, uncertainty and approved combinations/factors; no historical assumption promoted to fact. | ROB-02/MOB-01 blocked |
| 3 | Wheel/drive architecture closure | Critical | 0, 2 | Decide wheel family and motor/gearbox/transmission with real packaging; resolve 8 output shaft/base rail intersections and bearing/axle/retention layout; define wheel reactions, torque, braking, shock/jam/stall cases and load path to chassis. | Interface drawing + controlled component data + load-path review; geometry and mechanical design separately signed off. | ROB-02 blocked |
| 4 | Lift contact and load-transfer definition | Critical | 0, 2 | Select the actual lift contact family (sidewall pad/pivot vs tread roller cassette); verify tire manufacturer limits/contact patch, friction/slip/abrasion, load sharing and asymmetric cases. Reconcile legacy 1600 kg roller model with selected architecture; do not reuse its forces by assumption. | Architecture-specific reviewed load model and tire/contact evidence; P1 input gate passed. | P1 blocked |
| 5 | Joint and materials definition | Critical | 1, 2, 3, 4 | Define rail cut/repair strategy only after source geometry; material grades/condition; doubler dimensions; weld or fastener details, process, inspection, corrosion/fatigue and tolerances. | Complete controlled joint specification with traceable properties and independent review. | G2 blocked |
| 6 | Structural analysis plan and execution | Critical | 1–5 | Establish standards, load combinations, boundary conditions/load introduction, mesh/convergence plan, strength, stiffness, buckling, fatigue, failure modes and margins. Review model limitations. | Independent review of inputs/method/results and explicit acceptance against criteria. | G3 not authorized |
| 7 | Physical validation and staged release | Critical | 1–6 | Define safe test rig, instrumentation, proof/functional cycles, representative static/dynamic and fault tests, inspection and stop criteria; validate without people under vehicle or unsupported load. | Test evidence meets approved acceptance criteria; separate authorization for unloaded motion, loaded lift and vehicle support. | G4 not authorized |
| 8 | Underbody insertion and tolerance validation | High | 0, 1, 3, 4 | Replace 25 proxy envelopes with controlled OEM/as-built data; evaluate complete articulated and synchronized swept volume, tire/contact/vehicle suspension, tolerances, service access and failure recovery. | Continuous clearance evidence with uncertainty/tolerance margin and representative physical fit/motion test. | VEH-04 blocked |
| 9 | Integration and controls readiness | High | 3, 4, 7, 8 | Confirm complete mechanism assemblies, sensors, actuator limits, brakes/locks, wiring, independent platform coordination, interlocks, emergency stop and fault handling. | Verified interface/control/safety requirements and tests; no visual-only sensor or animation evidence. | ROB-03/04/06/07 partial |

## Input register fields (required for each unresolved item)

Use a single controlled register with: `ID`, `package`, `parameter/evidence`, `required format`, `source/authority`, `owner`, `revision/configuration`, `measurement or verification method`, `uncertainty`, `status`, `reviewer`, `acceptance criterion`, `dependency`, `date`, `decision impact`, and `link to evidence`. Status values: `MISSING`, `REQUESTED`, `RECEIVED_UNVERIFIED`, `UNDER_REVIEW`, `ACCEPTED`, `REJECTED`, `NOT_APPLICABLE_WITH_RATIONALE`. A value without provenance must remain unverified.

## Prioritized immediate actions

1. Lock the exact vehicle and robot configuration, including selected lift contact architecture.
2. Determine whether the robot chassis exists physically; if yes, schedule measured survey; if no, request controlled source drawings and keep physical-fit claims blocked.
3. Request vehicle OEM underbody/rail data, exact mass/load information and tire specifications; prepare measurement plans where authoritative data is unavailable.
4. Create one source-linked missing-input register and assign an owner to every request; do not create synthetic values to make simulations run.
5. In parallel, document wheel/drive alternatives and resolve packaging intersections at the architecture level without cutting or reinforcing the proxy chassis.
6. Only after accepted geometry, loads, materials and joint details: approve analysis plan, then independent review, then staged instrumented validation.

## Decision rules

- `Geometry-only` means intersections, envelopes, topology or packaging only.
- `Simulation-only` means behavior under explicitly stated model assumptions; it is not physical validation.
- `Input-ready` is not `design-approved`; `analysis complete` is not `test validated`; and none alone authorizes manufacturing or operation.
- Any change to vehicle, robot revision, wheel/lift architecture, payload, material, joint or load case invalidates affected evidence until reviewed.
- Never fill a missing field with a historical value, proxy, range midpoint or “typical” estimate without an explicit assumption label and approval for the intended analysis.

## Source basis

- `docs/mechanical/rob02-structural-evidence-readiness-audit-v1.md`
- `docs/mechanical/compact-v2-lift-p1-input-readiness-v1.md`
- `docs/mechanical/front-arm-v5-mechanical-readiness-gate-v1.md`
- `docs/mechanical/tr24x5-v3-interface-load-evidence-register-v1.md`
- `docs/mechanical/tr24x5-v3-joint-definition-input-register-v1.md`
- `docs/project/project-task-register-v1.csv`

This roadmap is an ordering and evidence-management artifact only. It does not change any existing blocked/partial status or authorize calculations, fabrication or operation.
