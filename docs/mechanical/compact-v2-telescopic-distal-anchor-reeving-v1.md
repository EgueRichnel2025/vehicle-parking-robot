# Compact V2 — distal-anchor 3:1 cable reeving alternative (V1)

**Status:** ideal kinematic proof and proxy envelope screen completed; stationary support structure not designed.  
**Purpose:** replace the proximal-anchor reeving path whose moving attachments are hidden inside the nested guide members.

## 1. Why a second cable route was necessary

The first paired-cable concept was analytically correct and passed a one-arm proxy clearance screen at a −12 mm cable-track offset. However, a separate attachment-access audit found that its Stage-1 proximal anchor and proximal return sheave remain inside the fixed root guide throughout the 96 mm Stage-1 stroke. Its Stage-2 proximal anchor remains inside the Stage-1 member throughout the 192 mm relative stroke. The cable strands are externally clear, but the proposed moving attachments cannot be mounted without access windows through the guide sections.

Cutting 96 mm and 192 mm longitudinal access windows into the root and Stage-1 members is not accepted as a casual packaging change: those sections are part of the moving guide/load path and any slots would require a structural and guide-wear redesign.

This second topology moves both moving attachments to the distal ends of the telescopic members, where they are axially accessible beyond the nested guide overlaps.

## 2. Target motion

The constraint remains x2=3*x1, where x2 is the Stage-2 absolute position from the root. Therefore Stage 2 moves 2*x1 relative to Stage 1.

At full travel, Stage 1 moves 96 mm, Stage 2 moves 192 mm relative to Stage 1, and the tip moves 288 mm from the root. The motion remains simultaneous and is still not equivalent to the older sequential Stage-1-then-Stage-2 motion profile.

## 3. Distal attachments and support locations

Moving attachment positions are:

- Stage-1 moving reeving block: p1=x1+261 mm, i.e. at the Stage-1 distal end. It remains 112 mm or more beyond the root beam's 149 mm distal face.
- Stage-2 distal anchor: p2=x2+261 mm. It lies at or beyond the Stage-1 distal mouth throughout the motion and moves outboard of the Stage-1 tip as soon as Stage 1 starts extending.

Two stationary multi-groove block locations are required:

- Root return block at 149 mm.
- Extension fixed block at 400 mm.
- Retraction fixed block at 600 mm.

The latter two locations require stationary support structures beyond the root beam. They are not existing validated chassis attachment points.

## 4. Extension cable equation

The extension path is represented by one Stage-2 distal-to-root run, a constant root-to-extension-block run, and three reeved strands between the fixed block at 400 mm and the Stage-1 distal moving block:

L_e=(x2+261-149)+(400-149)+3(400-(x1+261))

L_e=x2-3x1+780

A fixed extension cable length therefore imposes x2=3*x1.

## 5. Retraction cable equation

The opposing retraction path is represented by one Stage-2 distal-to-fixed-block run, a constant 600-to-149 mm transfer run, and three reeved strands between the root block at 149 mm and the Stage-1 distal moving block:

L_r=(600-(x2+261))+(600-149)+3((x1+261)-149)

L_r=3*x1-x2+1126

A fixed retraction cable length also imposes x2=3*x1.

The two route equations are exact within this 1D span model. The three-strand block geometry, groove layout, continuous-rope crossover and terminations have not yet been physically built.

## 6. Vehicle proxy screen

A first full-vehicle screen reconstructed the candidate rope strands, pulley discs and support-block envelope proxies over 21 motion positions on the front-left arm.

| Screen | Result |
|---|---:|
| Mecanum AABB overlaps | 0 |
| Rail/access-cover AABB overlaps | 0 |
| Underbody proxy collisions | 0 |
| Minimum Mecanum AABB gap | 90.938 mm |
| Minimum rail/access-cover AABB gap | 148.254 mm |
| Minimum underbody proxy gap | 7.658 mm |

This screen is geometric only. It checks idealized centreline strands and schematic block envelopes, not actual cable grooves, rope wraps, support arms, fasteners or tensioning hardware. The 7.658 mm underbody margin is a proxy lower-bound result, not a validated service clearance.

## 7. Main unresolved issue: fixed support reach

The extension fixed block at 400 mm is 251 mm beyond the root beam distal face and 43 mm beyond the fully extended Stage-1 tip. The retraction fixed block at 600 mm is 451 mm beyond the root beam distal face and 51 mm beyond the fully extended Stage-2 tip.

The full-vehicle screen found no proxy collisions for the schematic support blocks, but it did not prove a structural attachment path. The next design task is to locate real chassis crossmembers or another rigid, stationary support for both multi-groove blocks. If these stations cannot be supported without long cantilever brackets, the distal topology must be rejected or reduced to a different reeving arrangement.

## 8. Engineering gates

1. Draw the three-groove fixed and moving blocks, including the actual continuous-rope route and a separate opposing return path.
2. Identify measured chassis mounting datums at 400 and 600 mm and design support arms with a continuous load path.
3. Re-run clearance checks with the actual brackets, shafts, fasteners and cable guide surfaces.
4. Confirm anchor accessibility on the Stage-1 and Stage-2 distal end caps and protect the cable terminations from tyre contact and debris.
5. Select wire-rope construction and supplier-approved sheave D/d, groove geometry, wrap angle and terminations.
6. Design preload/equalization and a fault response for slack, broken or overloaded ropes.
7. Size the root-side Stage-1 actuator for the 3:1 reaction ratio and the actual deployment load envelope.
8. Repeat the design across all eight arm modules and validate synchronization, pin engagement and full-cycle operation.

No rope, sheave, fixed block, support arm, anchor, actuator, material or fastener is selected. No FEA, loaded movement, vehicle lifting or manufacturing release is authorized.

## 9. Evidence

- Analytical builder: simulation/experiments/mechanical-design/screen_compact_v2_telescopic_distal_anchor_reeving_v1.py
- Analytical report and sweep: simulation/results/compact_v2_telescopic_distal_anchor_reeving_v1.json, simulation/results/compact_v2_telescopic_distal_anchor_reeving_sweep_v1.csv
- Full-vehicle proxy screen: simulation/experiments/mechanical-design/screen_compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.py, simulation/results/compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.json
- Integrated one-arm CAD scene and independent reopen validation: docs/mechanical/compact-v2-telescopic-distal-anchor-reeving-vehicle-study-v1.md
- Tests: tests/test_compact_v2_telescopic_distal_anchor_reeving_v1.py
