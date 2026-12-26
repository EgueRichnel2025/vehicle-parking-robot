# Compact V2 — comparison of two-stage telescopic drive architectures (V1)

**Status:** architecture screen only; no drivetrain selected.  
**Reference geometry:** V2 telescopic stops and lock pins, 96 mm Stage-1 stroke and 192 mm Stage-2 relative stroke.

## 1. Design target

The telescopic arm is composed of a fixed root guide, a 261 mm outer Stage 1 and a 261 mm inner Stage 2. The target motion is:

| Member | Relative travel | Absolute tip travel |
|---|---:|---:|
| Stage 1 | 96 mm | 96 mm |
| Stage 2 | 192 mm relative to Stage 1 | 288 mm total from root |

The nested cross-sections carried forward from the V2 study are a 40 × 12 mm root guide channel, a 38 × 10 mm Stage-1 outer envelope with a 28 × 5.5 mm internal channel, and a 26 × 4.5 mm Stage-2 envelope.

## 2. Why two nested screws with one shared spline are not packaged

The Stage-2 member almost fills the Stage-1 channel. The difference is only 2 mm in width and 1 mm in height. There is no dedicated longitudinal side pocket for another screw shaft, nut body, bearing pair or sliding torque spline. A shaft that appears to fit the channel-height number would still intersect the Stage-2 member in the available section.

The one-motor/two-screw concept (4 mm/rev outer screw and 8 mm/rev inner screw) remains a valid arithmetic relationship, but it is rejected inside the current nested section geometry. Reconsidering it requires a larger or redesigned telescope section, not a tighter tolerance assumption.

## 3. Why the 3:1 compound rack cascade was rejected

The ideal kinematics were correct. A small pinion rolling along a fixed rack, with a coaxial pinion at twice its pitch radius driving the Stage-2 rack on the opposite side, gives:

\[
\omega = v_1/r_s, \qquad v_2 = v_1 + 2r_s\omega = 3v_1.
\]

Therefore the Stage-2 absolute travel is 3 × 96 = 288 mm and its travel relative to Stage 1 is 2 × 96 = 192 mm.

However, the compound gear carrier would have to engage a rack fixed to the root and a rack attached to Stage 2 at the same axial location. The axial intervals at full extension are:

| Component | Full-extension interval |
|---|---:|
| Fixed root beam | 0 to 149 mm |
| Stage 1 | 96 to 357 mm |
| Stage 2 | 288 to 549 mm |

The common intersection of all three intervals is **0 mm**. The root/Stage-1 overlap is at the proximal end, whereas the Stage-1/Stage-2 overlap is at the distal end. The compound carrier cannot stay in mesh with both racks throughout the stroke. The 3:1 rack cascade is therefore rejected for the current member lengths, despite passing its ideal kinematic equation.

The gear-window screen also finds that a nominal 23.6 mm gear-and-engagement window is available only to approximately 41 mm of Stage-1 travel; the first integer position with no three-member overlap occurs at 50 mm.

## 4. Architecture comparison

| Option | Screen result | Main reason |
|---|---|---|
| One motor, two nested screws and a sliding spline | Rejected in current sections | No clear screw/nut/spline pocket inside the nested guide |
| Independent actuator for each stage | Next packaging candidate | Removes the shared rotating torque path; Stage-2 motor travels with Stage 1 |
| Compound 3:1 rack cascade | Rejected | No common full-stroke engagement region between root and Stage 2 |
| Flexible cable/chain/belt cascade | Open | Could bridge separated overlap regions, but no explicit reeving has yet proven 3:1 travel |

## 5. Independent-actuator kinematic candidate

A practical next mock-up is:

- A root-fixed actuator moves Stage 1 by 96 mm.
- A second actuator is mounted on Stage 1 and moves Stage 2 by 192 mm relative to Stage 1.
- A flexible electrical service loop supplies the moving Stage-2 motor over the 96 mm Stage-1 stroke.
- Deployment is sequenced: Stage 1 first, then Stage 2. Retraction is reversed: Stage 2 first, then Stage 1.

For arithmetic only, candidate leads of 4 mm/rev and 8 mm/rev each require 24 screw revolutions for their respective target strokes. This is a convenient kinematic pairing, not a selected screw form or a motor command. If all eight arm modules use fully independent drives, the topology implies up to 16 motors; this count is a packaging and cost concern, not a finalized system architecture.

An 8 mm screw shaft would consume the entire nominal 8 mm side bay before adding a nut, bearing supports, retainers, bracket or motor. The two actuator cartridges must therefore be modelled as external sidecars or the arm sections must be redesigned. The present study does not claim those sidecars fit the vehicle.

## 6. Required next engineering work

1. Build a single-arm CAD sidecar mock-up with two separate Ø8 mm shaft envelopes, nut blocks, bearing blocks, motor envelopes and supporting brackets.
2. Place the Stage-2 motor at the proximal end of Stage 1 and verify the 192 mm nut travel and the 69 mm retained inter-stage overlap.
3. Route the 96 mm flexible power/signal service loop and check its bend radius, strain relief and pinch points at both end poses.
4. Reopen the full vehicle scene and sweep the external sidecars against tyres, lower arms, subframe, underbody, yaw cartridge, rails and covers.
5. Only after a package survives that sweep, build a deployment-force model and size screw root diameter, buckling, bearing reactions, motor, reducer, brake and thermal duty.

A root-to-distal cable or chain drive remains an alternate path, but it must be designed from an explicit pulley/anchor diagram and a constant-length equation before any CAD representation is treated as viable.

## 7. Evidence and files

- Kinematic/physical gate: 
  `simulation/experiments/mechanical-design/screen_compact_v2_telescopic_drive_architectures_v1.py`
- Architecture comparison:
  `simulation/experiments/mechanical-design/compare_compact_v2_telescopic_drive_architectures_v1.py`
- Screen report and 1 mm motion sweep:
  `simulation/results/compact_v2_telescopic_drive_architecture_screen_v1.json`, 
  `simulation/results/compact_v2_telescopic_drive_architecture_sweep_v1.csv`
- Comparison report:
  `simulation/results/compact_v2_telescopic_drive_architecture_comparison_v1.json`
- Tests:
  `tests/test_compact_v2_telescopic_drive_architecture_screen_v1.py`,
  `tests/test_compact_v2_telescopic_drive_architecture_comparison_v1.py`

## 8. Release limits

No motor, screw, nut, bearing, brake, material, sidecar attachment or harness is selected. No tooth or cable strength, buckling, shaft torsion, force, torque, backlash, efficiency, fatigue, thermal duty or service life is qualified. No structural approval, FEA, loaded motion, vehicle lifting or manufacturing release is authorized.
