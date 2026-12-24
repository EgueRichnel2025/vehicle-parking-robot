# TR24x5 V3 — drive load-basis reconciliation v1

## Purpose and decision

This audit reconciles the available screw-output torque cases through the current V3 drive architecture. It distinguishes the analytical sizing case, the MuJoCo-derived design-load sensitivity, and an uncalibrated damping sensitivity. It does **not** select a governing design case or create plate-interface wrenches.

Generated result:

`simulation/results/tr24x5_v3_drive_load_basis_reconciliation_v1/tr24x5_v3_drive_load_basis_reconciliation_v1.json`

Builder/audit:

`simulation/experiments/mechanical-design/audit_tr24x5_v3_drive_load_basis_reconciliation_v1.py`

Status:

`TORQUE_CASES_RECONCILED_AS_SEPARATE_CANDIDATE_ENVELOPES_GOVERNING_CASE_NOT_SELECTED`

## 1. Current V3 torque path

The integrated V3 assembly has a 2.35:1 overall motor-to-screw ratio, formed by a 1:1 central input bevel stage and two 20/47 lateral output stages. The current screen assumes 0.921954 efficiency per bevel mesh, i.e. 0.85 across the two meshes.

For balanced screw torque:

- `T_branch = T_screw / (2.35 × 0.921954)`
- `T_cross_shaft_centre = T_left_branch + T_right_branch`
- `T_motor = T_cross_shaft_centre / 0.921954`

For unequal screw torque sharing, left and right branch torques must be computed independently. The equations above translate inherited torque cases; they do not prove the assumed efficiencies or the hardware gearing.

The 8 s trajectory's screw peak speed is 640.38 rpm. At 2.35:1, the current V3 motor peak speed is 1504.893 rpm, 0.326% above the 1500 rpm reference rating used in the old motor-sizing comparison.

## 2. Candidate cases — kept separate

| Source case | Pair screw output torque | Torque per screw | V3 cross-shaft torque at centre | V3 motor input torque | V3 motor peak power |
|---|---:|---:|---:|---:|---:|
| MuJoCo 420 kg, SF 2 included | 3.861 N·m | 1.9305 N·m | 1.7821 N·m | 1.9329 N·m | 304.6 W |
| MuJoCo 720 kg, SF 2 included | 5.6167 N·m | 2.80835 N·m | 2.5924 N·m | 2.8119 N·m | 443.1 W |
| Analytical worst arm | 6.84584 N·m | 3.42292 N·m | 3.1597 N·m | 3.4272 N·m | 540.1 W |
| MuJoCo 720 kg + damping 0.02, SF 2 included | 10.9816 N·m | 5.4908 N·m | 5.0686 N·m | 5.4977 N·m | 866.4 W |

All V3 motor speeds in this table are 1504.893 rpm. The motor torque comparison uses the current V3 ratio and the assumed two-mesh efficiency.

### MuJoCo 720 kg case

The rigid corner mass is calculated from the historical assumptions:

`1600 kg × 0.60 front share ÷ 2 front wheels × 1.50 dynamic factor = 720 kg`

The load is 7063.2 N. The simulation's peak thread-friction-corrected load torque is 1.203 N·m per screw. The motor-sizing calculation adds 0.2012 N·m screw inertia torque per screw, then applies service factor 2.0:

`2 screws × (1.203 + 0.2012) N·m × 2.0 = 5.6168 N·m pair`

The stored case is 5.6167 N·m because source values are rounded. The service factor is already included. Do not apply it again.

This is a single rigid-corner sensitivity, not a full vehicle simulation. The two screws were independently position-controlled with equal references; the common 516.5 mm V3 shaft is not dynamically represented in this torque-source simulation.

### Analytical worst-arm case

The 6.84584 N·m pair torque matches the earlier mechanism sizing report. That analysis uses the assumed 1600 kg vehicle, 60% front static share, 1.5 dynamic factor, 60% load imbalance per arm, wedge/thread friction assumptions, and a 1.25 actuator allowance. The actuator allowance is already included, but there is no additional motor service factor in this case.

This is not the same friction or kinematic model as the MuJoCo study. Its larger torque must not be blended with, or relabelled as, the MuJoCo case.

### Damping sensitivity

The 0.02 N·m·s/rad damping value is an uncalibrated MJCF input. The resulting 10.9816 N·m pair is a sensitivity only, not a design case. It is retained so its provenance is visible, not to select it automatically as the governing hardware load.

## 3. The old motor-sizing ratio is not the V3 ratio

`motor_gearbox_design_load_sizing_v1` uses a 2:1 ratio and reports 3.304 N·m required motor torque and 1280.76 rpm for the 720 kg case. The current V3 architecture is 2.35:1. Translating the same 5.6167 N·m pair output through V3 gives approximately 2.8119 N·m at 1504.893 rpm.

The required mechanical power remains approximately 443.1 W; the ratio trades motor torque for motor speed. The old 2:1 torque result must not be copied into the V3 design. Conversely, the V3 calculation does not select a motor: the 500 W / 1500 rpm motor is only a reference point, no supplier torque-speed curve has been checked, and the speed requirement is slightly above 1500 rpm. Thermal duty, peak current, braking, gearing losses and control limits remain open.

The arithmetic torque comparison against the unverified 500 W / 1500 rpm nominal torque is recorded in the JSON only as a reference, not as a motor margin or approval.

## 4. Which shaft-force calculation should be used next?

The earlier `tr24x5_reduced_cross_shaft_v1` has the current V3 516.5 mm shaft geometry and the correct support stations, but its mesh-force magnitudes come from bevel architecture screen V1 and it aligns all transverse mesh resultants in one bending plane.

The later `tr24x5_nu202_loadshare_bevel_loads_v4` uses the corrected V2 bevel-force calculation based on mid-face mean pitch diameter and enumerates 384 signed radial/tangential support-reaction scenarios. It includes static eccentricity and thread-friction load-sharing alternatives. This is the preferred preliminary cross-shaft force-scenario source, not an approval:

- the torque split is from a reduced static model, not measurement;
- radial force signs and drive sense remain alternatives because the CAD has toothless bevel envelopes;
- central 7204 axial load is a pair-level bracket, not a row-by-row distribution;
- ideal beam support reactions are not housing-to-foot contact loads or six-component mounting-foot wrenches.

## 5. Dynamic architecture mismatch

The 720 kg MuJoCo torque source controls two screws independently with equal references. A separate common-shaft service-lock simulation introduces ideal 1:1 constraints, but its rigid shaft is 290 mm long and has no torsional compliance, real tooth contact or bearing-load model. It does not represent the current V3 516.5 mm shaft with the central 1:1 input and two 20/47 output stages.

A dynamic model or instrumented test of the actual V3 drive architecture is still required before claiming that the torque split and phase response are representative of hardware.

## 6. Decision and next inputs

No governing torque case has been selected. The load-basis policy, friction assumptions, vehicle load distribution, dynamic factors, common-shaft dynamics, motor/reducer and physical gear-force directions remain unresolved. The audit therefore authorizes neither connection dimensioning nor local plate FEA.

Next engineering inputs are: approve the vehicle/corner load basis; settle the service-factor/actuator-allowance policy without double counting; measure or substantiate thread and guide losses; model/test the actual V3 common shaft; obtain motor/reducer supplier curves and braking/duty data; select actual gear-contact signs; and resolve how the nine bearing housings transmit force into their feet, including the central two-row 7204 pair.

This document is a load-basis reconciliation, not structural validation, bearing approval, rated-load approval, fabrication release, or permission to lift a vehicle.
