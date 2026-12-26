# Compact V2 — paired differential cable reeving for the two-stage telescope (V1)

**Status:** kinematic and proxy-clearance study; the proximal-anchor route is blocked by attachment access and is superseded by the distal-anchor alternative documented separately.  
**Integrated module:** front-left arm only.  
**Integrated cable-track vertical offset:** −12 mm in the root/yaw-rotor coordinate frame.

## 1. Why this topology was explored

The preceding external two-actuator sidecar was rejected in the current vehicle envelope. The compact root/Stage-1 guide pair also leaves almost no spare space inside the nested section for a second screw, nut, bearing pair or sliding torque spline. A compound rack cascade gave the requested ratio analytically but could not keep a common gear carrier meshed with the root rack and Stage-2 rack over the full stroke.

This study therefore tests two opposing tension-only cable paths outside the telescopic members. The paths constrain the two moving stages with one differential length relationship; one cable acts during extension and the other during retraction.

## 2. Required motion and the important profile change

The target end-to-end travels remain:

| Quantity | Target |
|---|---:|
| Stage-1 absolute travel | 96 mm |
| Stage-2 travel relative to Stage 1 | 192 mm |
| Stage-2 absolute travel from the root | 288 mm |
| Minimum root/Stage-1 retained overlap in this study | 53 mm |
| Minimum Stage-1/Stage-2 retained overlap | 69 mm |

The cable relationship is **simultaneous**, not sequential. For a Stage-1 position \(x_1\), the Stage-2 absolute position is \(x_2=3x_1\), so Stage 2 moves relative to Stage 1 by \(x_2-x_1=2x_1\).

The integrated front-left arm now uses a full round-trip profile:

| Frame | Stage 1 | Stage 2 absolute | Stage 2 relative to Stage 1 |
|---:|---:|---:|---:|
| 1 | 0 mm | 0 mm | 0 mm |
| 61 | 48 mm | 144 mm | 96 mm |
| 121 | 96 mm | 288 mm | 192 mm |
| 181 | 48 mm | 144 mm | 96 mm |
| 241 | 0 mm | 0 mm | 0 mm |

This is not equivalent to the earlier V2 sequence, which extends Stage 1 first and Stage 2 only afterwards. Retaining that sequential requirement would need a two-phase latch/clutch or a separately controlled second drive; neither is part of this study. Do not replace the sequential motion requirement without an explicit architecture decision.

## 3. Extension cable route and length equation

The extension path is arranged as:

1. Dead-end anchor on the proximal end of Stage 1 at \(x_1\).
2. Root-fixed rear sheave at \(x=-30\) mm.
3. Moving sheave carried at the distal end of Stage 1, \(x_1+261\) mm.
4. Dead-end anchor at the proximal end of Stage 2, \(x_2\).

Ignoring constant wrap arcs and small crossover details, its three variable straight runs are:

\[
L_e=(x_1+30)+(x_1+291)+(261+x_1-x_2)
\]

\[
L_e=3x_1-x_2+582
\]

The cable is inextensible in this ideal model, so \(L_e=\text{constant}\) requires:

\[
x_2=3x_1
\]

The Stage-2 force direction from this path is +X (extension). The Stage-1 reaction magnitude is three times the Stage-2 cable tension.

## 4. Retraction cable route and length equation

The opposing retraction path is arranged as:

1. Dead-end anchor at the distal end of Stage 2, \(x_2+261\) mm.
2. Moving sheave carried at the proximal end of Stage 1, \(x_1\).
3. Root-fixed front reversing sheave at \(x=149\) mm.
4. Return to a second Stage-1 proximal anchor through a separate return lane.

Its idealized variable runs are:

\[
L_r=(x_2+261-x_1)+(149-x_1)+(149-x_1)
\]

\[
L_r=x_2-3x_1+559
\]

A constant retraction cable length also requires \(x_2=3x_1\). This path pulls Stage 2 in the −X direction. Its root/stage reaction coefficient is 3:1 in magnitude, with the opposite sign from the extension path.

The return path needs physically separated inlet and return lanes at the root reversing block. The present model includes a short lateral crossover allowance but does not define the actual grooved block, fleet angle or side plates.

## 5. Analytical sweep

The analytical builder samples 97 points at 1 mm Stage-1 increments. Both ideal cable lengths remain constant over the full stroke (maximum variation reported as 0 mm). Every straight span remains positive. At full extension the root/Stage-1 overlap is 53 mm and the Stage-1/Stage-2 overlap is 69 mm.

Candidate rope diameter is 1 mm and candidate sheave pitch diameter is 10 mm (D/d = 10). These are placeholders only. No wire-rope construction or allowable minimum sheave diameter is selected; the supplier's construction-specific bending requirement must govern.

The two cable paths are tension-only. Preload, equalization and tension adjustment are required; one cable must not become slack while the other overloads. The 3:1 relationship also means the Stage-1 actuator sees a reaction three times the Stage-2 cable tension in the ideal model. Cable force, root actuator sizing and the supporting load path remain open.

## 6. Full-vehicle proxy integration

The cable system was inserted on the actual front-left beam datum in the full Compact V2 proxy scene. Both cable paths, four sheaves and five anchor/guide blocks were reconstructed dynamically at 21 positions through the round-trip cycle. The front-left cross-pins were retained and re-timed so that:

- The two outer and two inner pin stations lock at the fully nested state (frame 1 and frame 241).
- The deployed outer and extended inner pin stations lock at full extension (frame 121).
- All eight pin shafts are withdrawn during movement (frames 61 and 181).

The vertical sweep tested offsets from −12 mm to +12 mm in 2 mm steps. The selected −12 mm offset was the first tested position meeting the 2.5 mm geometric proxy margin. At zero offset the nearest proxy gap was only 0.137 mm; at +2 mm the underbody screen detected 13 collision pairs.

### Integrated result at −12 mm

| Screen | Result |
|---|---:|
| Mecanum drive meshes checked | 176 |
| Rail/access-cover proxies checked | 8 |
| Underbody proxy models checked | 25 |
| Cable/sheave/anchor to Mecanum AABB overlaps | 0 |
| Cable/sheave/anchor to rail/access-cover AABB overlaps | 0 |
| Underbody proxy collision pairs | 0 |
| Minimum Mecanum AABB gap | 37.000 mm |
| Minimum rail/access-cover AABB gap | 64.000 mm |
| Minimum underbody proxy gap | 10.373 mm |
| Front-left cable/lock-pin AABB overlaps | 0 |
| Front-left lock-pin state checks | 40/40 passed |

The underbody minimum is a proxy lower-bound calculation; where broadphase separation is under 8 mm the validator refines it with mesh vertex/edge/face samples. At the selected offset all 5,775 underbody part-pair checks remained outside the 8 mm refinement threshold and the minimum reported lower bound was 10.373 mm. The 2.5 mm gate is a concept-screen threshold, not a validated operating margin.

## 7. What is still not designed

The current CAD is not a mountable cable assembly. A separate 97-position anchor-access audit showed that the Stage-1 proximal extension anchor and proximal return sheave remain hidden inside the root guide for the full stroke, while the Stage-2 proximal anchor remains inside the Stage-1 member for the full stroke. That means the current proximal-anchor route requires at least a 96 mm root access window and a 192 mm Stage-1 access window, before end margins and hardware footprints. Those slots would change the guide/load sections and have not been designed or strength-checked. The collision-free cable centreline therefore does not establish physical mountability. A distal-anchor route that avoids those hidden attachment points has since been derived and screened; see docs/mechanical/compact-v2-telescopic-distal-anchor-reeving-v1.md.

The following remain open:

1. Design actual Stage-1 and Stage-2 anchor brackets and prove access through the moving guide interfaces without creating an unqualified slot or interfering with the nested members.
2. Design grooved sheaves, shafts, radial bearings, retaining features, side plates and the separate return lane.
3. Select the rope construction and its minimum D/d, groove profile, termination type, bend fatigue limit and corrosion protection from a real supplier.
4. Design a measurable preload/equalizer/tensioner scheme, adjustment procedure and slack/overload detection.
5. Select and package the root-side Stage-1 actuator for 96 mm travel and size it for the 3:1 cable reaction ratio.
6. Define pin actuation and confirmation, homing, fault response, broken/slack-cable detection and a fail-safe state.
7. Repeat the integration with all eight arm modules, their cable routing and synchronized motion, then perform a loaded test and structural assessment.

No cable, sheave, anchor, motor, tensioner, material or fastener is selected. No FEA, loaded movement, vehicle lifting or manufacturing release is authorized.

## 8. Evidence files

- Analytical model: `simulation/experiments/mechanical-design/screen_compact_v2_telescopic_differential_cable_reeving_v1.py`
- Analytical report and sweep: `simulation/results/compact_v2_telescopic_differential_cable_reeving_v1.json`, `simulation/results/compact_v2_telescopic_differential_cable_reeving_sweep_v1.csv`
- Standalone schematic builder: `simulation/experiments/mechanical-design/build_compact_v2_telescopic_differential_cable_reeving_study_v1.py`
- Standalone scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_differential_cable_reeving_study_v1.blend`
- Full-vehicle integration builder: `simulation/experiments/mechanical-design/build_compact_v2_telescopic_cable_reeving_vehicle_integration_v1.py`
- Full-vehicle integration scene: `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_cable_reeving_vehicle_integration_v1.blend`
- Integration report/validation: `cad/reports/robot/compact_v2_telescopic_cable_reeving_vehicle_integration_v1.json`, `cad/reports/robot/compact_v2_telescopic_cable_reeving_vehicle_integration_v1_validation.json`
- Vertical offset sweep: `simulation/experiments/mechanical-design/sweep_compact_v2_telescopic_cable_reeving_vertical_offset_v1.py` and its JSON/CSV under `simulation/results/`
- Tests: `tests/test_compact_v2_telescopic_differential_cable_reeving_v1.py`, `tests/test_compact_v2_telescopic_cable_reeving_vehicle_integration_v1.py`
