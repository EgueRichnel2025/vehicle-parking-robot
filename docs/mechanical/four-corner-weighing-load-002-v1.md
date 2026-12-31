# LOAD-002 — Four-corner weighing capture protocol

## Purpose and boundary
Capture actual front-left, front-right, rear-left and rear-right vertical reactions for one identified vehicle/robot build and one explicitly documented payload/configuration. This is a metrology record, not an approved design load case, wheel selection, structural verification or authorization to operate under load.

## Required setup
- Four independently identified scales, one under each wheel/contact station, used simultaneously.
- Valid calibration certificate reference, capacity and resolution recorded for each scale; perform and retain zero checks.
- Verify and record floor level, leveling method, scale placement and vehicle support condition. Do not use improvised shims or allow any wheel to bypass its scale.
- Record vehicle build, robot assembly/revision, payload state, battery/fuel state, tire pressure, date and operator. The measured configuration must be repeatable and photographed.
- Keep occupants clear during weighing. Secure the vehicle against unintended motion without transferring vertical load to external supports.

## Capture
1. Inspect scale capacity and installation before placing the vehicle. Stop if any scale overloads, rocks, binds or cannot sit level.
2. Place all four wheels simultaneously on their assigned scales. Confirm each scale is zeroed and all external supports are unloaded.
3. Allow readings to settle; capture three independent readings per corner without changing the vehicle configuration. Record instrument IDs, calibration references, uncertainty and photo/evidence references.
4. Repeat the complete setup if the vehicle shifts, a scale is disturbed, a zero check fails, or the configuration changes. Preserve failed runs rather than overwriting them.
5. Review the sum of corner reactions against an independent vehicle mass reference when one exists. Investigate discrepancies; the validator deliberately does not invent an acceptance tolerance.

## Derived quantities
The validator reports each corner's arithmetic mean, total measured mass and front share fraction only when all four corners have complete traceable records. These values describe that single measured state; they are not dynamic, lateral, braking, lift, fault or uneven-floor design loads. Measurement uncertainty must be considered by the reviewing engineer.

## Acceptance and safety
A completed record remains `COMPLETE_PENDING_ENGINEERING_REVIEW`. It does not approve load combinations or authorize sizing. `LOAD-002` remains `MISSING` until the actual vehicle is weighed, evidence is reviewed and the register owner accepts it. `LOAD-004`, `DRV-002`, `DRV-003`, `ROB-02` and `MOB-01` remain independently gated. Synthetic unit-test fixtures are not measurements.
