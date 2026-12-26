# Compact V2 — distal reeving clamp friction and support load-transfer screen (V1)

**Status:** parametric sensitivity screen only; no clamp or support section is qualified.  
**Module:** front-left root clamp and the two stationary reeving support booms.  
**Purpose:** expose the load-transfer dependence of the current smooth-beam clamp before considering it a real attachment.

## 1. Why this screen is needed

The updated CAD bridge rails now physically overlap their support booms and the clamp cap/bridge links. That only solves geometric connectivity. The present clamp surrounds a smooth, continuous root-beam section and has no positive axial stop, key or shoulder. Therefore the longitudinal reaction from the two fixed reeving blocks would be resisted by friction at the clamp/beam interface unless a separate positive restraint is designed.

This screen does not select friction, bolts, preload or a material. It calculates the sensitivity to those unknowns so the next design decision is grounded in a load envelope rather than a guessed bolt torque. A follow-on concept now exists in `compact-v2-distal-reeving-positive-axial-stop-study-v1.md`: it routes the axial reaction through a four-bolt M5 root group and twin side straps instead of relying on collar friction alone. The separate M5/M6 demand screen for that bracket is documented in `compact-v2-distal-reeving-positive-stop-fastener-demand-screen-v1.md`.

## 2. Model inputs

| Parameter | Screening value | Status |
|---|---:|---|
| Number of clamp fasteners | 4 | M6 placeholders only |
| Clamp friction faces | 2 | Top and bottom beam faces only |
| Nominal contact patch per face | 34 × 54 mm | CAD envelope |
| Effective friction radius | 17.098 mm | Uniform-pressure rectangle integration |
| Line tension per rope strand | 5–250 N | Illustrative sweep |
| Fixed-block reaction multiplier | 2 / 4 / 6 | Sensitivity cases, not derived reactions |
| Rope-line offset from clamp centre | 32 mm | Current lane-centre envelope |
| Local support-boom eccentricity | 16 mm | Current support/rope-lane packaging estimate |
| Support boom section | 14 × 14 mm | CAD envelope, not selected |
| Support boom lengths | 251 / 451 mm | Extension / retraction |
| Steel modulus / yield placeholder | 200 GPa / 250 MPa | Generic placeholders only |
| Friction coefficient | 0.08–0.20 | Hypothetical values, not measured |
| Preload per M6 placeholder | 1–8 kN | Sensitivity only, not a torque recommendation |

The reaction multipliers 2, 4 and 6 represent rough resultant sensitivities for multi-strand reeving. The upper 6T case approximates three grooves with two near-collinear active strands per groove. The actual vector resultant depends on the final continuous-rope path and wrap geometry and is not yet known.

## 3. Load cases

Each nominal fixed-block reaction is `R = T × k`, where `T` is the illustrative line tension and `k` is the reaction factor. Three load distributions are sampled while preserving the same total axial clamp load:

- Balanced: `Rext = R`, `Rret = R`.
- Half imbalance: the heavy side carries `1.5R`, the light side `0.5R`.
- One-side-heavy: one side carries `2R` and the other side carries zero.

The one-side-heavy case is repeated in both directions so the longer 451 mm retraction boom can be checked as the heavily loaded member. Both block resultants are assumed to act in the same axial direction. The root clamp torque screen is `Mz = 32 mm × |Rext − Rret|`.

Each boom is screened as a 14 × 14 mm Euler–Bernoulli cantilever with axial load plus a 16 mm eccentric end moment. This reuses the earlier simplified stiffness assumption; no joint flexibility or plate bending is included.

## 4. Idealized clamp friction model

For four bolts, per-bolt preload `P`, two contact faces and friction coefficient `μ`, the idealized axial friction capacity is:

`Fcap = 2 × μ × (4P)`

The approximate torsional friction capacity is:

`Mcap = 2 × μ × (4P) × reff`

where `reff = 17.098 mm` is the mean radius of the rectangular 34 × 54 mm contact patch under a uniform-pressure assumption.

The report uses a linear interaction screen:

`U = F/Fcap + |Mz|/Mcap`

`U ≤ 1` is only an idealized sensitivity threshold. It is not a validated design rule or a joint pass. It ignores preload scatter, local plate stiffness, non-uniform pressure, cap separation/prying, surface coatings, embedment, fretting, side-cheek friction and actual bolt mechanics. The required preload per bolt is calculated by algebraically solving this simplified interaction, not by selecting a torque.

## 5. Reference results

| Case | Maximum boom deflection | Clamp axial reaction | Clamp torsion | Required preload/bolt at μ = 0.12 |
|---|---:|---:|---:|---:|
| 100 N/strand, 6T, balanced | 1.532 mm | 1,200 N | 0 N·mm | 1.25 kN |
| 250 N/strand, 6T, balanced | 3.829 mm | 3,000 N | 0 N·mm | 3.125 kN |
| 250 N/strand, 6T, half imbalance, retraction heavy | 5.744 mm | 3,000 N | 48,000 N·mm | 6.049 kN |
| 250 N/strand, 6T, one-side-heavy retraction | 7.659 mm | 3,000 N | 96,000 N·mm | 8.974 kN |

The 14 mm support envelope exceeds the 2 mm deflection screen at 250 N/strand even in the balanced 6T case. Imbalance increases the long retraction-boom deflection and increases clamp torsion. At the one-side-heavy 250 N/strand case, the required preload from the simplified friction interaction is approximately 8.97 kN per bolt at μ = 0.12; at μ = 0.08 it is higher. No bolt grade or allowable preload has been established, so this is a demand estimate only.

At 100 N/strand and 6T balanced, the simplified 14 mm boom model reproduces the previous 1.532 mm / 24.05 MPa reference result. That agreement is a model consistency check, not validation against a physical test.

## 6. Design consequence

The result highlights a fundamental weakness in the current root interface: the support system has no positive axial restraint. A clamp that depends only on friction is sensitive to unknown surface condition, bolt preload and load imbalance. The next design iteration should investigate a positive load-transfer feature—such as a dedicated stop bracket, keyed interface or a redesigned shoulder—rather than treating the M6 placeholder clamp as an approved load path.

The support-boom deflection screen also shows that a 14 × 14 mm section is not adequate for the entire illustrative tension range. Increasing the section alone is not a complete solution because bracket, weld/bolt, chassis flexibility and packaging must be redesigned together.

## 7. What remains unverified

No continuous-rope topology, wrap angles, groove geometry, fleet angles or actual cable tensions are defined. The real force directions and block resultants must be calculated from that topology. No bolt grade, preload/torque procedure, friction coefficient, material, surface preparation, contact pressure, local clamp stress, weld group, fatigue life, FEA or loaded-motion test exists. The CAD bridge overlaps prove envelope contact, not a welded or bolted joint.

No structural release, manufacturing release or vehicle lifting is authorized.

## 8. Evidence

- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_distal_reeving_clamp_friction_load_transfer_v1.py`
- JSON: `simulation/results/compact_v2_distal_reeving_clamp_friction_load_transfer_v1.json`
- CSV: `simulation/results/compact_v2_distal_reeving_clamp_friction_load_transfer_v1.csv`
- Tests: `tests/test_compact_v2_distal_reeving_clamp_friction_load_transfer_v1.py`
