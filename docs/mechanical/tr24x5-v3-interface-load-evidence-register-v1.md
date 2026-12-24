# TR24x5 V3 — interface load-evidence register v1

## Purpose

This register inventories the load evidence available before defining the six-component wrenches needed by the V3 module foundation-plate analysis. It deliberately does **not** turn bearing equivalent loads, scalar radial reactions, shaft torque, or portal floor reactions into loads at the plate interfaces.

Generated result:

`simulation/results/tr24x5_v3_interface_load_evidence_register_v1/tr24x5_v3_interface_load_evidence_register_v1.json`

Builder:

`simulation/experiments/mechanical-design/build_tr24x5_v3_interface_load_evidence_register_v1.py`

## What is reusable, and what is not

### Cross-shaft V3 beam screen

`tr24x5_reduced_cross_shaft_v1` matches the current V3 cross-shaft geometry: 516.5 mm physical length, gear stations at X = −440, −220 and 0 mm, and four support stations at X = −420, −250, −236 and −20 mm. Its four load cases are preserved as preliminary source evidence.

The result contains signed reactions in a generic gear-force plane and a separate shaft-self-weight plane. The gear-force plane is not mapped to a resolved module XYZ direction. The beam supports are ideal translation constraints, not bearing/housing/foot contact models. There are no complete moments at the mounting-foot reference points. Therefore the result is suitable for traceability and subsystem screening only; it is **not** a set of plate-interface wrenches.

For orientation, the maximum scalar radial reactions across the four support stations are approximately 137.3 N (420 kg MuJoCo case), 199.7 N (720 kg MuJoCo case), 243.3 N (analytical worst-arm case), and 390.3 N (720 kg with uncalibrated damping sensitivity). These are source-specific idealized beam reactions, not rated loads or approved design loads. The damping-sensitivity case is not a design case.

The two central 7204 bearings occupy separate stations (−250 and −236 mm) but share one mounting foot. Their reactions must remain separate until the force directions, force application points, and resulting couple about the foot reference are resolved. The axial-thrust values are scenario brackets for the pair, not a row-by-row distribution.

### Legacy bearing load screen

`tr24x5_bearing_load_screen_v3` has screw support stations and motor-input support stations matching the current V3 geometry. However, its load basis is not reconciled with the present V3 drive/load cases: it retains a 2.5-module/20-tooth bevel screen and a 3.4229 N·m screw-torque basis. The screw and motor-input values are recorded as legacy candidate evidence only.

Its cross-shaft physical length is 496 mm, while current V3 is 516.5 mm. The 20.5 mm span difference makes those cross-shaft reactions inapplicable to the present V3 geometry; they are explicitly excluded from the current cross-shaft evidence.

### Portal frame support reactions

The 162-case `tr24x5_support_reaction_envelope_v3` study reports frame-to-floor support reactions at the portal supports (X = ±470 mm, Y = ±300 mm, Z = 5 mm). These are not reactions at the module's four foundation-plate standoffs (portal coordinates X = ±355 mm, Y = ±300 mm, Z = 68 mm). They belong to a different physical boundary and must not be copied into the module plate FEA.

### Load governance and motor sizing

The load-action audit remains `INCOMPLETE`, with 145 missing items. It has generated no load combinations and authorizes neither connection dimensioning nor local FEA. The motor sizing note is a preliminary power/torque screen and records unresolved model discrepancies; it does not provide a reducer/motor mounting wrench.

## Interface coverage

The JSON lists all nine bearing feet and all four standoffs from the current joint-definition input register. Evidence links are attached only where the source subsystem and geometric stations can be traced. Every six-component wrench remains null:

- 9/9 bearing-foot wrenches: not established.
- 4/4 plate-to-standoff wrenches: not established.
- 4/4 standoff-to-portal-frame wrenches: not established.

The required future wrench convention is `Fx, Fy, Fz` in N and `Mx, My, Mz` in N·m, referenced to each physical interface centre in the right-handed V3 mechanical-module XYZ frame. Source signs are preserved, but no axis remapping is inferred while source plane directions remain unresolved.

## Decision

`EVIDENCE_INVENTORY_COMPLETE_CONCURRENT_SIX_COMPONENT_WRENCHES_NOT_AVAILABLE`

Do not populate the plate FEA with synthetic loads or mixed-source reactions. The next engineering work is to reconcile the actual drive/load basis, establish signed three-dimensional mesh and shaft forces, resolve the screw and reducer/motor reaction loads, define bearing/housing and standoff force-transfer models, and produce concurrent six-component wrenches at each physical interface. Independent review and connection/material definitions remain prerequisites.

This register is not a structural validation, a bearing-life approval, a rated-load definition, or a fabrication/loading release.
