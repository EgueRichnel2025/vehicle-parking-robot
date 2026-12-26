# Compact V2 — M6 head envelope versus upper-cap counterbore (V1)

**Status:** CAD proxy and stored hardware metadata disagree. Physical head fit and driver access remain unresolved.

## Measurements in the saved V2 scene

The four `ROOT_CLAMP_M6_HEAD_*` meshes are simple cylindrical proxies:

- mesh diameter: 11.0 mm in X and Y;
- mesh height: 1.5 mm;
- head Z range: 9.5…11.0 mm.

The upper-cap monolith stores a Ø11.5 mm head counterbore, continuous from Z = 9.5 to 13.1 mm. The new V2 cap top is Z = 13.0 mm. On the saved cylindrical mesh, this gives:

- nominal radial clearance: (11.5 − 11.0)/2 = 0.25 mm;
- head top recessed by 2.0 mm below the new cap surface;
- counterbore bottom aligned with the proxy head bottom at Z = 9.5 mm.

## Source metadata discrepancy

The original clamp report separately records `head_across_corners_mm = 11.54`. If this is the actual maximum outer envelope of the selected M6 head, the Ø11.5 mm recess is 0.04 mm too small before any assembly clearance is added (−0.02 mm nominal radial clearance).

The 11.54 mm value and the saved Ø11.0 mm cylindrical proxy are not the same representation. The exact physical head type and dimensional meaning must be reconciled against a traceable fastener drawing before the counterbore is dimensioned.

## Decision

Do not enlarge or shrink the V2 counterbore based only on either representation. Resolve the selected head type, across-flats/across-corners envelope, tolerance and required installation clearance first. The 2 mm deeper headwell created by the V2 cap doubler also needs a tool-access check. A nominally recessed head is not automatically accessible to the actual hex key/socket/driver.

## Limitations

- The saved head meshes are simplified cylindrical proxies, not purchased M6 fasteners.
- Counterbore edge tolerance, finish, chamfer, burrs and head-seat flatness are not checked.
- Head bearing, preload, torque, bolt grade, driver clearance and tool swing are not checked.
- No physical fastener fit, manufacturing release, structural release or loaded operation is authorized.

## Evidence

- Audit: `simulation/experiments/mechanical-design/audit_compact_v2_external_axial_key_m6_head_seat_clearance_v1.py`
- Report: `cad/reports/robot/compact_v2_external_axial_key_m6_head_seat_clearance_v1.json`
- Tests: `tests/test_compact_v2_external_axial_key_m6_head_seat_clearance_v1.py`
- V2 scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_interlock_study_v2.blend`
