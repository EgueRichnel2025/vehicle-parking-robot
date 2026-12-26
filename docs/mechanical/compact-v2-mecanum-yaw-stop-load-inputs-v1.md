# Compact V2 — yaw-stop load-input register V1

**Status:** `LOAD_INPUTS_NOT_SPECIFIED_DYNAMIC_SCREEN_SCENARIOS_ONLY`  
**Purpose:** identify the missing system and hardware inputs required to replace illustrative yaw-stop sensitivity studies with a traceable load case.

## Review result

The reviewed yaw-stop concept, static torque sensitivity, 6×3 / 8×4 CAD comparison and their build reports do not specify the yaw assembly inertia, speed at contact, output drive torque, effective stop stiffness/damping, physical end-angle requirement, material allowables or a qualified attachment definition. The existing 0–90° motion is inherited from a packaging animation and is not an operating requirement.

The machine-readable register is `cad/reports/robot/compact_v2_mecanum_yaw_stop_load_input_register_v1.json`. It deliberately records missing values as `NOT_SPECIFIED` instead of filling them with defaults that could be mistaken for measurements.

## Inputs needed before a real stop load can be established

| Input | Why it matters | Preferred evidence |
|---|---|---|
| Rotating assembly inertia at the yaw output | Sets kinetic energy at contact | CAD mass properties with selected materials, or physical inertia test |
| Maximum angular speed at contact | Kinetic energy grows with speed squared | Encoder trace under worst permitted command |
| Drive torque continuing into the stop | Adds work while the stop compresses | Output torque measurement and motor/reducer/current-limit data |
| Brake and drive-disable response | Changes the transient load history | Brake specification and measured control latency |
| Effective torsional stiffness | Governs elastic stop compression and spring reaction | Structural/contact model calibrated by a stiffness test |
| Effective damping | Influences peak response and rebound | Instrumented impact test or validated transient model |
| Actual yaw limits and angular tolerance | Replaces the inherited animation span | Vehicle kinematics, routing and homing requirements |
| Material and allowables | Needed for strength and contact margins | Selected material specification and certified data |
| Stop-event duty cycle | Needed for fatigue and wear | Mission profile and controller fault/event statistics |
| Physical joint and manufacturing details | Needed for local load-path checks | Released drawings and process definition |

## Exploratory axes used by the next screen

The next computational study uses explicitly hypothetical values for polar inertia, contact speed, output drive torque and equivalent torsional stiffness. These axes are only there to show how the equations respond to changing assumptions. They do not represent the robot, a supplier rating, a safety case or a design envelope.

## Exploratory energy model

An undamped first-peak energy sensitivity screen now spans 256 hypothetical combinations of inertia, contact speed, equivalent stop stiffness and continuing drive torque, applied to all three CAD dog sections (768 cases). See `compact-v2-mecanum-yaw-stop-impact-energy-v1.md`. The screen does not replace any missing physical input in this register.

## Load-path geometry audit

The 4×2, 6×3 and 8×4 scenes have been inspected across all eight modules. The audit records the bridge/yoke and spindle/rotor Blender parent relationships and confirms that the yoke physical-component, fabrication-dimensioning, structural-release and rotary-joint approval flags remain false. The overall bridge/yoke bounding boxes are not effective structural sections. See `compact-v2-mecanum-yaw-stop-load-path-demands-v1.md`.

## Boss-to-bridge geometric overlap evidence

The Boolean integration audit measured approximately 4.8 mm³ intersection volume per standard boss (0.1 mm embed) and approximately 72 mm³ per boss in a separate 6×3 deep-root candidate (1.5 mm embed), both over the same 6×8 mm² footprint. These are CAD geometry settings only; the physical boss-root ligament, fillet, material, contact direction and manufacturing/joint definition remain `NOT_SPECIFIED`. See `compact-v2-mecanum-yaw-stop-boss-bridge-overlap-v1.md` and `cad/reports/robot/compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.json`.

## Decision gate

Until the missing inputs are supplied and the dog-to-boss-to-bridge-to-spindle load path is defined, the 4×2, 6×3 and 8×4 candidates remain packaging studies. No variant is selected, and no impact capacity, material strength, structural release, loaded movement, vehicle lifting or manufacturing release is approved.
