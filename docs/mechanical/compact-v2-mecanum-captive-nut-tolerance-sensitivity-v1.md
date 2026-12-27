# Compact V2 — captive-nut fit and axial-stack sensitivity V1

**Status:** geometry-only tolerance sensitivity; no manufacturing tolerance class or anti-rotation capacity is selected.

## Purpose

The outboard-drive candidate uses a custom 5.3 mm AF captive nut in a 5.5 mm AF hex pocket. The combined seat depth is nominally 2.5 mm, exactly matching the 2.5 mm nut thickness. This screen quantifies the resulting rigid-body angular free play and shows how independent dimensional variation changes the across-flats fit and axial stack.

It is a continuation of the geometry-validated candidate, not a redesign or structural approval.

## Inputs and artefacts

- Source candidate validation: `simulation/results/compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1_validation.json`
- Screen: `simulation/experiments/mechanical-design/screen_compact_v2_mecanum_captive_nut_tolerance_sensitivity_v1.py`
- Report: `simulation/results/compact_v2_mecanum_captive_nut_tolerance_sensitivity_v1.json`
- Tests: `tests/test_mecanum_captive_nut_tolerance_sensitivity_v1.py`

Reproduce from the repository root:

```bash
.venv/bin/python simulation/experiments/mechanical-design/screen_compact_v2_mecanum_captive_nut_tolerance_sensitivity_v1.py
.venv/bin/python -m pytest tests/test_mecanum_captive_nut_tolerance_sensitivity_v1.py -q
```

## Nominal hex anti-rotation geometry

The pocket has 0.2 mm total across-flats clearance (0.1 mm per flat). For aligned rigid regular hexagons, the nut circumradius is:

`R = AF_nut / sqrt(3)`

At first contact after rotation `theta`, the nut support distance along a pocket-flat normal equals the pocket apothem:

`AF_pocket / 2 = R * cos(30 degrees - theta)`

Solving this relation gives **3.988 degrees one-way free rotation** before first wall contact, or **7.977 degrees total bidirectional backlash**. This is angular lost motion in an ideal rigid geometry. It is not a torque rating and does not establish whether the pocket wall can withstand tightening or service torque.

The nominal axial stack is also exact by design:

- Monoblock pocket depth: 2.0 mm.
- Cap continuation: 0.5 mm.
- Total pocket depth: 2.5 mm.
- Captive-nut thickness: 2.5 mm.
- Nominal depth-minus-thickness difference: 0.0 mm.

## Independent dimensional sensitivity

The screen applies the same illustrative plus/minus variation independently to pocket AF, nut AF, monoblock pocket depth, cap-seat depth and nut thickness. These axes (±0.02, ±0.05, ±0.10 and ±0.20 mm) are sensitivity values only; none is proposed as an accepted manufacturing tolerance.

| Independent variation per dimension | Minimum AF clearance | Maximum AF clearance | Guaranteed non-interference | Maximum bidirectional backlash among fitting combinations | Axial depth-minus-nut range |
|---:|---:|---:|---|---:|---:|
| ±0.02 mm | 0.16 mm | 0.24 mm | Yes | 9.75° | −0.06 to +0.06 mm |
| ±0.05 mm | 0.10 mm | 0.30 mm | Yes | 12.56° | −0.15 to +0.15 mm |
| ±0.10 mm | approximately 0.00 mm | 0.40 mm | Yes, at the limiting zero-clearance case | 17.70° | −0.30 to +0.30 mm |
| ±0.20 mm | −0.20 mm | 0.60 mm | No | 30.89° for combinations that still fit | −0.60 to +0.60 mm |

A negative AF clearance represents a possible interference condition, not a negative physical gap. The ±0.20 mm case cannot guarantee that every nut fits every pocket. Its reported maximum backlash applies only to combinations that do fit.

The axial stack interval is three times the individual variation in each direction because it combines two independent pocket-depth dimensions minus one nut-thickness dimension. Positive values indicate potential axial free space; negative values indicate a nut thicker than the available pocket depth, which can prevent the mating faces from closing without deformation or dimensional correction. The calculation does not model tightening or elastic accommodation.

## Engineering interpretation

1. The nominal 0.1 mm-per-flat clearance does not produce a zero-play anti-rotation fit; the idealized nut can rotate by about 4 degrees in either direction before first wall contact.
2. Small independent dimensional changes can materially change backlash. The chosen geometry therefore needs a specified, inspectable fit strategy before the pocket is treated as an anti-rotation feature.
3. The zero nominal axial stack is sensitive to the combined pocket-depth and nut-thickness chain. A tolerance scheme must decide whether the nut is intended to be a close captured fit, a controlled clearance fit, or a fit completed by a defined clamping operation.
4. The 2.0 mm monoblock wall depth and 0.5 mm cap wall depth are geometric engagement lengths only. They do not establish contact stress, bearing capacity, local yielding, wear or torque capacity.

## Explicit limitations and next gate

No material, thread form, nut/bolt grade, coating, edge break, tolerance class, inspection plan, preload, tightening torque, fatigue duty or structural allowable is selected. The rigid model omits corner radii, chamfers, burrs, coatings, elastic deformation and local plasticity. The report inherits the 144 nominal fastening locations from the independent candidate validation; it does not remeasure per-site manufacturing variation.

The next gate is to define a real captive-nut and manufacturing strategy: choose the nut form and material, decide how the cap/monoblock stack closes around it, assign a tolerance and inspection scheme, and then test the assembled fit. Only after torque demand and material data are available should anti-rotation wall bearing and local strength be calculated.

**No anti-rotation capacity, structural release, loaded operation or manufacturing release is authorized by this screen.**
