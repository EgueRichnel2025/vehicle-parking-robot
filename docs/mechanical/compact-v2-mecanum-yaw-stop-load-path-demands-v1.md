# Compact V2 — yaw-stop load-path geometry and demand ledger V1

**Status:** `LOAD_PATH_DEMAND_LEDGER_COMPLETE_STRUCTURAL_CAPACITY_UNRESOLVED`  
**Candidates:** 4×2 mm baseline, 6×3 mm and 8×4 mm dog/flag sections.  
**Inputs:** geometry inventory of the three saved CAD scenes plus the 768-case undamped first-peak energy sensitivity sweep.

## Purpose

The prior studies established stop geometry and screened dynamic energy sensitivity. This follow-on traces the resulting peak force and yaw moment through the known dog/contact features and records where the CAD assembly still lacks a physical joint or a dimensioned structural section. The deliverable is a demand ledger, not a structural capacity calculation.

The geometry audit script reopens the three Blender scenes, checks scene hashes against their builder and validation reports, and inspects eight modules per candidate. The demand screen then maps every dynamic case to its corresponding dog, stop-face and downstream interface demands.

## What the saved CAD assembly actually defines

| Feature | Saved scene evidence | Interpretation |
|---|---|---|
| Fixed stop boss | 6 × 8 × 4.1 mm envelope; Boolean-unioned into bridge with 0.1 mm nominal overlap | Integrated geometric feature; effective boss-root ligament and fillet are not defined as structural sections |
| Rotating dog | Boolean-integrated into spindle; three section variants independently geometry-validated | Dog section and nominal root lever are defined for simplified demand calculations |
| Support bridge | Overall mesh bounding box 64 × 34 × 8 mm | Bounding box only; not a net section, section modulus or attachment design |
| Lift yoke | Overall mesh bounding box 112 × 34 × 14 mm | Bounding box only; not a net section or carriage-joint design |
| Bridge/yoke relationship | Bridge object is parented to yoke in Blender on all 24 candidate modules | Transform hierarchy only; no physical bolt, weld, integral-body or contact definition is encoded |
| Spindle/rotor relationship | Spindle object is parented to rotor root on all 24 candidate modules | Transform hierarchy only; no physical torque-transfer joint is encoded |
| Yoke release flags | `physical_component=false`, `dimensioned_for_fabrication=false`, `structural_release=false`, `rotary_joint_structurally_approved=false` | The yoke remains an unreleased packaging proxy |
| Material labels | Bridge and spindle materials explicitly contain “proxy”; yoke material label says “alloy” without a grade | No complete selected material specification or allowable exists |

A Blender parent is not a physical load-transfer joint. Likewise, an overall object bounding box is not the net section through which an impact load flows.

## Peak load demand ledger

The same 256 assumed load combinations are applied to each candidate (768 rows total). At the 13 mm stop radius, the peak contact force and yaw moment are linked by `T_peak = F_peak × 0.013 m`.

| Candidate | Cases | Maximum yaw torque | Maximum contact force | Maximum nominal dog-root bending | Maximum average dog-root shear | Maximum projected face pressure |
|---|---:|---:|---:|---:|---:|---:|
| 4×2 mm | 256 | 16.604 N·m | 1,277.3 N | 1,963.8 MPa | 159.7 MPa | 106.4 MPa |
| 6×3 mm | 256 | 16.604 N·m | 1,277.3 N | 581.9 MPa | 71.0 MPa | 71.0 MPa |
| 8×4 mm | 256 | 16.604 N·m | 1,277.3 N | 245.5 MPa | 39.9 MPa | 53.2 MPa |

The same assumed inertia, speed, drive torque and equivalent stop stiffness produce the same peak yaw torque and contact force for all three sections. Larger dog sections reduce the nominal dog stress and projected face pressure; they do not reduce the input kinetic energy or the load delivered into the bridge/yoke and spindle/rotor path.

All values above are inherited from the hypothetical sensitivity grid, not measured vehicle loads. The dog bending and shear equations remain idealized rectangular-section proxies, and face pressure is an average over projected nominal areas.

## Exact boss-to-bridge Boolean overlap

The exact-Boolean audit now covers 64 fixed boss intersections across four geometry candidates. The 48 standard bosses intersect by about 4.8 mm³ each (0.1 mm embed); the 16 bosses in the separate 6×3 deep-root study intersect by about 72 mm³ each (1.5 mm embed). Final bridge-volume accounting closes below 0.00007 mm³ residual. This proves Boolean union geometry, not a physical joint, boss-root capacity or a weld throat. See `compact-v2-mecanum-yaw-stop-boss-bridge-overlap-v1.md` and `cad/reports/robot/compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.json`. The 768-case load ledger still covers three dog sections; the deep-root variant does not change the dog section or assumed dynamic load case.

## Load path and what remains uncalculated

| Load-path segment | Demand trace available | Current capacity status | Missing design definition |
|---|---|---|---|
| Integral dog root → spindle | Peak torque, tangential force, nominal dog bending/shear | `DEMAND_SCREENED_CAPACITY_NOT_RATED` | Spindle net torsional section, Boolean-root local geometry, material and fatigue allowables |
| Dog → fixed stop face | Peak contact force and projected average face pressure | `DEMAND_SCREENED_CAPACITY_NOT_RATED` | Contact patch, edge radii, nonlinear contact and bearing allowable |
| Boss root → support bridge | Contact resultant force | `DEMAND_IDENTIFIED_LOCAL_CAPACITY_NOT_CALCULABLE` | Boss-root net ligament, local support plane, contact force centroid, fillet and bridge local section |
| Support bridge → lift yoke | Transmitted force and yaw moment envelope | `DEMAND_IDENTIFIED_PHYSICAL_JOINT_UNDEFINED` | Fasteners/weld/integral-body definition, coordinates, preload, engagement and net sections |
| Spindle → rotor root | Transmitted yaw torque | `DEMAND_IDENTIFIED_PHYSICAL_JOINT_UNDEFINED` | Shaft net section and actual key/spline/press-fit/bolt/integral torque connection |
| Bearing pair → yoke | Yaw reaction demand | `DEMAND_IDENTIFIED_BEARING_REACTIONS_UNRESOLVED` | Bearing type, spacing, locating/floating arrangement, preload, axial retention and support boundaries |
| Lift yoke → carriage/vehicle structure | Transmitted force and yaw moment envelope | `DEMAND_IDENTIFIED_PHYSICAL_JOINT_UNDEFINED` | Physical carriage joint, fastener group, vehicle hardpoints, local sections and boundary conditions |

No boss-root stress is calculated. Although the boss's overall block dimensions are available, the effective local ligament, contact-load orientation and fillet/support geometry are not yet defined as a structural feature. A gross-footprint calculation would create a misleading capacity number.

The same restriction applies to bridge/yoke and spindle/rotor interfaces. The audit confirms that the corresponding physical joint definitions are absent rather than silently treating Blender parenting as a bolted or keyed connection.

## Required closure before structural qualification

The missing items are tracked individually in `cad/reports/robot/compact_v2_mecanum_yaw_stop_load_input_register_v1.json`. The next CAD/design work must define:

- the boss-to-bridge ligament, fillet and contact-face orientation for both stop ends;
- the bridge-to-yoke physical connection and the yoke-to-carriage load-transfer interface;
- the spindle shaft net section and spindle-to-rotor torque-transfer connection;
- the bearing pair arrangement, spacing, preload, axial retention and reaction boundaries;
- real system inertia, speed at contact, drive/brake response and stop stiffness/damping;
- selected structural material, manufacturing process, allowables, tolerances and fatigue duty.

Only after these interfaces exist can a credible local contact/structural analysis be bounded. The CAD variant comparison remains open; none of the 4×2, 6×3 or 8×4 options is selected.

## Limitations and authorization

- The 768 dynamic cases are hypothetical and inherit the undamped single-degree-of-freedom first-peak model.
- Demand values do not include real controller delay, brake response, damping, nonlinear contact, backlash, local structural compliance or wave effects.
- No local boss-root, bridge, yoke, spindle, bearing, fastener or joint capacity is rated.
- No material allowable, safety factor, fatigue life or impact survival claim is made.
- No CAD candidate is selected; structural release, loaded yaw motion, vehicle lifting and manufacturing release remain unauthorized.

## Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_yaw_stop_load_path_geometry_v1.py
python3 simulation/experiments/mechanical-design/screen_compact_v2_mecanum_yaw_stop_load_path_demands_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_yaw_stop_load_path_demands_v1.py
```

## Evidence

- Geometry audit: `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_yaw_stop_load_path_geometry_v1.py`
- Geometry audit report: `cad/reports/robot/compact_v2_mecanum_yaw_stop_load_path_geometry_audit_v1.json`
- Demand screen: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_yaw_stop_load_path_demands_v1.py`
- Demand ledger JSON/CSV: `simulation/results/compact_v2_mecanum_yaw_stop_load_path_demands_v1.json` / `.csv`
- Tests: `tests/test_compact_v2_mecanum_yaw_stop_load_path_demands_v1.py`
- Input register: `docs/mechanical/compact-v2-mecanum-yaw-stop-load-inputs-v1.md`
- Dynamic energy screen: `docs/mechanical/compact-v2-mecanum-yaw-stop-impact-energy-v1.md`
