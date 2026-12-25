# Compact V2 — M5 root-hole edge tear-out screen (V1)

**Status:** demand-side parametric sensitivity only. This does not establish joint capacity or release the design.

## Why this screen exists

The positive axial-stop concept reuses four M5 root holes in the current beam proxy. Their centreline is 7.0 mm from the beam's leading edge. For a nominal 5 mm fastener, the generic 1.5D comparison is 7.5 mm, leaving a 0.5 mm geometric shortfall. The outer beam envelope is 149 × 54 × 16 mm, but this does not establish whether the physical member is solid or thin-walled.

## Simplified tear-out model

For one critical hole, the clear ligament to the free edge is:

`e_clear = e_center - d_hole/2 = 7.0 - 5.5/2 = 4.25 mm`

A deliberately simple two-plane shear-out area is:

`A_so = 2 × e_clear × t_eff`

The report back-calculates a required parent-material shear strength:

`tau_required = F_bolt × SF / A_so`

It uses the maximum elastic M5 bolt-group resultant from the inherited high sensitivity case: 250 N per strand, reaction multiplier 6 and one-side-heavy retraction, or approximately 1.894 kN on the most-loaded bolt. This is not a measured cable load or established design action.

## Sensitivity results

At a screening factor of 2:

| Effective wall thickness | Required nominal shear strength |
|---:|---:|
| 2 mm | 222.8 MPa |
| 4 mm | 111.4 MPa |
| 16 mm | 27.9 MPa |

The large spread shows that the unknown effective wall thickness dominates this simplified ligament screen. The 16 mm row is only the full-envelope upper-bound sensitivity; it must not be interpreted as evidence that the beam is solid.

The CSV additionally varies hypothetical parent ultimate strengths of 250/350/450 MPa and screening factors of 1.5/2/3 across seven effective thicknesses, giving 63 rows. An `Fu/√3` comparison is included only as an illustrative axis, not as an allowable or code check.

## Limitations

- The 7 mm edge distance and beam envelope are inherited proxy geometry, not measured hardware.
- The two-plane tear-out expression is a simplified nominal ligament model. It omits interacting-hole block shear, local bending, plastic redistribution, stress concentrations, tolerances, fatigue, corrosion and manufacturing defects.
- The load is inherited from a hypothetical cable-tension/reaction scenario and an elastic bolt-group model.
- No material, allowable, fastener grade, design code or safety factor is selected for a real design.
- The physical beam section and thickness must be measured before this joint can be evaluated further.

## Outputs

- Script: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_m5_root_edge_tearout_v1.py`
- JSON: `simulation/results/compact_v2_distal_reeving_m5_root_edge_tearout_v1.json`
- CSV: `simulation/results/compact_v2_distal_reeving_m5_root_edge_tearout_v1.csv`
- Test: `tests/test_compact_v2_distal_reeving_m5_root_edge_tearout_v1.py`
