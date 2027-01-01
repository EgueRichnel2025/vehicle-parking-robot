# LOAD-002 — Four-corner weighing capture protocol

## Purpose and boundary
Capture actual front-left, front-right, rear-left and rear-right vertical reactions for one identified vehicle/robot build and one explicitly documented payload/configuration. This is a metrology record, not an approved design load case, wheel selection, structural verification or authorization to operate under load.

## Required setup
- Four independently identified scales, one under each wheel/contact station, used simultaneously.
- Four distinct scale IDs, calibration certificate references, capacities and resolutions recorded individually. Confirm each calibration was valid on the weighing date; retain a zero-check evidence reference for each scale.
- Verify and record floor level, leveling method, scale placement, simultaneous four-scale setup evidence and vehicle support condition. Do not use improvised shims or allow any wheel to bypass its scale.
- Record vehicle build, robot assembly/revision, payload state, battery/fuel state, tire pressure, date and operator. The measured configuration must be repeatable and photographed.
- Keep occupants clear during weighing. Secure the vehicle against unintended motion without transferring vertical load to external supports.

## Capture

When any setup or reading data are entered, set `record_status` to `MEASURED`; the empty starter record remains `NOT_MEASURED`. The weighing date must use ISO format (`YYYY-MM-DD`).
1. Inspect scale capacity and installation before placing the vehicle. Stop if any scale overloads, rocks, binds or cannot sit level.
2. Place all four wheels simultaneously on their assigned scales. Confirm each scale is zeroed and all external supports are unloaded.
3. Allow readings to settle; capture at least three independent reading rounds. In each round, record all four scales for the same unchanged vehicle configuration and assign the same round ID to all four corners. Record instrument IDs, calibration references, per-scale zero checks, uncertainty, placement evidence and a separate evidence reference for the readings.
4. Repeat the complete setup if the vehicle shifts, a scale is disturbed, a zero check fails, or the configuration changes. Preserve failed runs rather than overwriting them.
5. An optional comparison can reference an independent `LOAD-001` mass record only when the exact vehicle build, configuration and payload state match and that match is evidenced. The validator reports the measured-minus-reference delta but deliberately applies no tolerance, limit or pass/fail decision. A reviewer must investigate any discrepancy using an approved criterion; do not compare an unloaded OEM curb mass with a differently loaded four-corner measurement.

## Derived quantities
The validator accepts at least three finite positive readings per corner. It requires the ordered reading-round IDs to match across all four corners, four distinct scale IDs, calibration validity on the weighing date, and consistent instrument/certificate mapping. Only when all four corners have complete traceable records does it report each corner's arithmetic mean, total measured mass and front share fraction. These values describe that single measured state; they are not dynamic, lateral, braking, lift, fault or uneven-floor design loads. Measurement uncertainty must be considered by the reviewing engineer.

## Acceptance and safety
A completed record remains `COMPLETE_PENDING_ENGINEERING_REVIEW`. It does not approve load combinations or authorize sizing. `LOAD-002` remains `MISSING` until the actual vehicle is weighed, evidence is reviewed and the register owner accepts it. `LOAD-004`, `DRV-002`, `DRV-003`, `ROB-02` and `MOB-01` remain independently gated. Synthetic unit-test fixtures are not measurements. Even if an independent mass comparison is populated, its delta is informational only and does not constitute acceptance.
