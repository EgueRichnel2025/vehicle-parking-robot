<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# CAD-aligned wheel-lift dynamics — V10

Date: 2026-12-10
Status: **single-module dynamic simulation PASS (8/8)**; full-vehicle integration not yet performed.

## Objective

Verify one CAD-aligned wheel-lift module dynamically before duplicating it to the four vehicle wheels. The model retains the 108 CAD collision-proxy primitives and uses the native CAD frame: two wedge sliders translate along Y, the paired screw/shaft chain is synchronized through ideal equality constraints, and the wheel centre is located at the CAD track offset.

## Corrected failure chain

- V1: the actuator drove the line shaft, but compliant transmission equalities allowed large angular lag; wedges advanced only about 0.11 mm and the carriage did not lift.
- V2: stiffened the five transmission equalities (line shaft → synchronizing shaft → two screws → two TR24x5 wedge sliders). The mechanism reached the intended lift, but the lock/hold and return checks exposed sequencing issues.
- V3–V9: removed the artificial wedge holding force, corrected return validation to compare against the settled baseline, and tested lock timing. The remaining ~0.284 mm apparent lock drift was caused by capturing the lock before the wedge reached the hard-coded nominal endpoint.
- V10: at lock engagement, capture the actual settled carriage and wedge positions into the lock equality constants, then activate the equalities and disable the drive. This avoids forcing a still-moving mechanism to jump to a nominal endpoint.

## V10 results

- Simulated duration: 22.0 s; timestep: 1 ms.
- Retained CAD collision-proxy primitives: 108.
- MuJoCo model: 16 bodies, 110 geoms, 14 joints, 8 equality constraints.
- Maximum carriage lift: 39.9239 mm.
- Nominal wheel lift: approximately 40 mm relative to its settled baseline.
- Six tire/roller contact pairs present during lift.
- Four wedge/follower-pad contact pairs present during lift.
- Tire-ground contact count reaches zero during the raised state.
- Lock wedge drift during hold: 0.00010224 mm.
- Final tire return error relative to settled baseline: 2.43e-10 mm.
- Unexpected contact pairs: 0.
- Position-actuator peak torque reported by this idealized model: 11.89 N·m. This is not a motor-sizing result because the shaft, gearbox and screw transmissions are ideal constraints.
- Automated checks: 8/8 PASS.

## Reproduction

```bash
/home/richnel/.venvs/vehicle-parking-robot-mujoco/bin/python simulation/experiments/dynamics/cad_aligned_lift_mujoco_v10.py
```

Outputs:
- `simulation/experiments/dynamics/cad_aligned_lift_mujoco_v10.py`
- `simulation/models/cad_aligned_lift_mujoco_v10.xml`
- `simulation/results/cad_aligned_lift_mujoco_summary_v10.json`
- `simulation/results/cad_aligned_lift_mujoco_v10.csv`

## Limits — do not overclaim

- One wheel module only; it is not yet duplicated into two robots/four wheels or coupled to a full vehicle body.
- The 420 kg wheel-corner mass is a provisional comparison assumption.
- Screw lead, shaft synchronization and right-angle gearboxes use ideal equality constraints, not physical thread/gear contact.
- The lock is an ideal positional equality, not a physical pin shear/bearing model.
- No tire deformation, contact pressure, stress, fatigue, structural flexibility, tolerance stack-up, manufacturing or floor irregularity validation.
- No physical prototype test has been performed.

## Next engineering step

Duplicate the validated module at all four wheel positions using the actual front/rear track and axle coordinates, preserve each module's native frame, and coordinate the four lift trajectories. Then verify vehicle-body pitch/roll, load sharing, tire-ground clearance at all four corners, synchronization error, contacts and safe stop/return before creating the full plan-12 animation.
