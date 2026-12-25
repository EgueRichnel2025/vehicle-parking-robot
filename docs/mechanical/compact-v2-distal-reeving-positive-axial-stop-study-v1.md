# Compact V2 — distal reeving positive axial-stop study (V1)

**Status:** geometric root-load-path and vehicle-proxy screen passed; study only.  
**Scope:** front-left arm only.  
**Parent:** distal-reeving root-clamp interface study V1.

## 1. Design intent

The root-clamp V1 concept relied on friction between a four-sided collar and a smooth root-beam proxy to resist axial cable-support reactions. Its clamp preload and surface friction were unknown, so the support-boom reaction did not have a defined positive path into the arm beam.

This variant adds a separate positive axial load path. It reuses the four existing M5 clearance holes common to the yaw arm-root adapter pad and constant-section arm beam. A formed U-shaped reaction bracket sits below the beam and runs forward along both beam sides to the distal clamp cheeks. Four M5 through-bolts attach its backing plate through the existing adapter-pad/beam hole pattern. Four M6 side screws connect the twin bracket straps to the thickened clamp cheeks.

The concept load path is:

`fixed reeving blocks → 14×14 mm support booms → distal bridge rails → root-clamp cheeks → 4× M6 side screws → twin side straps → backing plate → 4× existing M5 root bolts → adapter pad and arm beam`.

The axial reaction is therefore carried by a bolted bracket/bolt-group path rather than by collar friction alone. The collar may still have frictional contact, but friction is no longer the only modeled axial restraint.

## 2. Existing root interface reused

The scene already contains the matching root attachment pattern:

- 4 × Ø5.5 mm M5 clearance holes in the adapter pad.
- Matching 4 × Ø5.5 mm holes in the root beam proxy.
- Pattern coordinates in the beam-root frame: (7,−15), (7,+15), (31,−15), (31,+15) mm.
- Rectangular group pitch: 24 × 30 mm. The source scene's older text label said 32 × 30 mm; this variant corrects that metadata to match the actual stored coordinates without moving the holes.

No new beam holes are added. The backing plate repeats the existing hole pattern, and the adapter pad receives four Ø9 × 1.5 mm nominal counterbores for flush low-profile M5 head envelopes.

The backing plate is now a 40 × 82 × 4 mm envelope (x = −1…39 mm) at the underside of the beam root, giving 8 mm centreline-to-edge distance at the existing M5 holes. Its side risers and twin straps are boolean-fused into one connected bracket body. The two straps run to the clamp and sit outboard of the beam. The clamp cheeks now span x = 100…140 mm, and the tie straps span x = 32…140.75 mm, providing 10 mm M6 tapped-hole edge distance and 10.75 mm M6 strap-hole edge distance.

## 3. Clamp-side interface

The two clamp cheeks are thickened outboard to 8 mm, preserving the nominal 1 mm clearance between their inner faces and the 54 mm-wide beam proxy. Each tie strap overlaps its cheek by 0.5 mm in the CAD envelope. Two M6 screw envelopes per side pass through the strap and engage the cheek as an M6×1.0 tapped-hole placeholder, giving 8 mm nominal engagement.

The M6 tap-drill bores and screws are simplified envelopes. Threads are not modeled. No M6 grade, screw length standard, proof load, thread capacity, locking feature or torque has been selected.

## 4. Geometry and independent validation

The builder creates one fused U-shaped reaction bracket and the fastener envelopes. The independent validator reopens the saved `.blend` and confirms:

- 23 new meshes are present.
- The U-shaped reaction bracket is one closed, connected, positive-volume mesh.
- Every new mesh is closed, single-component and parented to the front-left yaw rotor.
- The existing four-hole M5 pad/beam pattern is reused.
- Four M5 shafts, heads and nuts form the backing-plate/beam stack.
- Four M6 side screws connect the straps to the thickened clamp cheeks.
- The modified adapter pad remains a closed manifold mesh after the head-recess cuts.
- Structural and manufacturing-release flags remain false.

The independent validation status is `POSITIVE_AXIAL_STOP_SCENE_REOPENED_AND_VEHICLE_PROXY_SCREEN_PASSED_STUDY_ONLY`. The backing-plate M5 holes and both M6 hole sets also meet a 1.5D centreline-to-edge geometric screen. The original M5 holes in the beam itself remain 7 mm from the beam root edge, 0.5 mm below the 1.5D reference for a 5 mm fastener; this needs a local beam-root detail check.

## 5. Vehicle packaging screen

The screen checked the current 18 root-clamp meshes, 23 positive-stop meshes and the modified root adapter pad: 42 meshes over 21 sampled frames.

| Proxy family | Collision pairs | Minimum gap |
|---|---:|---:|
| Mecanum drive | 0 | 39.52 mm |
| Rails/access | 0 | 66.50 mm |
| Underbody | 0 | 3.50 mm |

The minimum underbody gap is still controlled by the original clamp top cap and central subframe-brace proxy. The new root bracket and fasteners do not reduce that margin in this sampled screen.

This is not a production-vehicle fit certification: drive and rail checks use AABB proxies; underbody checks use the existing box/tube/ellipsoid proxy helpers; no continuous yaw-angle sweep or loaded flex is included.

## 6. Bolt-group demand sensitivity

A separate 90-case screen estimates direct shear plus torsional shear in the four-bolt M5 root group and the equal-share shear demand in the two M6 screws on each strap.

For the M5 group, the four-bolt centroid is at (19,0) mm and the polar group sum is 1476 mm². Direct shear is shared equally; torsional shear is distributed in proportion to each bolt's radius. For M6 screws, each strap reaction is divided equally between its two screws.

| Illustrative case | Maximum M5 bolt shear | M5 gross-shank shear stress | Maximum M6 screw shear | M6 gross-shank shear stress |
|---|---:|---:|---:|---:|
| 100 N/strand, 6T, balanced | 300 N | 15.28 MPa | 300 N | 10.61 MPa |
| 250 N/strand, 6T, balanced | 750 N | 38.20 MPa | 750 N | 26.53 MPa |
| 250 N/strand, 6T, half imbalance | 1,298 N | 66.10 MPa | 1,125 N | 39.79 MPa |
| 250 N/strand, one-side-heavy | 1,894 N | 96.46 MPa | 1,500 N | 53.05 MPa |

These are demand estimates only. They use gross shank areas, assume ideal equal load sharing and do not calculate bolt capacity, thread stripping, preload, slip, bearing, tear-out, block shear, fatigue or safety factor. The real cable force vectors must be derived from a finalized continuous-rope topology before the load case is treated as representative.

## 7. What remains unresolved

The bracket removes the clamp-friction-only axial retention conceptually, but does not yet establish that the M5 or M6 connections are strong enough. A follow-on sensitivity screen separates transverse M6 screw shear from axial tapped-hole pull-out, and shows the effect of effective beam-wall thickness on M5 hole-bearing demand. See `compact-v2-distal-reeving-positive-axial-stop-joint-strength-screen-v1.md`. The critical next engineering checks are:

- Actual beam and adapter-pad material, section, wall thickness and hole locations.
- M5 bolt grade, length, preload, locking and root bolt-group shear/bearing capacity.
- M6 tapped-hole engagement, thread stripping, screw shear and local cheek strength.
- Backing-plate bending, strap net section, bracket stiffness and local beam/pad bearing.
- Actual rope reaction vectors, load directions, tension imbalance and fatigue/duty cycle.
- Dynamic yaw clearance and eight-arm replication.

No structural release, loaded motion, vehicle lifting or manufacturing release is authorized.

## 8. Evidence

- Builder: `simulation/experiments/mechanical-design/build_compact_v2_distal_reeving_positive_axial_stop_study_v1.py`
- Independent validator: `simulation/experiments/mechanical-design/validate_compact_v2_distal_reeving_positive_axial_stop_study_v1.py`
- Vehicle screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_positive_axial_stop_vehicle_clearance_v1.py`
- Fastener demand screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.py`
- Scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_distal_reeving_positive_axial_stop_study_v1.blend`
- Build report: `cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json`
- Reopen validation: `cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1_validation.json`
- Vehicle screen: `cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_vehicle_clearance_v1.json`
- Demand screen: `simulation/results/compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.json` and `.csv`
- Render: `assets/renders/compact_v2_distal_reeving_positive_axial_stop_study_v1/positive_axial_stop_root_anchor_closeup.png`
- Tests: `tests/test_compact_v2_distal_reeving_positive_axial_stop_study_v1.py`, `tests/test_compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.py`, `tests/test_compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.py`
- Joint strength sensitivity screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.py` and JSON/CSV under `simulation/results/`.
